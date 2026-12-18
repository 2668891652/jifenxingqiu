"""积分钱包与流水。"""

from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db
from app.core.responses import ok
from app.core.user_ids import public_uid
from app.db.session import utcnow
from app.models import Order, OrderReward, User, WalletRequest, WalletTransaction
from app.schemas import RechargeIn, TransferIn, WalletAmountIn, WithdrawIn
from app.services.accounts import require_identity_verified, require_pay_password
from app.services.pagination import paginate
from app.services.serializers import transaction_dict, wallet_request_dict
from app.services.settle import settle_due_rewards
from app.services.site_settings import get_recharge_prompt
from app.services.wallet_ops import transfer_points
from app.services.wallet_reviews import (
    create_recharge_request,
    create_withdraw_request,
    pending_total,
)

router = APIRouter(prefix="/wallet", tags=["钱包"])


def _money(value) -> float:
    return round(float(value or 0), 2)


@router.get("", summary="我的积分概览")
def get_wallet(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settle_due_rewards(db, current_user)
    db.commit()
    db.refresh(current_user)

    pending = db.scalar(
        select(func.coalesce(func.sum(OrderReward.amount), 0))
        .join(Order, OrderReward.order_id == Order.id)
        .where(
            Order.user_id == current_user.id,
            Order.status == "running",
            OrderReward.kind == "daily",
            OrderReward.status == "pending",
        )
    )
    last_24h_start = utcnow() - timedelta(hours=24)
    last_24h_reward = db.scalar(
        select(func.coalesce(func.sum(WalletTransaction.amount), 0)).where(
            WalletTransaction.user_id == current_user.id,
            WalletTransaction.kind == "task_reward",
            WalletTransaction.created_at >= last_24h_start,
        )
    )
    pending_recharge = pending_total(db, current_user.id, "recharge")
    pending_withdraw = pending_total(db, current_user.id, "withdraw")

    return ok(
        {
            "points": _money(current_user.points),
            "fragments": int(current_user.fragments or 0),
            "total_reward": _money(current_user.total_reward),
            "pending_reward": _money(pending),
            "last_24h_reward": _money(last_24h_reward),
            "pending_recharge": _money(pending_recharge),
            "pending_withdraw": _money(pending_withdraw),
            "recharge_prompt": get_recharge_prompt(db),
        }
    )


@router.post("/recharge", summary="提交充值申请（需管理员审核）")
def recharge(
    body: RechargeIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_identity_verified(current_user)
    request = create_recharge_request(
        db, current_user, body.amount, body.proof_image
    )
    db.commit()
    db.refresh(request)
    return ok(
        {
            "points": _money(current_user.points),
            "amount": _money(body.amount),
            "request": wallet_request_dict(request),
        }
    )


@router.post("/withdraw", summary="提交提现申请（需支付密码与管理员审核）")
def withdraw(
    body: WithdrawIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_identity_verified(current_user)
    require_pay_password(current_user, body.pay_password)
    request = create_withdraw_request(
        db, current_user, body.amount, body.remark
    )
    db.commit()
    db.refresh(request)
    return ok(
        {
            "points": _money(current_user.points),
            "amount": _money(body.amount),
            "request": wallet_request_dict(request),
        }
    )


@router.get("/requests", summary="我的充值提现申请")
def list_requests(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=50),
    status: str | None = Query(default=None),
    kind: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(WalletRequest).where(WalletRequest.user_id == current_user.id)
    if status in ("pending", "approved", "rejected"):
        stmt = stmt.where(WalletRequest.status == status)
    if kind in ("recharge", "withdraw"):
        stmt = stmt.where(WalletRequest.kind == kind)
    stmt = stmt.order_by(WalletRequest.id.desc())
    items, meta = paginate(db, stmt, page, size)
    return ok({"list": [wallet_request_dict(item) for item in items], **meta})


@router.post("/transfer", summary="转赠")
def transfer(
    body: TransferIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_identity_verified(current_user)
    require_pay_password(current_user, body.pay_password)
    target = (
        str(body.uid).strip()
        if body.uid is not None and str(body.uid).strip()
        else (body.email or "").strip()
    )
    sender, recipient = transfer_points(
        db,
        current_user,
        target,
        body.amount,
        body.remark,
    )
    db.commit()
    db.refresh(sender)
    return ok(
        {
            "points": _money(sender.points),
            "amount": _money(body.amount),
            "recipient": {
                "id": recipient.id,
                "uid": public_uid(recipient.id),
                "nickname": recipient.nickname,
                "email": recipient.email,
            },
        }
    )


@router.get("/transactions", summary="积分流水")
def list_transactions(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=50),
    kind: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settle_due_rewards(db, current_user)
    db.commit()
    db.refresh(current_user)

    stmt = select(WalletTransaction).where(
        WalletTransaction.user_id == current_user.id
    )
    if kind == "transfer":
        stmt = stmt.where(
            WalletTransaction.kind.in_(("transfer_out", "transfer_in"))
        )
    elif kind:
        stmt = stmt.where(WalletTransaction.kind == kind)
    stmt = stmt.order_by(WalletTransaction.id.desc())

    items, meta = paginate(db, stmt, page, size)
    return ok({"list": [transaction_dict(item) for item in items], **meta})
