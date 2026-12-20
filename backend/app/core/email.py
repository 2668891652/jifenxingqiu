"""邮箱格式校验与规范化。"""

import re

from app.core.errors import BizError, ErrCode

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

# 注册与注册验证码仅接受主流邮箱服务商
MAINSTREAM_EMAIL_DOMAINS = frozenset(
    {
        # 国内主流
        "qq.com",
        "foxmail.com",
        "vip.qq.com",
        "163.com",
        "126.com",
        "yeah.net",
        "188.com",
        "vip.163.com",
        "vip.126.com",
        "sina.com",
        "sina.cn",
        "vip.sina.com",
        "sohu.com",
        "139.com",
        "189.cn",
        "21cn.com",
        "tom.com",
        "aliyun.com",
        "wo.cn",
        # 国际主流
        "gmail.com",
        "outlook.com",
        "hotmail.com",
        "live.com",
        "msn.com",
        "icloud.com",
        "me.com",
        "mac.com",
        "yahoo.com",
        "yahoo.cn",
        "yahoo.com.cn",
        "proton.me",
        "protonmail.com",
    }
)

MAINSTREAM_EMAIL_ERROR = (
    "仅支持主流邮箱，请使用 QQ、163、126、Gmail、Outlook 等常用邮箱"
)


def normalize_email(value: str | None) -> str:
    text = (value or "").strip().lower()
    if len(text) > 254 or EMAIL_RE.match(text) is None:
        raise BizError(ErrCode.PARAM_ERROR, "邮箱格式不正确")
    return text


def is_mainstream_email(value: str | None) -> bool:
    text = (value or "").strip().lower()
    if len(text) > 254 or EMAIL_RE.match(text) is None:
        return False
    domain = text.rsplit("@", 1)[-1]
    return domain in MAINSTREAM_EMAIL_DOMAINS


def require_mainstream_email(value: str | None) -> str:
    email = normalize_email(value)
    domain = email.rsplit("@", 1)[-1]
    if domain not in MAINSTREAM_EMAIL_DOMAINS:
        raise BizError(ErrCode.PARAM_ERROR, MAINSTREAM_EMAIL_ERROR)
    return email
