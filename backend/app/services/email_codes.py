"""邮箱验证码：注册、登录、修改登录密码。支持后台配置的 Gmail SMTP 与开发模式。"""

import hashlib
import hmac
import logging
import math
import re
import secrets
import smtplib
import ssl
from datetime import timedelta
from email.message import EmailMessage

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.email import normalize_email
from app.core.errors import BizError, ErrCode
from app.db.session import utcnow
from app.models import EmailCode, User
from app.services.email_settings import (
    EmailConfig,
    get_email_config,
    resolve_recipient,
)

logger = logging.getLogger(__name__)

PURPOSE_LABELS = {
    "register": "注册",
    "login": "登录",
    "change_password": "修改登录密码",
}


def _code_hash(email: str, purpose: str, code: str) -> str:
    raw = f"{settings.secret_key}:{email}:{purpose}:{code}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _send_message(
    config: EmailConfig,
    actual_to: str,
    subject: str,
    lines: list[str],
) -> None:
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = config.smtp_from or config.smtp_user
    message["To"] = actual_to
    message.set_content("\n".join(lines))
    try:
        if config.smtp_port == 465:
            with smtplib.SMTP_SSL(
                config.smtp_host, config.smtp_port, timeout=15
            ) as server:
                server.login(config.smtp_user, config.smtp_password)
                server.send_message(message)
        else:
            with smtplib.SMTP(
                config.smtp_host, config.smtp_port, timeout=15
            ) as server:
                server.ehlo()
                server.starttls(context=ssl.create_default_context())
                server.ehlo()
                server.login(config.smtp_user, config.smtp_password)
                server.send_message(message)
    except Exception as exc:  # noqa: BLE001 - 统一转换为业务错误
        logger.exception("发送邮件失败")
        raise BizError(
            ErrCode.EMAIL_SEND_FAILED,
            "邮件发送失败，请检查 Gmail 配置或稍后重试",
        ) from exc


def _send_via_smtp(
    config: EmailConfig, to_email: str, code: str, purpose: str
) -> None:
    actual_to = resolve_recipient(config, to_email)
    label = PURPOSE_LABELS.get(purpose, "验证码")
    minutes = max(1, config.code_ttl_seconds // 60)
    lines = [
        f"你的{label}验证码是：{code}",
        f"验证码 {minutes} 分钟内有效，请勿泄露给他人。",
        "如果这不是你本人的操作，请忽略这封邮件。",
    ]
    if actual_to != to_email:
        lines.append(f"测试模式：原收件邮箱为 {to_email}")
    _send_message(
        config,
        actual_to,
        f"【积分星球】{label}验证码 {code}",
        lines,
    )


def send_test_email(db: Session, to_email: str | None = None) -> dict:
    config = get_email_config(db)
    if config.dev_mode:
        raise BizError(
            ErrCode.PARAM_ERROR,
            "当前为开发模式，不会真实发送测试邮件；请关闭开发模式并保存 Gmail 配置",
        )
    if not config.configured:
        raise BizError(
            ErrCode.PARAM_ERROR, "请先保存发信 Gmail 邮箱和应用专用密码"
        )
    explicit = bool(to_email and to_email.strip())
    target = (
        normalize_email(to_email)
        if explicit
        else (config.email_test_recipient or config.smtp_user)
    )
    if explicit:
        actual_to = target
        if actual_to.lower().endswith("@example.com"):
            actual_to = config.email_test_recipient or config.smtp_user
    else:
        actual_to = resolve_recipient(config, target)
    lines = [
        "这是一封来自积分星球后台的测试邮件，说明邮箱配置可以正常发信。",
        f"SMTP：{config.smtp_host}:{config.smtp_port}",
    ]
    if actual_to != target:
        lines.append(f"测试模式：原收件邮箱为 {target}")
    _send_message(config, actual_to, "【积分星球】邮箱配置测试", lines)
    return {
        "sent_to": actual_to,
        "from": config.smtp_from or config.smtp_user,
        "test_mode": actual_to != target,
    }


def request_email_code(db: Session, email: str, purpose: str) -> dict:
    email = normalize_email(email)
    if purpose not in PURPOSE_LABELS:
        raise BizError(ErrCode.PARAM_ERROR, "验证码用途不正确")
    if purpose == "register":
        exists = db.scalar(select(User.id).where(User.email == email))
        if exists is not None:
            raise BizError(ErrCode.EMAIL_REGISTERED, "邮箱已注册")
    elif purpose in ("login", "change_password"):
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            raise BizError(ErrCode.EMAIL_NOT_REGISTERED, "邮箱未注册")
        if user.status != 1:
            raise BizError(ErrCode.ACCOUNT_DISABLED, "账号已被禁用")

    config = get_email_config(db)
    now = utcnow()
    latest = db.scalar(
        select(EmailCode)
        .where(EmailCode.email == email, EmailCode.purpose == purpose)
        .order_by(EmailCode.id.desc())
        .limit(1)
    )
    if (
        latest is not None
        and latest.used_at is None
        and (now - latest.created_at).total_seconds()
        < config.code_resend_seconds
    ):
        remaining = max(
            1,
            math.ceil(
                config.code_resend_seconds
                - (now - latest.created_at).total_seconds()
            ),
        )
        raise BizError(
            ErrCode.EMAIL_CODE_RATE_LIMITED,
            f"验证码发送过于频繁，请 {remaining} 秒后再试",
        )

    # 新验证码发出后，之前未使用的旧验证码立即失效
    db.execute(
        update(EmailCode)
        .where(
            EmailCode.email == email,
            EmailCode.purpose == purpose,
            EmailCode.used_at.is_(None),
        )
        .values(used_at=now)
    )
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.add(
        EmailCode(
            email=email,
            purpose=purpose,
            code_hash=_code_hash(email, purpose, code),
            expires_at=now + timedelta(seconds=config.code_ttl_seconds),
            created_at=now,
        )
    )
    db.flush()

    if config.dev_mode:
        logger.info(
            "email code (dev mode): email=%s purpose=%s code=%s",
            email,
            purpose,
            code,
        )
    else:
        _send_via_smtp(config, email, code, purpose)

    return {
        "email": email,
        "expires_in": config.code_ttl_seconds,
        "resend_after": config.code_resend_seconds,
        "dev_code": code if config.dev_mode else None,
    }


def verify_email_code(
    db: Session,
    email: str,
    purpose: str,
    code: str,
    *,
    consume: bool = True,
) -> EmailCode:
    email = normalize_email(email)
    text = (code or "").strip()
    now = utcnow()
    row = db.scalar(
        select(EmailCode)
        .where(
            EmailCode.email == email,
            EmailCode.purpose == purpose,
            EmailCode.used_at.is_(None),
        )
        .order_by(EmailCode.id.desc())
        .limit(1)
    )
    if (
        row is None
        or row.expires_at < now
        or not re.fullmatch(r"\d{6}", text)
        or not hmac.compare_digest(row.code_hash, _code_hash(email, purpose, text))
    ):
        raise BizError(ErrCode.EMAIL_CODE_INVALID, "邮箱验证码无效或已过期")
    if consume:
        row.used_at = now
        db.flush()
    return row
