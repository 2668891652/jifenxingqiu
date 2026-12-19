"""账号安全：头像校验、支付密码校验与模拟身份认证。"""

import base64
import binascii
import re

from app.core.errors import BizError, ErrCode
from app.core.security import verify_password
from app.db.session import utcnow
from app.models import User

_AVATAR_RE = re.compile(
    r"^data:image/(png|jpeg|jpg|webp);base64,([A-Za-z0-9+/=\s]+)$", re.S
)
MAX_AVATAR_BYTES = 300_000
_ID_NUMBER_RE = re.compile(r"^[1-9]\d{16}[\dX]$")


def normalize_avatar(value: str) -> str | None:
    """校验前端压缩后的头像 data URL；空字符串表示恢复默认头像。"""
    text = value.strip()
    if not text:
        return None
    match = _AVATAR_RE.match(text)
    if match is None:
        raise BizError(
            ErrCode.PARAM_ERROR,
            "头像格式不支持，请上传 JPG/PNG/WebP 图片",
        )
    try:
        raw = base64.b64decode(match.group(2), validate=True)
    except (binascii.Error, ValueError):
        raise BizError(ErrCode.PARAM_ERROR, "头像图片数据不正确")
    if len(raw) > MAX_AVATAR_BYTES:
        raise BizError(ErrCode.PARAM_ERROR, "头像图片过大，请控制在 300KB 以内")
    return text


def require_pay_password(user: User, pay_password: str | None) -> None:
    """提现/转赠前校验支付密码；未设置时要求先去设置。"""
    if not user.pay_password_hash:
        raise BizError(ErrCode.PARAM_ERROR, "请先设置支付密码")
    if not pay_password:
        raise BizError(ErrCode.PARAM_ERROR, "请输入支付密码")
    if not verify_password(pay_password, user.pay_password_hash):
        raise BizError(ErrCode.PARAM_ERROR, "支付密码不正确")


def require_identity_verified(user: User) -> None:
    """认购、兑换、充值、提现、转赠前必须完成模拟身份认证。"""
    if not user.identity_verified:
        raise BizError(ErrCode.PARAM_ERROR, "请先完成身份认证")


def verify_identity(user: User, real_name: str, id_number: str) -> User:
    """模拟身份认证：只保存模拟姓名和脱敏证件号，不保存完整号码。"""
    if user.identity_verified:
        raise BizError(ErrCode.PARAM_ERROR, "已完成身份认证")
    name = (real_name or "").strip()
    if len(name) < 2:
        raise BizError(ErrCode.PARAM_ERROR, "请输入至少 2 个字符的姓名")
    number = (id_number or "").strip().upper()
    if _ID_NUMBER_RE.match(number) is None:
        raise BizError(ErrCode.PARAM_ERROR, "请输入 18 位身份证号")
    user.identity_name = name[:30]
    user.identity_number_masked = f"{number[:3]}{'*' * 11}{number[-4:]}"
    user.identity_verified = True
    user.identity_verified_at = utcnow()
    return user


def revoke_identity(user: User) -> User:
    """撤销实名认证：清空认证信息，用户可重新提交认证。"""
    user.identity_verified = False
    user.identity_name = None
    user.identity_number_masked = None
    user.identity_verified_at = None
    return user
