"""管理员后台：充值提现审核。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.deps import get_admin_user, get_db
from app.core.errors import BizError, ErrCode
from app.core.responses import ok
from app.core.user_ids import internal_user_id
from app.models import User, WalletRequest
from app.schemas import WalletRejectIn
from app.services.pagination import paginate
from app.services.serializers import wallet_request_dict
from app.services.wallet_reviews import (
    approve_request as approve_wallet_request,
    reject_request as reject_wallet_request,
)

router = APIRouter(tags=["管理"])


@router.get("/wallet/requests", summary="充值提现申请列表")
def list_wallet_requests(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    status: str | None = Query(default=None),
    kind: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    stmt = select(WalletRequest)
    if status in ("pending", "approved", "rejected"):
        stmt = stmt.where(WalletRequest.status == status)
    if kind in ("recharge", "withdraw"):
        stmt = stmt.where(WalletRequest.kind == kind)
    if keyword and keyword.strip():
        raw = keyword.strip()
        like = f"%{raw}%"
        conditions = [User.email.like(like), User.nickname.like(like)]
        uid_internal = internal_user_id(raw)
        if uid_internal is not None:
            conditions.append(User.id == uid_internal)
        stmt = stmt.where(
            WalletRequest.user_id.in_(select(User.id).where(or_(*conditions)))
        )
    stmt = stmt.order_by(WalletRequest.id.desc())
    items, meta = paginate(db, stmt, page, size)
    user_ids = {item.user_id for item in items}
    reviewer_ids = {item.reviewed_by for item in items if item.reviewed_by}
    users = (
        {
            user.id: user
            for user in db.scalars(select(User).where(User.id.in_(user_ids))).all()
        }
        if user_ids
        else {}
    )
    reviewers = (
        {
            user.id: user
            for user in db.scalars(select(User).where(User.id.in_(reviewer_ids))).all()
        }
        if reviewer_ids
        else {}
    )
    data = [
        wallet_request_dict(
            item,
            user=users.get(item.user_id),
            reviewer=reviewers.get(item.reviewed_by) if item.reviewed_by else None,
        )
        for item in items
    ]
    return ok({"list": data, **meta})


@router.post("/wallet/requests/{request_id}/approve", summary="通过充值/提现申请")
def admin_approve_wallet_request(
    request_id: int,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    request = db.get(WalletRequest, request_id)
    if request is None:
        raise BizError(ErrCode.NOT_FOUND, "申请不存在")
    request, user = approve_wallet_request(db, request, admin)
    db.commit()
    db.refresh(request)
    return ok(wallet_request_dict(request, user=user, reviewer=admin))


@router.post("/wallet/requests/{request_id}/reject", summary="拒绝充值/提现申请")
def admin_reject_wallet_request(
    request_id: int,
    body: WalletRejectIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    request = db.get(WalletRequest, request_id)
    if request is None:
        raise BizError(ErrCode.NOT_FOUND, "申请不存在")
    request = reject_wallet_request(db, request, admin, body.reason)
    db.commit()
    db.refresh(request)
    return ok(
        wallet_request_dict(
            request,
            user=db.get(User, request.user_id),
            reviewer=admin,
        )
    )
