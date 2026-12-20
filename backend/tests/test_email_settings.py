"""管理员后台邮箱配置测试。"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import re
import unittest
from unittest.mock import patch

TEST_DB = Path(__file__).with_name("test_email_settings.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.core.config import settings  # noqa: E402
from app.core.errors import BizError, ErrCode  # noqa: E402
from app.core.secret_box import decrypt_secret, encrypt_secret  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.models import EmailSetting  # noqa: E402
from app.schemas import EmailSettingIn  # noqa: E402
from app.services.email_codes import (  # noqa: E402
    request_email_code,
    send_test_email,
    verify_email_code,
)
from app.services.email_settings import (  # noqa: E402
    email_settings_dict,
    get_email_config,
    save_email_config,
)

class FakeSMTP:
    instances: list["FakeSMTP"] = []

    def __init__(self, host, port, timeout=None):
        self.host = host
        self.port = port
        self.login_args = None
        self.message = None
        self.tls = False
        FakeSMTP.instances.append(self)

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

class EmailSettingsTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()
        FakeSMTP.instances = []
        self.env_patches = [
            patch.object(settings, "smtp_host", "smtp.gmail.com"),
            patch.object(settings, "smtp_port", 587),
            patch.object(settings, "smtp_user", ""),
            patch.object(settings, "smtp_password", ""),
            patch.object(settings, "smtp_from", ""),
            patch.object(settings, "email_test_recipient", ""),
            patch.object(settings, "email_dev_mode", False),
            patch.object(settings, "email_code_ttl_seconds", 600),
            patch.object(settings, "email_code_resend_seconds", 60),
        ]
        for item in self.env_patches:
            item.start()
            self.addCleanup(item.stop)

    def tearDown(self) -> None:
        self.db.close()
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    def _save(self, **overrides):
        data = {
            "smtp_host": "smtp.gmail.com",
            "smtp_port": 587,
            "smtp_user": "owner@gmail.com",
            "smtp_password": "app-password",
            "smtp_from": "",
            "email_test_recipient": "",
            "dev_mode": False,
            "code_ttl_seconds": 300,
            "code_resend_seconds": 30,
        }
        data.update(overrides)
        result = save_email_config(self.db, EmailSettingIn(**data))
        self.db.commit()
        return result

    def test_env_fallback_and_save_encrypts_password(self):
        before = email_settings_dict(self.db)
        self.assertEqual(before["source"], "env")
        self.assertTrue(before["dev_mode"])
        self.assertFalse(before["has_password"])
        self.assertNotIn("smtp_password", before)

        saved = self._save()
        self.assertEqual(saved["source"], "database")
        self.assertFalse(saved["dev_mode"])
        self.assertTrue(saved["has_password"])
        self.assertTrue(saved["configured"])
        self.assertEqual(saved["smtp_from"], "owner@gmail.com")
        self.assertEqual(saved["code_ttl_seconds"], 300)
        self.assertNotIn("smtp_password", saved)
        self.assertNotIn("smtp_password_enc", saved)

        row = self.db.get(EmailSetting, 1)
        self.assertNotIn("app-password", row.smtp_password_enc)
        self.assertEqual(decrypt_secret(row.smtp_password_enc), "app-password")
        config = get_email_config(self.db)
        self.assertEqual(config.smtp_password, "app-password")
        self.assertEqual(config.source, "database")

    def test_blank_password_preserves_existing(self):
        self._save()
        self._save(smtp_password=None, email_test_recipient="owner@gmail.com")
        config = get_email_config(self.db)
        self.assertEqual(config.smtp_password, "app-password")
        self.assertEqual(config.email_test_recipient, "owner@gmail.com")

        self._save(smtp_password="new-app-password")
        config = get_email_config(self.db)
        self.assertEqual(config.smtp_password, "new-app-password")

    def test_dev_mode_and_required_credentials(self):
        saved = self._save(
            dev_mode=True, smtp_user="", smtp_password=None
        )
        self.assertTrue(saved["dev_mode"])
        self.assertFalse(saved["has_password"])

        with self.assertRaises(BizError) as ctx:
            self._save(
                dev_mode=False, smtp_user="", smtp_password=None
            )
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.db.rollback()

        with self.assertRaises(BizError) as ctx:
            self._save(
                dev_mode=False, smtp_user="owner@gmail.com", smtp_password=None
            )
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.db.rollback()

    def test_request_code_uses_database_config(self):
        self._save(
            dev_mode=False,
            smtp_user="owner@gmail.com",
            smtp_password="app-password",
            email_test_recipient="owner@gmail.com",
            code_ttl_seconds=300,
            code_resend_seconds=30,
        )
        with patch("app.services.email_codes.smtplib.SMTP", FakeSMTP):
            result = request_email_code(
                self.db, "someone@example.com", "register"
            )
            self.db.commit()
        self.assertIsNone(result["dev_code"])
        self.assertEqual(result["expires_in"], 300)
        self.assertEqual(result["resend_after"], 30)
        self.assertEqual(len(FakeSMTP.instances), 1)
        fake = FakeSMTP.instances[0]
        self.assertEqual(fake.message["To"], "owner@gmail.com")
        self.assertEqual(fake.login_args, ("owner@gmail.com", "app-password"))
        match = re.search(r"\b(\d{6})\b", fake.message.get_content())
        self.assertIsNotNone(match)
        verify_email_code(
            self.db, "someone@example.com", "register", match.group(1)
        )
        self.db.commit()

        # 后台切回开发模式后，不再调用 SMTP，直接返回开发验证码
        self._save(
            dev_mode=True,
            smtp_password=None,
            code_ttl_seconds=300,
            code_resend_seconds=30,
        )
        with patch("app.services.email_codes.smtplib.SMTP", FakeSMTP):
            dev = request_email_code(
                self.db, "another@example.com", "register"
            )
            self.db.commit()
        self.assertIsNotNone(dev["dev_code"])
        self.assertEqual(len(FakeSMTP.instances), 1)

    def test_send_test_email(self):
        self._save(dev_mode=True, smtp_password=None)
        with self.assertRaises(BizError) as ctx:
            send_test_email(self.db)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)

        self._save(
            dev_mode=False,
            email_test_recipient="owner@gmail.com",
            smtp_password="app-password",
        )
        with patch("app.services.email_codes.smtplib.SMTP", FakeSMTP):
            result = send_test_email(self.db)
        self.assertEqual(result["sent_to"], "owner@gmail.com")
        self.assertEqual(FakeSMTP.instances[-1].message["To"], "owner@gmail.com")
        self.assertIn("测试", FakeSMTP.instances[-1].message["Subject"])

        with patch("app.services.email_codes.smtplib.SMTP", FakeSMTP):
            explicit = send_test_email(self.db, "friend@gmail.com")
        self.assertEqual(explicit["sent_to"], "friend@gmail.com")
        self.assertFalse(explicit["test_mode"])

    def test_secret_box_roundtrip(self):
        token = encrypt_secret("my-app-password")
        self.assertTrue(token.startswith("enc1:"))
        self.assertNotIn("my-app-password", token)
        self.assertEqual(decrypt_secret(token), "my-app-password")
        self.assertEqual(encrypt_secret(""), "")
        self.assertEqual(decrypt_secret(""), "")

if __name__ == "__main__":
    unittest.main(verbosity=2)
