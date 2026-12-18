"""收货地址：每个用户维护自己的地址，并保持最多一个默认地址。"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import BizError, ErrCode
from app.db.session import utcnow
from app.models import Address, User
from app.schemas import AddressIn


def list_addresses(db: Session, user: User) -> list[Address]:
    return list(
        db.scalars(
            select(Address)
            .where(Address.user_id == user.id)
            .order_by(Address.is_default.desc(), Address.id.desc())
        ).all()
    )


def get_user_address(db: Session, user: User, address_id: int) -> Address:
    address = db.scalar(
        select(Address).where(
            Address.id == address_id, Address.user_id == user.id
        )
    )
    if address is None:
        raise BizError(ErrCode.NOT_FOUND, "地址不存在")
    return address


def _normalize(data: AddressIn) -> tuple[str, str, str]:
    name = data.name.strip()
    region = data.region.strip()
    detail = data.detail.strip()
    if not name:
        raise BizError(ErrCode.PARAM_ERROR, "收货人不能为空")
    if not region:
        raise BizError(ErrCode.PARAM_ERROR, "所在地区不能为空")
    if not detail:
        raise BizError(ErrCode.PARAM_ERROR, "详细地址不能为空")
    return name, region, detail


def _unset_other_defaults(
    db: Session, user: User, *, exclude_id: int | None = None
) -> None:
    stmt = select(Address).where(
        Address.user_id == user.id, Address.is_default.is_(True)
    )
    if exclude_id is not None:
        stmt = stmt.where(Address.id != exclude_id)
    for address in db.scalars(stmt).all():
        address.is_default = False


def create_address(db: Session, user: User, data: AddressIn) -> Address:
    count = int(
        db.scalar(
            select(func.count())
            .select_from(Address)
            .where(Address.user_id == user.id)
        )
        or 0
    )
    if count >= 20:
        raise BizError(ErrCode.PARAM_ERROR, "最多保存 20 个收货地址")

    name, region, detail = _normalize(data)
    is_default = bool(data.is_default or count == 0)
    if is_default:
        _unset_other_defaults(db, user)

    address = Address(
        user_id=user.id,
        name=name,
        phone=data.phone,
        region=region,
        detail=detail,
        is_default=is_default,
        created_at=utcnow(),
        updated_at=utcnow(),
    )
    db.add(address)
    db.flush()
    return address


def update_address(
    db: Session, user: User, address: Address, data: AddressIn
) -> Address:
    name, region, detail = _normalize(data)
    address.name = name
    address.phone = data.phone
    address.region = region
    address.detail = detail
    address.updated_at = utcnow()

    if data.is_default:
        _unset_other_defaults(db, user, exclude_id=address.id)
        address.is_default = True
    elif address.is_default:
        # 取消默认时自动提升另一个地址，始终保证至少有一个默认地址
        other = db.scalar(
            select(Address)
            .where(Address.user_id == user.id, Address.id != address.id)
            .order_by(Address.id.asc())
            .limit(1)
        )
        if other is not None:
            address.is_default = False
            other.is_default = True

    db.flush()
    return address


def set_default_address(db: Session, user: User, address: Address) -> Address:
    _unset_other_defaults(db, user, exclude_id=address.id)
    address.is_default = True
    address.updated_at = utcnow()
    db.flush()
    return address


def delete_address(db: Session, user: User, address: Address) -> None:
    was_default = address.is_default
    db.delete(address)
    db.flush()

    if was_default:
        other = db.scalar(
            select(Address)
            .where(Address.user_id == user.id)
            .order_by(Address.id.asc())
            .limit(1)
        )
        if other is not None:
            other.is_default = True
            other.updated_at = utcnow()
    db.flush()
