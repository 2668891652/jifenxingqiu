"""星球碎片：只能用于给直推下级赠送体验计划。"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import BizError, ErrCode
from app.core.user_ids import public_uid
from app.models import InviteCode, Task, User
from app.services.accounts import require_identity_verified
from app.services.orders import create_gifted_order
from app.services.serializers import task_dict

FRAGMENT_GIFT_COST = 1


def get_gift_options(db: Session, giver: User) -> dict:
    recipients = db.scalars(
        select(User)
        .join(InviteCode, InviteCode.user_id == User.id)
        .where(InviteCode.invited_by == giver.id, User.status == 1)
        .order_by(User.id.desc())
    ).all()
    plans = db.scalars(
        select(Task)
        .where(
            Task.status == 1,
            Task.plan_type == "trial",
            Task.total_units > Task.sold_units,
        )
        .order_by(Task.id.desc())
    ).all()
    return {
        "cost": FRAGMENT_GIFT_COST,
        "fragments": int(giver.fragments or 0),
        "recipients": [
            {
                "uid": public_uid(user.id),
                "nickname": user.nickname,
                "email": user.email,
                "identity_verified": bool(user.identity_verified),
            }
            for user in recipients
        ],
        "plans": [task_dict(task) for task in plans],
    }


def gift_experience_plan(
    db: Session,
    giver: User,
    recipient: User,
    task: Task,
):
    """消耗 1 个碎片，给直推下级赠送 1 份上架中的体验计划。"""
    require_identity_verified(giver)
    if recipient.id == giver.id:
        raise BizError(ErrCode.PARAM_ERROR, "只能赠送给自己的直推下级")
    if recipient.status != 1:
        raise BizError(ErrCode.PARAM_ERROR, "对方账号已被禁用，无法接收赠送")
    if not recipient.identity_verified:
        raise BizError(
            ErrCode.PARAM_ERROR,
            "对方尚未完成身份认证，无法接收体验计划",
        )
    link = db.scalar(
        select(InviteCode).where(InviteCode.user_id == recipient.id)
    )
    if link is None or link.invited_by != giver.id:
        raise BizError(ErrCode.PARAM_ERROR, "只能赠送给自己的直推下级")
    if task.status != 1 or task.plan_type != "trial":
        raise BizError(ErrCode.PARAM_ERROR, "只能赠送上架中的体验计划")
    if task.total_units <= task.sold_units:
        raise BizError(ErrCode.TASK_SOLD_OUT, "体验计划已售罄")
    cost = FRAGMENT_GIFT_COST
    if int(giver.fragments or 0) < cost:
        raise BizError(ErrCode.FRAGMENT_INSUFFICIENT, "星球碎片不足")

    units = max(int(task.min_units or 1), 1)
    order = create_gifted_order(
        db, recipient, task, units, fragments_cost=cost
    )
    giver.fragments = int(giver.fragments or 0) - cost
    db.flush()
    return order, cost
