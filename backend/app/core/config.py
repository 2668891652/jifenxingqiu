"""全局配置。

只用标准库读取 .env 和环境变量，后端因此只需要 4 个直接依赖。
"""

import os
from pathlib import Path

# backend/ 目录（本文件在 backend/app/core/config.py）
BACKEND_DIR = Path(__file__).resolve().parents[2]


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            # 已存在的环境变量优先
            os.environ.setdefault(key, value)


def _get_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def _get_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


class Settings:
    def __init__(self) -> None:
        _load_env_file(BACKEND_DIR / ".env")

        self.app_name: str = os.environ.get("APP_NAME", "积分星球 API")
        self.api_prefix: str = os.environ.get("API_PREFIX", "/api/v1")

        self.secret_key: str = os.environ.get("SECRET_KEY", "dev-secret-change-me")
        self.jwt_algorithm: str = "HS256"
        self.access_token_expire_minutes: int = _get_int(
            "ACCESS_TOKEN_EXPIRE_MINUTES", 60 * 24 * 7
        )

        self.database_url: str = os.environ.get("DATABASE_URL", "sqlite:///./points.db")
        self.cors_origins: str = os.environ.get("CORS_ORIGINS", "*")

        self.register_gift_points: int = _get_int("REGISTER_GIFT_POINTS", 0)
        self.register_gift_fragments: int = _get_int("REGISTER_GIFT_FRAGMENTS", 2)
        self.pbkdf2_iterations: int = _get_int("PBKDF2_ITERATIONS", 120_000)
        # 后台自动结算到期收益的间隔（秒）；设为 0 可关闭自动结算
        self.auto_settle_interval_seconds: int = _get_int(
            "AUTO_SETTLE_INTERVAL_SECONDS", 30
        )

        # Gmail SMTP：用于发送注册 / 登录 / 改密码邮箱验证码
        self.smtp_host: str = os.environ.get("SMTP_HOST", "smtp.gmail.com").strip()
        self.smtp_port: int = _get_int("SMTP_PORT", 587)
        self.smtp_user: str = os.environ.get("SMTP_USER", "").strip()
        self.smtp_password: str = (
            os.environ.get("SMTP_PASSWORD", "").replace(" ", "").strip()
        )
        self.smtp_from: str = (
            os.environ.get("SMTP_FROM", "").strip() or self.smtp_user
        )
        # 可选：把所有验证码实际发到这个测试邮箱（例如自己的 Gmail）
        self.email_test_recipient: str = os.environ.get(
            "EMAIL_TEST_RECIPIENT", ""
        ).strip()
        self.email_code_ttl_seconds: int = _get_int(
            "EMAIL_CODE_TTL_SECONDS", 600
        )
        self.email_code_resend_seconds: int = _get_int(
            "EMAIL_CODE_RESEND_SECONDS", 60
        )
        self.email_dev_mode: bool = _get_bool("EMAIL_DEV_MODE", False)

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def smtp_configured(self) -> bool:
        return bool(self.smtp_user and self.smtp_password)


settings = Settings()
