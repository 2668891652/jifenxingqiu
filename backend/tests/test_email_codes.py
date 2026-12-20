"""邮箱验证码测试：开发模式、Gmail SMTP、限流、过期与一次性使用。"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import re
import unittest
from datetime import timedelta
from unittest.mock import patch

TEST_DB = Path(__file__).with_name("test_email_codes.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.core.config import settings  # noqa: E402
from app.core.errors import BizError, ErrCode  # noqa: E402
from app.db.session import Base, SessionLocal, engine, utcnow  # noqa: E402
from app.models import EmailCode, User  # noqa: E402
from app.services.email_codes import (  # noqa: E402
    request_email_code,
    verify_email_code,
)

class EmailCodeTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()
        self.dev_patches = [
            patch.object(settings, "smtp_user", ""),
            patch.object(settings, "smtp_password", ""),
            patch.object(settings, "email_dev_mode", False),
            patch.object(settings, "email_test_recipient", ""),
        ]
        for item in self.dev_patches:
            item.start()
            self.addCleanup(item.stop)

    def tearDown(self) -> None:
        self.db.close()
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    def test_dev_mode_code_and_single_use(self):
        result = request_email_code(self.db, "New@Example.com", "register")
        self.db.commit()
        self.assertEqual(result["email"], "new@example.com")
        self.assertEqual(len(result["dev_code"]), 6)
        self.assertEqual(result["resend_after"], settings.email_code_resend_seconds)

        verify_email_code(
            self.db, "new@example.com", "register", result["dev_code"]
        )
        self.db.commit()
        with self.assertRaises(BizError) as ctx:
            verify_email_code(
                self.db, "new@example.com", "register", result["dev_code"]
            )
        self.assertEqual(ctx.exception.code, ErrCode.EMAIL_CODE_INVALID)

    def test_register_and_change_password_code_rules(self):
        existing = User(
            email="exists@example.com", password_hash="x", nickname="已有"
        )
        disabled = User(
            email="disabled@example.com",
            password_hash="x",
            nickname="禁用",
            status=0,
        )
        active = User(
            email="active@example.com",
            password_hash="x",
            nickname="正常",
        )
        self.db.add_all([existing, disabled, active])
        self.db.commit()

        with self.assertRaises(BizError) as ctx:
            request_email_code(self.db, "exists@example.com", "register")
        self.assertEqual(ctx.exception.code, ErrCode.EMAIL_REGISTERED)

        with self.assertRaises(BizError) as ctx:
            request_email_code(
                self.db, "missing@example.com", "change_password"
            )
        self.assertEqual(ctx.exception.code, ErrCode.EMAIL_NOT_REGISTERED)

        with self.assertRaises(BizError) as ctx:
            request_email_code(
                self.db, "disabled@example.com", "change_password"
            )
        self.assertEqual(ctx.exception.code, ErrCode.ACCOUNT_DISABLED)

        result = request_email_code(
            self.db, "active@example.com", "change_password"
        )
        self.db.commit()
        self.assertIsNotNone(result["dev_code"])

        # 登录不再发送/使用验证码
        with self.assertRaises(BizError) as ctx:
            request_email_code(self.db, "active@example.com", "login")
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)

    def test_rate_limit_and_old_code_invalidation(self):
        first = request_email_code(self.db, "flow@example.com", "register")
        self.db.commit()
        with self.assertRaises(BizError) as ctx:
            request_email_code(self.db, "flow@example.com", "register")
        self.assertEqual(ctx.exception.code, ErrCode.EMAIL_CODE_RATE_LIMITED)
        self.db.rollback()

        row = (
            self.db.query(EmailCode)
            .filter(EmailCode.email == "flow@example.com")
            .order_by(EmailCode.id.desc())
            .first()
        )
        row.created_at = utcnow() - timedelta(
            seconds=settings.email_code_resend_seconds + 1
        )
        self.db.commit()

        second = request_email_code(self.db, "flow@example.com", "register")
        self.db.commit()
        with self.assertRaises(BizError) as ctx:
            verify_email_code(
                self.db, "flow@example.com", "register", first["dev_code"]
            )
        self.assertEqual(ctx.exception.code, ErrCode.EMAIL_CODE_INVALID)
        verify_email_code(
            self.db, "flow@example.com", "register", second["dev_code"]
        )
        self.db.commit()

    def test_expired_code_is_rejected(self):
        result = request_email_code(self.db, "expire@example.com", "register")
        self.db.commit()
        row = self.db.query(EmailCode).one()
        row.expires_at = utcnow() - timedelta(seconds=1)
        self.db.commit()
        with self.assertRaises(BizError) as ctx:
            verify_email_code(
                self.db, "expire@example.com", "register", result["dev_code"]
            )
        self.assertEqual(ctx.exception.code, ErrCode.EMAIL_CODE_INVALID)

    def test_gmail_smtp_with_test_recipient(self):
        instances = []

        class FakeSMTP:
            def __init__(self, host, port, timeout=None):
                self.host = host
                self.port = port
                self.login_args = None
                self.message = None
                self.tls = False
                instances.append(self)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def ehlo(self):
                return None

            def starttls(self, context=None):
                self.tls = True

            def login(self, user, password):
                self.login_args = (user, password)

            def send_message(self, message):
                self.message = message

        with (
            patch.object(settings, "smtp_user", "owner@gmail.com"),
            patch.object(settings, "smtp_password", "app-password"),
            patch.object(settings, "smtp_from", "owner@gmail.com"),
            patch.object(settings, "email_test_recipient", "owner@gmail.com"),
            patch.object(settings, "email_dev_mode", False),
            patch("app.services.email_codes.smtplib.SMTP", FakeSMTP),
        ):
            result = request_email_code(
                self.db, "target@example.com", "register"
            )
            self.db.commit()
            self.assertIsNone(result["dev_code"])
            self.db.commit()

        self.assertEqual(len(instances), 1)
        fake = instances[0]
        self.assertEqual(fake.host, settings.smtp_host)
        self.assertEqual(fake.login_args, ("owner@gmail.com", "app-password"))
        self.assertTrue(fake.tls)
        self.assertEqual(fake.message["To"], "owner@gmail.com")
        self.assertIn("target@example.com", fake.message.get_content())
        match = re.search(r"\b(\d{6})\b", fake.message.get_content())
        self.assertIsNotNone(match)
        verify_email_code(
            self.db, "target@example.com", "register", match.group(1)
        )
        self.db.commit()

    def test_gmail_demo_email_defaults_to_smtp_user(self):
        instances = []

        class FakeSMTP:
            def __init__(self, host, port, timeout=None):
                self.message = None
                instances.append(self)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def ehlo(self):
                return None

            def starttls(self, context=None):
                return None

            def login(self, user, password):
                return None

            def send_message(self, message):
                self.message = message

        with (
            patch.object(settings, "smtp_user", "owner@gmail.com"),
            patch.object(settings, "smtp_password", "app-password"),
            patch.object(settings, "smtp_from", "owner@gmail.com"),
            patch.object(settings, "email_test_recipient", ""),
            patch.object(settings, "email_dev_mode", False),
            patch("app.services.email_codes.smtplib.SMTP", FakeSMTP),
        ):
            result = request_email_code(
                self.db, "demo@example.com", "register"
            )
            self.db.commit()
            self.assertIsNone(result["dev_code"])

        self.assertEqual(len(instances), 1)
        message = instances[0].message
        self.assertEqual(message["To"], "owner@gmail.com")
        self.assertIn("demo@example.com", message.get_content())

if __name__ == "__main__":
    unittest.main(verbosity=2)
