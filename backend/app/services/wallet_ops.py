"""充值/提现入账与转赠（充值提现由管理员审核通过后调用）。"""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import BizError, ErrCode
from app.core.points_math import (
    MIN_RECHARGE_AMOUNT,
    MIN_WITHDRAW_TRANSFER_AMOUNT,
    round_points,
)
from app.core.user_ids import internal_user_id
from app.models import User, WalletTransaction
from app.services.points import change_points


def recharge_points(
    db: Session,
    user: User,
    amount: int | Decimal,
    *,
    remark: str = "充值",
    ref_type: str = "recharge",
    ref_id: int | None = None,
) -> WalletTransaction | None:
    amount = round_points(amount)
    if amount < MIN_RECHARGE_AMOUNT:
        raise BizError(ErrCode.PARAM_ERROR, "充值积分必须大于 0")
    return change_points(
        db,
        user,
        amount,
        "recharge",
        ref_type=ref_type,
        ref_id=ref_id,
        remark=remark,
    )


def withdraw_points(
    db: Session,
    user: User,
    amount: int | Decimal,
    *,
    remark: str = "提现",
    ref_type: str = "withdraw",
    ref_id: int | None = None,
) -> WalletTransaction | None:
    amount = round_points(amount)
    if amount < MIN_WITHDRAW_TRANSFER_AMOUNT:
        raise BizError(
            ErrCode.PARAM_ERROR,
            f"提现至少 {int(MIN_WITHDRAW_TRANSFER_AMOUNT)} 个积分",
        )
    return change_points(
        db,
        user,
        -amount,
        "withdraw",
        ref_type=ref_type,
        ref_id=ref_id,
        remark=remark,
    )


def transfer_points(
    db: Session,
    sender: User,
    target: str | int,
    amount: int | Decimal,
    remark: str | None = None,
) -> tuple[User, User]:
    """把一个用户的积分转给另一个用户，双方各写一条流水。

    target 可以是对方的用户ID（如 100003）或注册邮箱。
    """
    amount = round_points(amount)
    if amount < MIN_WITHDRAW_TRANSFER_AMOUNT:
        raise BizError(
            ErrCode.PARAM_ERROR,
            f"转赠至少 {int(MIN_WITHDRAW_TRANSFER_AMOUNT)} 个积分",
        )

    text = str(target).strip()
    if not text:
        raise BizError(ErrCode.PARAM_ERROR, "请填写对方用户ID或邮箱")
    recipient = None
    if "@" in text:
        recipient = db.scalar(select(User).where(User.email == text.lower()))
    else:
        internal_id = internal_user_id(text)
        if internal_id is not None:
            recipient = db.get(User, internal_id)
    if recipient is None:
        raise BizError(ErrCode.PARAM_ERROR, "收款用户不存在")
    if recipient.id == sender.id:
        raise BizError(ErrCode.PARAM_ERROR, "不能转赠给自己")
    if recipient.status != 1:
        raise BizError(ErrCode.PARAM_ERROR, "对方账号已被禁用，无法接收转赠")

    # 按用户 ID 顺序加锁，避免双方互转时死锁。
    user_ids = sorted({sender.id, recipient.id})
    locked = {
        user.id: user
        for user in db.scalars(
            select(User).where(User.id.in_(user_ids)).with_for_update()
        ).all()
    }
    sender = locked[sender.id]
    recipient = locked[recipient.id]
    if recipient.status != 1:
        raise BizError(ErrCode.PARAM_ERROR, "对方账号已被禁用，无法接收转赠")

    message = (remark or "").strip()[:100]
    out_remark = f"转赠给 {recipient.nickname}"
    in_remark = f"来自 {sender.nickname} 的转赠"
    if message:
        out_remark = f"{out_remark}：{message}"
        in_remark = f"{in_remark}：{message}"

    change_points(
        db,
        sender,
        -amount,
        "transfer_out",
        ref_type="transfer",
        ref_id=recipient.id,
        remark=out_remark,
    )
    change_points(
        db,
        recipient,
        amount,
        "transfer_in",
        ref_type="transfer",
        ref_id=sender.id,
        remark=in_remark,
    )
    return sender, recipient
