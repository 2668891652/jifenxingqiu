"""团队奖励：计划每期产出时，按计划类型给直推/上上级发放。

- 体验计划：直推上级获得当期收益的 50%
- 其他计划：直推上级获得 10%，上上级获得 5%
- SVIP 特权只对非体验计划生效：下级认购其他计划时，SVIP 上级立即获得认购积分的 5%
"""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.points_math import round_points
from app.models import InviteCode, Order, OrderReward, User
from app.services.points import change_points

TRIAL_DIRECT_RATE = Decimal("0.50")
STANDARD_DIRECT_RATE = Decimal("0.10")
STANDARD_SECOND_RATE = Decimal("0.05")
SVIP_PARTICIPATION_RATE = Decimal("0.05")


def load_inviter_chains(
    db: Session, user_ids: set[int]
) -> dict[int, tuple[User | None, User | None]]:
    """批量加载每个用户的（直推上级，上上级）。"""
    if not user_ids:
        return {}
    direct_rows = db.execute(
        select(InviteCode.user_id, InviteCode.invited_by).where(
            InviteCode.user_id.in_(user_ids)
        )
    ).all()
    direct_map = {
        user_id: inviter_id
        for user_id, inviter_id in direct_rows
        if inviter_id is not None
    }
    direct_ids = set(direct_map.values())
    second_map: dict[int, int] = {}
    if direct_ids:
        second_rows = db.execute(
            select(InviteCode.user_id, InviteCode.invited_by).where(
                InviteCode.user_id.in_(direct_ids)
            )
        ).all()
        second_map = {
            user_id: inviter_id
            for user_id, inviter_id in second_rows
            if inviter_id is not None and inviter_id != user_id
        }
    all_user_ids = direct_ids | set(second_map.values())
    users = (
        {
            user.id: user
            for user in db.scalars(
                select(User).where(User.id.in_(all_user_ids))
            ).all()
        }
        if all_user_ids
        else {}
    )
    result: dict[int, tuple[User | None, User | None]] = {}
    for user_id in user_ids:
        direct = users.get(direct_map.get(user_id))
        second = users.get(second_map.get(direct.id)) if direct else None
        result[user_id] = (direct, second)
    return result


def _commission_targets(
    order: Order,
    direct: User | None,
    second: User | None,
) -> list[tuple[User | None, Decimal, str]]:
    plan_type = order.task.plan_type if order.task else "standard"
    if plan_type == "trial":
        return [
            (direct, TRIAL_DIRECT_RATE, "体验计划直推奖励 50%"),
        ]
    return [
        (direct, STANDARD_DIRECT_RATE, "直推奖励 10%"),
        (second, STANDARD_SECOND_RATE, "上上级奖励 5%"),
    ]


def credit_team_commission(
    db: Session,
    owner: User,
    order: Order,
    reward: OrderReward,
    direct: User | None = None,
    second: User | None = None,
) -> list:
    """为一期已入账的计划收益发放团队奖励，返回新增流水。"""
    reward_amount = (
        reward.amount
        if isinstance(reward.amount, Decimal)
        else Decimal(str(reward.amount))
    )
    task_title = (order.task.title if order.task else "积分计划")[:60]
    txs = []
    seen: set[int] = set()
    for target, rate, label in _commission_targets(order, direct, second):
        if (
            target is None
            or target.status != 1
            or target.id == owner.id
            or target.id in seen
        ):
            continue
        seen.add(target.id)
        amount = round_points(reward_amount * rate)
        if amount <= 0:
            continue
        remark = f"{label}：{owner.nickname} · {task_title} 第{reward.seq}期"
        tx = change_points(
            db,
            target,
            amount,
            "team_commission",
            ref_type="order_reward",
            ref_id=reward.id,
            remark=remark[:255],
        )
        if tx is not None:
            txs.append(tx)
    return txs


def load_svip_ancestors(db: Session, user_id: int) -> list[User]:
    """沿邀请链向上查找所有 SVIP 上级（不限层级）。"""
    ancestors: list[User] = []
    seen = {user_id}
    current_id = user_id
    while True:
        inviter_id = db.scalar(
            select(InviteCode.invited_by).where(InviteCode.user_id == current_id)
        )
        if inviter_id is None or inviter_id in seen:
            break
        seen.add(inviter_id)
        inviter = db.get(User, inviter_id)
        if inviter is None:
            break
        if inviter.level == "svip":
            ancestors.append(inviter)
        current_id = inviter_id
    return ancestors


def credit_svip_participation_reward(
    db: Session,
    buyer: User,
    order: Order,
    subscription_amount,
) -> list:
    """SVIP 特权：下级认购非体验计划时，沿邀请链向上的每位 SVIP 立即获得认购积分的 5%。

    体验计划不触发 SVIP 特权奖励。
    """
    plan_type = order.task.plan_type if order.task else "standard"
    if plan_type == "trial":
        return []
    amount = (
        subscription_amount
        if isinstance(subscription_amount, Decimal)
        else Decimal(str(subscription_amount))
    )
    bonus = round_points(amount * SVIP_PARTICIPATION_RATE)
    if bonus <= 0:
        return []
    ancestors = load_svip_ancestors(db, buyer.id)
    if not ancestors:
        return []
    task_title = (order.task.title if order.task else "积分计划")[:60]
    txs = []
    for svip in ancestors:
        if svip.id == buyer.id:
            continue
        if svip.status != 1:
            continue
        remark = f"SVIP特权奖励 5%：{buyer.nickname} 认购 {task_title}"
        tx = change_points(
            db,
            svip,
            bonus,
            "svip_privilege",
            ref_type="order",
            ref_id=order.id,
            remark=remark[:255],
        )
        if tx is not None:
            txs.append(tx)
    return txs
