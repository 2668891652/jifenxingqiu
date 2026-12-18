"""积分商城。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db
from app.core.errors import BizError, ErrCode
from app.core.responses import ok
from app.models import ExchangeOrder, Product, User
from app.schemas import ExchangeIn
from app.services.accounts import require_identity_verified
from app.services.mall import exchange_product
from app.services.pagination import paginate
from app.services.serializers import exchange_order_dict, product_dict

router = APIRouter(prefix="/mall", tags=["积分商城"])


@router.get("/products", summary="商品列表")
def list_products(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Product)
        .where(Product.status == 1)
        .order_by(Product.id.asc())
    )
    items, meta = paginate(db, stmt, page, size)
    return ok({"list": [product_dict(item) for item in items], **meta})


@router.get("/products/{product_id}", summary="商品详情")
def get_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)
    if product is None or product.status != 1:
        raise BizError(ErrCode.NOT_FOUND, "商品不存在或已下架")
    return ok(product_dict(product))


@router.post("/products/{product_id}/exchange", summary="兑换商品")
def exchange(
    product_id: int,
    body: ExchangeIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_identity_verified(current_user)
    product = db.scalar(
        select(Product).where(Product.id == product_id).with_for_update()
    )
    if product is None:
        raise BizError(ErrCode.NOT_FOUND, "商品不存在")

    locked_user = db.scalar(
        select(User).where(User.id == current_user.id).with_for_update()
    )
    order = exchange_product(db, locked_user, product, body.qty)
    db.commit()
    return ok(exchange_order_dict(order))


@router.get("/orders", summary="我的兑换记录")
def list_exchange_orders(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(ExchangeOrder)
        .where(ExchangeOrder.user_id == current_user.id)
        .order_by(ExchangeOrder.id.desc())
    )
    items, meta = paginate(db, stmt, page, size)
    return ok({"list": [exchange_order_dict(item) for item in items], **meta})
