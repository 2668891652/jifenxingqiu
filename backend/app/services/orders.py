"""积分计划认购：扣分、建单、购买后每 24 小时产出一次（到期不返还本金）。"""

import secrets
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import BizError, ErrCode
from app.core.points_math import round_points
from app.db.session import utcnow
from app.models import InviteCode, Order, OrderReward, Task, User
from app.services.levels import sync_user_level
from app.services.points import change_points
from app.services.team_rewards import credit_svip_participation_reward

REWARD_INTERVAL = timedelta(hours=24)


def daily_reward_per_unit(task: Task) -> Decimal:
    rate = (
        task.total_rate
        if isinstance(task.total_rate, Decimal)
        else Decimal(str(task.total_rate))
    )
    cycle_days = Decimal(task.cycle_days or 1)
    return round_points(Decimal(task.unit_points) * rate / cycle_days)


def build_reward_plan(
    amount: int, total_rate, cycle_days: int, start_at: datetime
) -> tuple[list[OrderReward], Decimal]:
    """把总收益按 24 小时拆开，余数在前几个周期补 1，保证 sum(每期) == 总收益。

    第一期从购买后 24 小时开始，之后每 24 小时一期；到期不返还认购所用积分（本金）。
    """
    rate = (
        total_rate
        if isinstance(total_rate, Decimal)
        else Decimal(str(total_rate))
    )
    total_reward = round_points(Decimal(amount) * rate)
    total_cents = int(total_reward * 100)
    base_cents, remainder = divmod(total_cents, cycle_days)

    rewards: list[OrderReward] = []
    for index in range(cycle_days):
        cents = base_cents + (1 if index < remainder else 0)
        rewards.append(
            OrderReward(
                kind="daily",
                seq=index + 1,
                amount=round_points(Decimal(cents) / Decimal(100)),
                due_at=start_at + REWARD_INTERVAL * (index + 1),
            )
        )
    return rewards, total_reward


def _order_no(now: datetime) -> str:
    return f"T{now:%Y%m%d%H%M%S}{secrets.token_hex(2).upper()}"


def _create_order(
    db: Session,
    user: User,
    task: Task,
    units: int,
    *,
    now: datetime | None = None,
    charge_points: bool = True,
    grant_fragments: bool = True,
    payment_mode: str = "points",
    fragments_cost: int = 0,
) -> Order:
    now = now or utcnow()
    if task.status != 1:
        raise BizError(ErrCode.TASK_OFFLINE, "任务已下架")
    if task.cycle_days <= 0:
        raise BizError(ErrCode.INVALID_UNITS, "任务周期配置错误")
    if units < 1:
        raise BizError(ErrCode.INVALID_UNITS, "认购份数至少为 1")
    # 管理员不受最少份数、每人限购和剩余份数限制，方便后台测试。
    if not user.is_admin:
        if units < task.min_units:
            raise BizError(ErrCode.INVALID_UNITS, f"最少认购 {task.min_units} 份")
        remaining = task.total_units - task.sold_units
        if units > remaining:
            raise BizError(ErrCode.TASK_SOLD_OUT, "任务剩余份额不足")

        bought = db.scalar(
            select(func.coalesce(func.sum(Order.units), 0)).where(
                Order.user_id == user.id, Order.task_id == task.id
            )
        )
        bought = int(bought or 0)
        if bought + units > task.per_user_limit:
            raise BizError(ErrCode.LIMIT_EXCEEDED, f"每人最多认购 {task.per_user_limit} 份")

    amount = task.unit_points * units
    if charge_points and user.points < amount:
        raise BizError(ErrCode.POINTS_INSUFFICIENT, "积分余额不足")

    fragments_gained = (
        int(task.fragment_reward or 0) * units if grant_fragments else 0
    )
    order = Order(
        order_no=_order_no(now),
        user_id=user.id,
        task=task,
        units=units,
        amount=amount,
        fragments_gained=fragments_gained,
        payment_mode=payment_mode,
        fragments_cost=fragments_cost,
        expected_reward=Decimal("0.00"),
        status="running",
        start_at=now,
        end_at=now + REWARD_INTERVAL * task.cycle_days,
        created_at=now,
    )
    db.add(order)
    db.flush()

    rewards, total_reward = build_reward_plan(
        amount, task.total_rate, task.cycle_days, now
    )
    for reward in rewards:
        reward.user_id = user.id
    order.rewards.extend(rewards)
    order.expected_reward = total_reward
    task.sold_units += units

    if charge_points:
        change_points(
            db,
            user,
            -amount,
            kind="task_spend",
            ref_type="order",
            ref_id=order.id,
            remark=f"认购任务：{task.title}",
        )
    if grant_fragments and order.fragments_gained > 0:
        user.fragments = int(user.fragments or 0) + order.fragments_gained
    credit_svip_participation_reward(db, user, order, amount)
    db.flush()
    sync_user_level(db, user)
    db.flush()
    return order


def create_order(
    db: Session,
    user: User,
    task: Task,
    units: int,
    *,
    now: datetime | None = None,
) -> Order:
    return _create_order(db, user, task, units, now=now)


def create_gifted_order(
    db: Session,
    recipient: User,
    task: Task,
    units: int,
    *,
    now: datetime | None = None,
    fragments_cost: int = 1,
) -> Order:
    """用星球碎片赠送的体验计划：不扣收礼人积分、不赠送碎片。"""
    return _create_order(
        db,
        recipient,
        task,
        units,
        now=now,
        charge_points=False,
        grant_fragments=False,
        payment_mode="fragments",
        fragments_cost=fragments_cost,
    )


def stop_user_products(db: Session, user: User) -> list[dict]:
    """禁用账号时停止其运行中的计划：取消未到期收益、释放份数。

    - 积分购买的订单不退还积分（按“到期不返还本金”规则），只停止后续产出
    - 碎片赠送的体验计划会按 fragments_cost 把碎片退回上级
    - 已经入账的收益不追回
    """
    orders = db.scalars(
        select(Order)
        .where(Order.user_id == user.id, Order.status == "running")
        .order_by(Order.id)
    ).all()
    results: list[dict] = []
    for order in orders:
        pending_rewards = [r for r in order.rewards if r.status == "pending"]
        credited_rewards = [r for r in order.rewards if r.status == "credited"]
        task = db.get(Task, order.task_id)
        refund = 0
        giver = None
        if (order.payment_mode or "points") == "fragments":
            cost = int(order.fragments_cost or 0)
            if cost > 0:
                link = db.scalar(
                    select(InviteCode).where(InviteCode.user_id == user.id)
                )
                giver = (
                    db.get(User, link.invited_by)
                    if link is not None and link.invited_by is not None
                    else None
                )
                if giver is not None:
                    refund = cost
                    giver.fragments = int(giver.fragments or 0) + refund
        for reward in pending_rewards:
            reward.status = "cancelled"
        order.status = "cancelled"
        if task is not None:
            task.sold_units = max(
                0, int(task.sold_units or 0) - int(order.units or 0)
            )
        results.append(
            {
                "order_id": order.id,
                "order_no": order.order_no,
                "task_id": order.task_id,
                "units": int(order.units or 0),
                "payment_mode": order.payment_mode or "points",
                "refund_fragments": refund,
                "giver_id": giver.id if giver is not None else None,
                "cancelled_pending_rewards": len(pending_rewards),
                "kept_credited_rewards": len(credited_rewards),
            }
        )
        db.flush()
    if orders:
        sync_user_level(db, user)
        db.flush()
    return results
