"""收益结算：把到期的每 24 小时收益入账。

既会在展示钱包/订单的读接口先调用，也由后台自动结算循环定期调用。
真实项目可替换成 Celery / APScheduler，并用幂等键和行锁保证不重复。

旧版本曾生成“到期返还本金”的 principal 收益；现在不再返还本金。
如果旧库里还残留 pending 的 principal 记录，结算时直接取消、不入账。
"""

import threading
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import utcnow
from app.models import Order, OrderReward, User
from app.services.points import change_points
from app.services.team_rewards import (
    credit_team_commission,
    load_inviter_chains,
)

# 单进程内串行化结算：自动结算、读接口、管理员手动结算共用同一把锁，
# 避免同一批 pending 收益被两个线程同时入账。
_SETTLE_LOCK = threading.RLock()


def settle_due_rewards(
    db: Session, user: User | None = None, *, now: datetime | None = None
) -> int:
    now = now or utcnow()

    stmt = (
        select(OrderReward)
        .join(Order, OrderReward.order_id == Order.id)
        .join(User, Order.user_id == User.id)
        .where(
            OrderReward.status == "pending",
            OrderReward.due_at <= now,
            Order.status == "running",
            User.status == 1,
        )
    )
    if user is not None:
        stmt = stmt.where(Order.user_id == user.id)

    rewards = db.scalars(stmt.order_by(OrderReward.id)).all()
    inviter_chains = load_inviter_chains(
        db, {reward.user_id for reward in rewards}
    )
    credited = 0
    touched: set[int] = set()

    for reward in rewards:
        order = db.get(Order, reward.order_id)
        owner = db.get(User, reward.user_id)
        if order is None or owner is None:
            continue
        if reward.kind != "daily":
            # 历史遗留的本金返还记录：不再入账，标记取消，避免继续返还本金。
            reward.status = "cancelled"
            touched.add(order.id)
            continue
        change_points(
            db,
            owner,
            reward.amount,
            kind="task_reward",
            ref_type="order",
            ref_id=order.id,
            remark=f"订单 {order.order_no} task_reward",
        )
        reward.status = "credited"
        reward.credited_at = now
        direct, second = inviter_chains.get(owner.id, (None, None))
        credit_team_commission(
            db,
            owner,
            order,
            reward,
            direct=direct,
            second=second,
        )
        touched.add(order.id)
        credited += 1

    # autoflush 关闭时，先落库，下面的统计查询才能看到刚更新的收益状态
    db.flush()

    for order_id in touched:
        order = db.get(Order, order_id)
        if order is None:
            continue
        remaining = db.scalar(
            select(func.count())
            .select_from(OrderReward)
            .where(
                OrderReward.order_id == order_id,
                OrderReward.status == "pending",
            )
        )
        if int(remaining or 0) == 0 and order.end_at <= now:
            order.status = "settled"
            order.settled_at = now

    db.flush()
    return credited


def settle_due_rewards_committed(
    db: Session, user: User | None = None, *, now: datetime | None = None
) -> int:
    """在进程内结算锁保护下结算并提交，供自动结算和接口统一调用。"""
    with _SETTLE_LOCK:
        credited = settle_due_rewards(db, user, now=now)
        db.commit()
        return credited
