"""充值提示与提现备注测试。"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import unittest

TEST_DB = Path(__file__).with_name("test_recharge_prompt.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.core.errors import BizError, ErrCode  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.models import User  # noqa: E402
from app.services.serializers import wallet_request_dict  # noqa: E402
from app.services.site_settings import (  # noqa: E402
    get_recharge_prompt,
    get_recharge_prompt_setting,
    set_recharge_prompt,
)
from app.services.wallet_reviews import create_withdraw_request  # noqa: E402

class RechargePromptTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()
        self.user = User(
            email="withdraw@example.com",
            password_hash="x",
            nickname="提现用户",
            points=100,
        )
        self.db.add(self.user)
        self.db.commit()

    def tearDown(self) -> None:
        self.db.close()
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    def test_withdraw_remark_is_saved_and_serialized(self):
        request = create_withdraw_request(
            self.db, self.user, 20, remark="  支付宝：test@example.com  "
        )
        self.db.commit()
        self.db.refresh(request)
        self.assertEqual(request.remark, "支付宝：test@example.com")
        data = wallet_request_dict(request, user=self.user)
        self.assertEqual(data["remark"], "支付宝：test@example.com")
        self.assertEqual(data["kind"], "withdraw")

        blank = create_withdraw_request(self.db, self.user, 10, remark="   ")
        self.db.commit()
        self.assertIsNone(blank.remark)

    def test_recharge_prompt_set_and_clear(self):
        self.assertEqual(get_recharge_prompt(self.db), "")
        saved = set_recharge_prompt(
            self.db, "  请转账到支付宝 test@example.com，并备注注册邮箱  "
        )
        self.db.commit()
        self.assertEqual(
            saved["text"], "请转账到支付宝 test@example.com，并备注注册邮箱"
        )
        self.assertIsNotNone(saved["updated_at"])
        self.assertEqual(
            get_recharge_prompt(self.db),
            "请转账到支付宝 test@example.com，并备注注册邮箱",
        )
        self.assertEqual(
            get_recharge_prompt_setting(self.db)["text"], saved["text"]
        )

        cleared = set_recharge_prompt(self.db, "")
        self.db.commit()
        self.assertEqual(cleared["text"], "")
        self.assertEqual(get_recharge_prompt(self.db), "")

    def test_recharge_prompt_rejects_too_long(self):
        for value in ("x" * 1001,):
            with self.assertRaises(BizError) as ctx:
                set_recharge_prompt(self.db, value)
            self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.db.rollback()
        self.assertEqual(get_recharge_prompt(self.db), "")

if __name__ == "__main__":
    unittest.main(verbosity=2)
