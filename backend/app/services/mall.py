"""积分商城兑换。"""

import secrets
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.errors import BizError, ErrCode
from app.db.session import utcnow
from app.models import ExchangeOrder, Product, User
from app.services.points import change_points


def exchange_product(
    db: Session,
    user: User,
    product: Product,
    qty: int,
    *,
    now: datetime | None = None,
) -> ExchangeOrder:
    now = now or utcnow()
    if product.status != 1:
        raise BizError(ErrCode.PRODUCT_OFFLINE, "商品已下架")
    if qty < 1:
        raise BizError(ErrCode.INVALID_UNITS, "兑换数量不合法")
    if product.stock < qty:
        raise BizError(ErrCode.STOCK_INSUFFICIENT, "商品库存不足")

    cost = product.points_price * qty
    if user.points < cost:
        raise BizError(ErrCode.POINTS_INSUFFICIENT, "积分余额不足")

    order = ExchangeOrder(
        order_no=f"E{now:%Y%m%d%H%M%S}{secrets.token_hex(2).upper()}",
        user_id=user.id,
        product=product,
        qty=qty,
        points_cost=cost,
        status="done",
        created_at=now,
    )
    db.add(order)
    db.flush()

    product.stock -= qty
    product.exchanged += qty
    change_points(
        db,
        user,
        -cost,
        kind="mall_spend",
        ref_type="exchange_order",
        ref_id=order.id,
        remark=f"兑换商品：{product.title}",
    )
    db.flush()
    return order
