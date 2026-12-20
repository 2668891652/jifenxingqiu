"""模拟身份认证业务层测试。

运行：
    python tests/test_identity.py
"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import unittest

TEST_DB = Path(__file__).with_name("test_identity.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.core.errors import BizError, ErrCode  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.models import User  # noqa: E402
from app.services.accounts import (  # noqa: E402
    require_identity_verified,
    revoke_identity,
    verify_identity,
)

class IdentityTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()
        self.user = User(
            email="13900000001@example.com",
            password_hash="x",
            nickname="测试用户",
        )
        self.db.add(self.user)
        self.db.commit()

    def tearDown(self) -> None:
        self.db.close()
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    def test_verify_identity_saves_mock_name_and_masked_number(self):
        full_number = "110101199001011237"
        verify_identity(self.user, "张三", full_number)
        self.db.commit()
        self.db.refresh(self.user)

        self.assertTrue(self.user.identity_verified)
        self.assertEqual(self.user.identity_name, "张三")
        self.assertEqual(self.user.identity_number_masked, "110***********1237")
        self.assertIsNotNone(self.user.identity_verified_at)
        self.assertNotIn(full_number, self.user.identity_number_masked)
        self.assertFalse(hasattr(self.user, "identity_number"))

    def test_verify_identity_accepts_lowercase_x(self):
        verify_identity(self.user, "李四", "11010119900101127x")
        self.db.commit()
        self.db.refresh(self.user)
        self.assertEqual(self.user.identity_number_masked, "110***********127X")

    def test_verify_identity_rejects_invalid_input(self):
        with self.assertRaises(BizError) as ctx:
            verify_identity(self.user, "张", "110101199001011237")
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)

        with self.assertRaises(BizError) as ctx:
            verify_identity(self.user, "张三", "12345")
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)

        self.assertFalse(self.user.identity_verified)
        self.assertIsNone(self.user.identity_name)

    def test_verify_identity_validates_name_region_birthdate_and_checksum(self):
        invalid_cases = [
            ("张三123", "110101199001011237", "姓名"),
            ("张三", "110101199001011234", "校验位"),
            ("张三", "110101199002301234", "出生日期"),
            ("张三", "990101199001011234", "地区码"),
        ]
        for name, number, keyword in invalid_cases:
            with self.assertRaises(BizError) as ctx:
                verify_identity(self.user, name, number)
            self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
            self.assertIn(keyword, ctx.exception.message)
            self.assertFalse(self.user.identity_verified)

    def test_activity_identity_guard(self):
        with self.assertRaises(BizError) as ctx:
            require_identity_verified(self.user)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.assertIn("身份认证", ctx.exception.message)

        verify_identity(self.user, "张三", "110101199001011237")
        self.db.commit()
        require_identity_verified(self.user)

    def test_already_verified_is_rejected(self):
        verify_identity(self.user, "张三", "110101199001011237")
        self.db.commit()
        with self.assertRaises(BizError) as ctx:
            verify_identity(self.user, "李四", "110101199001011245")
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.db.refresh(self.user)
        self.assertEqual(self.user.identity_name, "张三")
        self.assertEqual(self.user.identity_number_masked, "110***********1237")

    def test_revoke_identity_clears_fields_and_allows_reverify(self):
        verify_identity(self.user, "张三", "110101199001011237")
        self.db.commit()
        revoke_identity(self.user)
        self.db.commit()
        self.db.refresh(self.user)
        self.assertFalse(self.user.identity_verified)
        self.assertIsNone(self.user.identity_name)
        self.assertIsNone(self.user.identity_number_masked)
        self.assertIsNone(self.user.identity_verified_at)

        with self.assertRaises(BizError) as ctx:
            require_identity_verified(self.user)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)

        verify_identity(self.user, "李四", "110101199001011245")
        self.db.commit()
        self.db.refresh(self.user)
        self.assertTrue(self.user.identity_verified)
        self.assertEqual(self.user.identity_name, "李四")
        self.assertEqual(self.user.identity_number_masked, "110***********1245")

if __name__ == "__main__":
    unittest.main(verbosity=2)
