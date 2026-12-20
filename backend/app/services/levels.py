"""用户等级自动规则（SVIP 只由管理员设置，自动规则不会修改 SVIP）。"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Order, Task, User


def derive_level_from_orders(db: Session, user: User) -> str:
    """按认购记录推导等级：无记录普通；只有体验计划为体验；有其他计划为 VIP。"""
    plan_types = set(
        db.scalars(
            select(Task.plan_type)
            .join(Order, Order.task_id == Task.id)
            .where(Order.user_id == user.id, Order.status != "cancelled")
        ).all()
    )
    plan_types.discard(None)
    if not plan_types:
        return "normal"
    if plan_types - {"trial"}:
        return "vip"
    return "trial"


def sync_user_level(db: Session, user: User) -> str:
    """自动更新非 SVIP 用户的等级；SVIP 和管理员账号保持不变。"""
    if user.is_admin or user.level == "svip":
        return user.level
    user.level = derive_level_from_orders(db, user)
    return user.level
