"""我的认购订单。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db
from app.core.errors import BizError, ErrCode
from app.core.responses import ok
from app.models import Order, User
from app.services.pagination import paginate
from app.services.serializers import order_detail_dict, order_dict
from app.services.settle import settle_due_rewards

router = APIRouter(prefix="/orders", tags=["订单"])


@router.get("", summary="订单列表")
def list_orders(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=50),
    status: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settle_due_rewards(db, current_user)
    db.commit()
    db.refresh(current_user)

    stmt = select(Order).where(Order.user_id == current_user.id)
    if status in ("running", "settled", "cancelled"):
        stmt = stmt.where(Order.status == status)
    stmt = stmt.order_by(Order.id.desc())

    items, meta = paginate(db, stmt, page, size)
    return ok({"list": [order_dict(item) for item in items], **meta})


@router.get("/{order_id}", summary="订单详情")
def get_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settle_due_rewards(db, current_user)
    db.commit()
    db.refresh(current_user)

    order = db.scalar(
        select(Order).where(Order.id == order_id, Order.user_id == current_user.id)
    )
    if order is None:
        raise BizError(ErrCode.NOT_FOUND, "订单不存在")
    return ok(order_detail_dict(order))
