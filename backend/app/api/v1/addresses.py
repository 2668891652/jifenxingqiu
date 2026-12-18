"""我的地址：增删改查 + 设为默认。"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db
from app.core.responses import ok
from app.models import User
from app.schemas import AddressIn
from app.services.addresses import (
    create_address,
    delete_address,
    get_user_address,
    list_addresses,
    set_default_address,
    update_address,
)
from app.services.serializers import address_dict

router = APIRouter(prefix="/addresses", tags=["地址"])


@router.get("", summary="我的地址列表")
def list_my_addresses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ok([address_dict(item) for item in list_addresses(db, current_user)])


@router.get("/{address_id}", summary="地址详情")
def get_address(
    address_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    address = get_user_address(db, current_user, address_id)
    return ok(address_dict(address))


@router.post("", summary="新增地址")
def create(
    body: AddressIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    address = create_address(db, current_user, body)
    db.commit()
    db.refresh(address)
    return ok(address_dict(address))


@router.put("/{address_id}", summary="修改地址")
def update(
    address_id: int,
    body: AddressIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    address = get_user_address(db, current_user, address_id)
    address = update_address(db, current_user, address, body)
    db.commit()
    db.refresh(address)
    return ok(address_dict(address))


@router.delete("/{address_id}", summary="删除地址")
def remove(
    address_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    address = get_user_address(db, current_user, address_id)
    delete_address(db, current_user, address)
    db.commit()
    return ok(None)


@router.post("/{address_id}/default", summary="设为默认地址")
def make_default(
    address_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    address = get_user_address(db, current_user, address_id)
    address = set_default_address(db, current_user, address)
    db.commit()
    db.refresh(address)
    return ok(address_dict(address))
