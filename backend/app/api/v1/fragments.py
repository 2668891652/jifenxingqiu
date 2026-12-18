"""星球碎片：查询可赠送对象与赠送体验计划。"""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db
from app.core.errors import BizError, ErrCode
from app.core.responses import ok
from app.core.user_ids import internal_user_id, public_uid
from app.models import Task, User
from app.schemas import FragmentGiftIn
from app.services.fragments import get_gift_options, gift_experience_plan
from app.services.serializers import order_detail_dict

router = APIRouter(prefix="/fragments", tags=["星球碎片"])


@router.get("/gift-options", summary="可赠送的直推下级与体验计划")
def fragment_gift_options(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ok(get_gift_options(db, current_user))


@router.post("/gift", summary="使用星球碎片给直推下级赠送体验计划")
def fragment_gift(
    body: FragmentGiftIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recipient_id = internal_user_id(body.recipient_uid)
    if recipient_id is None:
        raise BizError(ErrCode.PARAM_ERROR, "只能赠送给自己的直推下级")
    giver = db.scalar(
        select(User).where(User.id == current_user.id).with_for_update()
    )
    if giver is None:
        raise BizError(ErrCode.NOT_FOUND, "用户不存在")
    recipient = db.scalar(
        select(User).where(User.id == recipient_id).with_for_update()
    )
    if recipient is None:
        raise BizError(ErrCode.PARAM_ERROR, "只能赠送给自己的直推下级")
    task = db.scalar(
        select(Task).where(Task.id == body.task_id).with_for_update()
    )
    if task is None:
        raise BizError(ErrCode.NOT_FOUND, "体验计划不存在")

    order, cost = gift_experience_plan(db, giver, recipient, task)
    db.commit()
    db.refresh(giver)
    db.refresh(recipient)
    db.refresh(order)
    return ok(
        {
            "cost": cost,
            "fragments": int(giver.fragments or 0),
            "recipient": {
                "uid": public_uid(recipient.id),
                "nickname": recipient.nickname,
                "level": recipient.level,
            },
            "order": order_detail_dict(order),
        }
    )
