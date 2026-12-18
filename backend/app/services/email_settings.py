"""管理员后台邮箱配置：读取、保存与生效规则。"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.email import normalize_email
from app.core.errors import BizError, ErrCode
from app.core.secret_box import decrypt_secret, encrypt_secret
from app.db.session import utcnow
from app.models import EmailSetting
from app.schemas import EmailSettingIn


@dataclass
class EmailConfig:
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str
    smtp_from: str
    email_test_recipient: str
    dev_mode: bool
    code_ttl_seconds: int
    code_resend_seconds: int
    source: str
    updated_at: datetime | None = None

    @property
    def configured(self) -> bool:
        return bool(self.smtp_user and self.smtp_password)


def get_email_config(db: Session) -> EmailConfig:
    row = db.get(EmailSetting, 1)
    if row is None:
        env_configured = bool(settings.smtp_user and settings.smtp_password)
        return EmailConfig(
            smtp_host=settings.smtp_host,
            smtp_port=settings.smtp_port,
            smtp_user=settings.smtp_user,
            smtp_password=settings.smtp_password,
            smtp_from=settings.smtp_from,
            email_test_recipient=settings.email_test_recipient,
            dev_mode=bool(settings.email_dev_mode or not env_configured),
            code_ttl_seconds=settings.email_code_ttl_seconds,
            code_resend_seconds=settings.email_code_resend_seconds,
            source="env",
            updated_at=None,
        )
    password = decrypt_secret(row.smtp_password_enc)
    configured = bool(row.smtp_user and password)
    return EmailConfig(
        smtp_host=row.smtp_host or "smtp.gmail.com",
        smtp_port=row.smtp_port or 587,
        smtp_user=row.smtp_user or "",
        smtp_password=password,
        smtp_from=row.smtp_from or row.smtp_user or "",
        email_test_recipient=row.email_test_recipient or "",
        dev_mode=bool(row.dev_mode) or not configured,
        code_ttl_seconds=row.code_ttl_seconds or 600,
        code_resend_seconds=row.code_resend_seconds or 60,
        source="database",
        updated_at=row.updated_at,
    )


def email_settings_dict(db: Session) -> dict:
    config = get_email_config(db)
    return {
        "smtp_host": config.smtp_host,
        "smtp_port": config.smtp_port,
        "smtp_user": config.smtp_user,
        "smtp_from": config.smtp_from,
        "email_test_recipient": config.email_test_recipient,
        "dev_mode": config.dev_mode,
        "code_ttl_seconds": config.code_ttl_seconds,
        "code_resend_seconds": config.code_resend_seconds,
        "has_password": bool(config.smtp_password),
        "configured": config.configured,
        "source": config.source,
        "updated_at": (
            config.updated_at.isoformat() if config.updated_at else None
        ),
    }


def save_email_config(db: Session, body: EmailSettingIn) -> dict:
    existing = db.get(EmailSetting, 1)
    if existing is None:
        existing_password = settings.smtp_password
        row = EmailSetting(id=1, updated_at=utcnow())
        db.add(row)
    else:
        existing_password = decrypt_secret(existing.smtp_password_enc)
        row = existing

    smtp_user = (
        normalize_email(body.smtp_user) if body.smtp_user.strip() else ""
    )
    smtp_from = (
        normalize_email(body.smtp_from)
        if body.smtp_from.strip()
        else smtp_user
    )
    test_recipient = (
        normalize_email(body.email_test_recipient)
        if body.email_test_recipient.strip()
        else ""
    )
    provided_password = (
        (body.smtp_password or "").replace(" ", "").strip()
    )
    password = provided_password or existing_password
    dev_mode = bool(body.dev_mode)
    host = body.smtp_host.strip() or "smtp.gmail.com"
    if not dev_mode:
        if not smtp_user:
            raise BizError(ErrCode.PARAM_ERROR, "请填写发信 Gmail 邮箱")
        if not password:
            raise BizError(
                ErrCode.PARAM_ERROR,
                "请填写 Google 应用专用密码，或开启开发模式",
            )

    row.smtp_host = host
    row.smtp_port = body.smtp_port
    row.smtp_user = smtp_user
    row.smtp_password_enc = encrypt_secret(password) if password else ""
    row.smtp_from = smtp_from
    row.email_test_recipient = test_recipient
    row.dev_mode = dev_mode
    row.code_ttl_seconds = body.code_ttl_seconds
    row.code_resend_seconds = body.code_resend_seconds
    row.updated_at = utcnow()
    db.flush()
    return email_settings_dict(db)


def resolve_recipient(config: EmailConfig, to_email: str) -> str:
    """确定实际收件人：测试收件箱优先；@example.com 演示邮箱回落到发信 Gmail。"""
    if config.email_test_recipient:
        return config.email_test_recipient
    if to_email.lower().endswith("@example.com") and config.smtp_user:
        return config.smtp_user
    return to_email
