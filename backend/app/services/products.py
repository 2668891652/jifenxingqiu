"""商城商品封面校验：支持图片 data URL、站内图片路径与旧 emoji 兼容。"""

import re

from app.core.errors import BizError, ErrCode
from app.services.site_settings import normalize_contact_image

_COVER_URL_RE = re.compile(
    r"^(?:https?://\S+|/(?:[A-Za-z0-9._-]+/)*[A-Za-z0-9._-]+\.(?:png|jpe?g|webp|svg))$",
    re.IGNORECASE,
)


def normalize_product_cover(value: str | None) -> str:
    text = (value or "").strip()
    if not text:
        raise BizError(ErrCode.PARAM_ERROR, "请上传商品图片")
    if text.startswith("data:"):
        normalized = normalize_contact_image(text)
        if normalized is None:
            raise BizError(ErrCode.PARAM_ERROR, "请上传商品图片")
        return normalized
    if _COVER_URL_RE.match(text):
        return text
    if len(text) <= 16:
        # 兼容历史 emoji 数据；后台编辑旧商品时会要求重新上传图片
        return text
    raise BizError(
        ErrCode.PARAM_ERROR, "商品图片格式不支持，请上传 JPG/PNG/WebP 图片"
    )
