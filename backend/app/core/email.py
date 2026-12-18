"""邮箱格式校验与规范化。"""

import re

from app.core.errors import BizError, ErrCode

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def normalize_email(value: str | None) -> str:
    text = (value or "").strip().lower()
    if len(text) > 254 or EMAIL_RE.match(text) is None:
        raise BizError(ErrCode.PARAM_ERROR, "邮箱格式不正确")
    return text
