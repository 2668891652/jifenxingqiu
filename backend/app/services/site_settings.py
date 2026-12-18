"""站点配置：联系我们图片与充值提示的读取与保存。"""

import base64
import binascii
import re

from sqlalchemy.orm import Session

from app.core.errors import BizError, ErrCode
from app.db.session import utcnow
from app.models import SiteSetting

CONTACT_IMAGE_KEY = "contact_image"
RECHARGE_PROMPT_KEY = "recharge_prompt"
MAX_RECHARGE_PROMPT_LENGTH = 1000
MAX_CONTACT_IMAGE_BYTES = 2_000_000
_IMAGE_RE = re.compile(
    r"^data:image/(png|jpeg|jpg|webp);base64,([A-Za-z0-9+/=\s]+)$", re.S
)


def normalize_contact_image(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip()
    if not text:
        return None
    match = _IMAGE_RE.match(text)
    if match is None:
        raise BizError(
            ErrCode.PARAM_ERROR,
            "图片格式不支持，请上传 JPG/PNG/WebP 图片",
        )
    try:
        raw = base64.b64decode(match.group(2), validate=True)
    except (binascii.Error, ValueError):
        raise BizError(ErrCode.PARAM_ERROR, "图片数据不正确")
    if len(raw) > MAX_CONTACT_IMAGE_BYTES:
        raise BizError(ErrCode.PARAM_ERROR, "图片过大，请控制在 2MB 以内")
    return text


def get_contact_image(db: Session) -> dict:
    row = db.get(SiteSetting, CONTACT_IMAGE_KEY)
    return {
        "image": row.value if row is not None and row.value else None,
        "updated_at": (
            row.updated_at.isoformat()
            if row is not None and row.updated_at is not None
            else None
        ),
    }


def set_contact_image(db: Session, value: str | None) -> dict:
    normalized = normalize_contact_image(value)
    row = db.get(SiteSetting, CONTACT_IMAGE_KEY)
    if row is None:
        row = SiteSetting(
            key=CONTACT_IMAGE_KEY,
            value=normalized,
            updated_at=utcnow(),
        )
        db.add(row)
    else:
        row.value = normalized
        row.updated_at = utcnow()
    db.flush()
    return get_contact_image(db)


def get_recharge_prompt(db: Session) -> str:
    row = db.get(SiteSetting, RECHARGE_PROMPT_KEY)
    return row.value if row is not None and row.value else ""


def get_recharge_prompt_setting(db: Session) -> dict:
    row = db.get(SiteSetting, RECHARGE_PROMPT_KEY)
    return {
        "text": row.value if row is not None and row.value else "",
        "updated_at": (
            row.updated_at.isoformat()
            if row is not None and row.updated_at is not None
            else None
        ),
    }


def set_recharge_prompt(db: Session, value: str | None) -> dict:
    text = (value or "").strip()
    if len(text) > MAX_RECHARGE_PROMPT_LENGTH:
        raise BizError(
            ErrCode.PARAM_ERROR,
            f"充值提示不能超过 {MAX_RECHARGE_PROMPT_LENGTH} 个字符",
        )
    normalized = text or None
    row = db.get(SiteSetting, RECHARGE_PROMPT_KEY)
    if row is None:
        row = SiteSetting(
            key=RECHARGE_PROMPT_KEY,
            value=normalized,
            updated_at=utcnow(),
        )
        db.add(row)
    else:
        row.value = normalized
        row.updated_at = utcnow()
    db.flush()
    return get_recharge_prompt_setting(db)
