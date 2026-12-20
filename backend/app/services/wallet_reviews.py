"""充值/提现申请：用户提交后进入待审核，管理员通过后才真正动积分。"""

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import BizError, ErrCode
from app.core.points_math import MIN_WITHDRAW_TRANSFER_AMOUNT, round_points
from app.db.session import utcnow
from app.models import User, WalletRequest
from app.services.site_settings import normalize_contact_image
from app.services.wallet_ops import recharge_points, withdraw_points


def pending_total(db: Session, user_id: int, kind: str) -> Decimal:
    total = db.scalar(
        select(func.coalesce(func.sum(WalletRequest.amount), 0)).where(
            WalletRequest.user_id == user_id,
            WalletRequest.kind == kind,
            WalletRequest.status == "pending",
        )
    )
    return round_points(total or 0)


def create_recharge_request(
    db: Session,
    user: User,
    amount: int | Decimal,
    proof_image: str | None = None,
) -> WalletRequest:
    amount = round_points(amount)
    if amount <= 0:
        raise BizError(ErrCode.PARAM_ERROR, "充值积分必须大于 0")
    proof = normalize_contact_image(proof_image)
    if proof is None:
        raise BizError(ErrCode.PARAM_ERROR, "请上传充值凭证图片")
    request = WalletRequest(
        user_id=user.id,
        kind="recharge",
        amount=amount,
        status="pending",
        proof_image=proof,
        created_at=utcnow(),
    )
    db.add(request)
    db.flush()
    return request


def create_withdraw_request(
    db: Session,
    user: User,
    amount: int | Decimal,
    remark: str | None = None,
) -> WalletRequest:
    amount = round_points(amount)
    if amount < MIN_WITHDRAW_TRANSFER_AMOUNT:
        raise BizError(
            ErrCode.PARAM_ERROR,
            f"提现至少 {int(MIN_WITHDRAW_TRANSFER_AMOUNT)} 个积分",
        )
    available = round_points(round_points(user.points or 0) - pending_total(db, user.id, "withdraw"))
    if available < amount:
        raise BizError(
            ErrCode.POINTS_INSUFFICIENT, "积分余额不足（含审核中的提现）"
        )
    note = (remark or "").strip()[:200] or None
    request = WalletRequest(
        user_id=user.id,
        kind="withdraw",
        amount=amount,
        status="pending",
        remark=note,
        created_at=utcnow(),
    )
    db.add(request)
    db.flush()
    return request


def approve_request(
    db: Session, request: WalletRequest, admin: User
) -> tuple[WalletRequest, User]:
    if request.status != "pending":
        raise BizError(ErrCode.PARAM_ERROR, "该申请已处理")
    user = db.get(User, request.user_id)
    if user is None:
        raise BizError(ErrCode.NOT_FOUND, "申请用户不存在")

    if request.kind == "recharge":
        recharge_points(
            db,
            user,
            request.amount,
            remark="充值审核通过",
            ref_type="wallet_request",
            ref_id=request.id,
        )
    elif request.kind == "withdraw":
        try:
            withdraw_points(
                db,
                user,
                request.amount,
                remark="提现审核通过",
                ref_type="wallet_request",
                ref_id=request.id,
            )
        except BizError as exc:
            if exc.code == ErrCode.POINTS_INSUFFICIENT:
                raise BizError(
                    ErrCode.POINTS_INSUFFICIENT,
                    "用户当前积分不足，无法通过该提现申请",
                ) from exc
            raise
    else:
        raise BizError(ErrCode.PARAM_ERROR, "未知的申请类型")

    request.status = "approved"
    request.reject_reason = None
    request.reviewed_by = admin.id
    request.reviewed_at = utcnow()
    db.flush()
    return request, user


def reject_request(
    db: Session,
    request: WalletRequest,
    admin: User,
    reason: str | None = None,
) -> WalletRequest:
    if request.status != "pending":
        raise BizError(ErrCode.PARAM_ERROR, "该申请已处理")
    request.status = "rejected"
    request.reject_reason = (reason or "").strip()[:200] or None
    request.reviewed_by = admin.id
    request.reviewed_at = utcnow()
    db.flush()
    return request
