"""充值/提现管理员审核业务层测试。

运行：
    python tests/test_wallet_reviews.py
"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import unittest
from decimal import Decimal

TEST_DB = Path(__file__).with_name("test_wallet_reviews.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

PIXEL = (
    "data:image/png;base64,"
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
)

from app.core.errors import BizError, ErrCode  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.models import User, WalletRequest, WalletTransaction  # noqa: E402
from app.services.points import change_points  # noqa: E402
from app.services.wallet_reviews import (  # noqa: E402
    approve_request,
    create_recharge_request,
    create_withdraw_request,
    reject_request,
)

class WalletReviewTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()
        self.admin = User(
            email="13800000000@example.com",
            password_hash="x",
            nickname="管理员",
            is_admin=True,
        )
        self.db.add(self.admin)
        self.db.commit()

    def tearDown(self) -> None:
        self.db.close()
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    def _make_user(self, phone: str, points: int = 0) -> User:
        user = User(
            email=f"{phone}@example.com",
            password_hash="x",
            nickname=f"用户{phone[-4:]}",
        )
        self.db.add(user)
        self.db.flush()
        if points:
            change_points(
                self.db,
                user,
                points,
                "admin_adjust",
                remark="测试初始积分",
            )
        self.db.commit()
        return user

    def _txs(self, user_id: int) -> list[WalletTransaction]:
        return (
            self.db.query(WalletTransaction)
            .filter(WalletTransaction.user_id == user_id)
            .order_by(WalletTransaction.id)
            .all()
        )

    def test_recharge_request_requires_admin_approval(self):
        user = self._make_user("13900000001")
        request = create_recharge_request(
            self.db, user, Decimal("100.50"), PIXEL
        )
        self.db.commit()

        self.assertEqual(request.status, "pending")
        self.assertEqual(request.proof_image, PIXEL)
        self.assertEqual(self.db.get(User, user.id).points, 0)
        self.assertEqual(self._txs(user.id), [])

        request, approved_user = approve_request(self.db, request, self.admin)
        self.db.commit()
        self.db.refresh(request)
        self.assertEqual(request.status, "approved")
        self.assertEqual(request.reviewed_by, self.admin.id)
        self.assertIsNotNone(request.reviewed_at)
        self.assertEqual(approved_user.points, Decimal("100.50"))

        txs = self._txs(user.id)
        self.assertEqual(len(txs), 1)
        self.assertEqual(txs[0].kind, "recharge")
        self.assertEqual(txs[0].amount, Decimal("100.50"))
        self.assertEqual(txs[0].balance_after, Decimal("100.50"))
        self.assertEqual(txs[0].remark, "充值审核通过")
        self.assertEqual(txs[0].ref_type, "wallet_request")
        self.assertEqual(txs[0].ref_id, request.id)

        with self.assertRaises(BizError) as ctx:
            approve_request(self.db, request, self.admin)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)

    def test_withdraw_request_requires_admin_approval(self):
        user = self._make_user("13900000002", points=200)
        request = create_withdraw_request(self.db, user, Decimal("50.25"))
        self.db.commit()

        self.assertEqual(request.status, "pending")
        self.assertEqual(self.db.get(User, user.id).points, 200)
        self.assertEqual(self._txs(user.id)[-1].kind, "admin_adjust")

        request, approved_user = approve_request(self.db, request, self.admin)
        self.db.commit()
        self.db.refresh(request)
        self.assertEqual(request.status, "approved")
        self.assertEqual(approved_user.points, Decimal("149.75"))

        txs = self._txs(user.id)
        self.assertEqual(txs[-1].kind, "withdraw")
        self.assertEqual(txs[-1].amount, Decimal("-50.25"))
        self.assertEqual(txs[-1].balance_after, Decimal("149.75"))
        self.assertEqual(txs[-1].remark, "提现审核通过")
        self.assertEqual(txs[-1].ref_type, "wallet_request")
        self.assertEqual(txs[-1].ref_id, request.id)

    def test_withdraw_request_min_one_point(self):
        user = self._make_user("13900000009", points=50)
        with self.assertRaises(BizError) as ctx:
            create_withdraw_request(self.db, user, Decimal("0.99"))
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.assertIn("至少 1", ctx.exception.message)
        self.assertEqual(
            self.db.query(WalletRequest)
            .filter(WalletRequest.kind == "withdraw")
            .count(),
            0,
        )

        request = create_withdraw_request(self.db, user, Decimal("1"))
        self.db.commit()
        self.assertEqual(request.amount, Decimal("1"))

    def test_rejected_requests_do_not_change_balance(self):
        user = self._make_user("13900000003", points=100)
        recharge = create_recharge_request(self.db, user, 50, PIXEL)
        self.db.commit()
        recharge = reject_request(self.db, recharge, self.admin, "信息有误")
        self.db.commit()
        self.assertEqual(recharge.status, "rejected")
        self.assertEqual(recharge.reject_reason, "信息有误")
        self.assertEqual(recharge.reviewed_by, self.admin.id)
        self.assertEqual(self.db.get(User, user.id).points, 100)
        self.assertEqual(
            self.db.query(WalletTransaction)
            .filter(WalletTransaction.kind == "recharge")
            .count(),
            0,
        )

        withdraw = create_withdraw_request(self.db, user, 20)
        self.db.commit()
        withdraw = reject_request(self.db, withdraw, self.admin)
        self.db.commit()
        self.assertEqual(withdraw.status, "rejected")
        self.assertIsNone(withdraw.reject_reason)
        self.assertEqual(self.db.get(User, user.id).points, 100)
        self.assertEqual(
            self.db.query(WalletTransaction)
            .filter(WalletTransaction.kind == "withdraw")
            .count(),
            0,
        )

        with self.assertRaises(BizError) as ctx:
            approve_request(self.db, withdraw, self.admin)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)

    def test_pending_withdraw_limits_and_approval_balance_check(self):
        user = self._make_user("13900000004", points=100)
        first = create_withdraw_request(self.db, user, 70)
        self.db.commit()

        with self.assertRaises(BizError) as ctx:
            create_withdraw_request(self.db, user, 40)
        self.assertEqual(ctx.exception.code, ErrCode.POINTS_INSUFFICIENT)
        self.db.rollback()

        second = create_withdraw_request(self.db, user, 30)
        self.db.commit()
        self.assertEqual(
            self.db.query(WalletRequest)
            .filter(
                WalletRequest.user_id == user.id,
                WalletRequest.status == "pending",
            )
            .count(),
            2,
        )

        # 提交申请后用户又把积分花掉了一部分，管理员通过时余额不足
        user = self.db.get(User, user.id)
        change_points(self.db, user, -50, "admin_adjust", remark="测试消费")
        self.db.commit()
        first_id, second_id = first.id, second.id
        first = self.db.get(WalletRequest, first_id)
        with self.assertRaises(BizError) as ctx:
            approve_request(self.db, first, self.admin)
        self.assertEqual(ctx.exception.code, ErrCode.POINTS_INSUFFICIENT)
        self.db.rollback()

        first = self.db.get(WalletRequest, first_id)
        second = self.db.get(WalletRequest, second_id)
        self.assertEqual(first.status, "pending")
        reject_request(self.db, first, self.admin, "余额不足")
        reject_request(self.db, second, self.admin, "余额不足")
        self.db.commit()
        self.assertEqual(self.db.get(User, user.id).points, 50)
        self.assertEqual(
            self.db.query(WalletTransaction)
            .filter(WalletTransaction.kind == "withdraw")
            .count(),
            0,
        )

    def test_recharge_requires_valid_proof_image(self):
        user = self._make_user("13900000005")
        with self.assertRaises(BizError) as ctx:
            create_recharge_request(self.db, user, 10)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.db.rollback()

        with self.assertRaises(BizError) as ctx:
            create_recharge_request(self.db, user, 10, "not-an-image")
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.db.rollback()

        request = create_recharge_request(self.db, user, 10, PIXEL)
        self.db.commit()
        self.assertEqual(request.proof_image, PIXEL)

if __name__ == "__main__":
    unittest.main(verbosity=2)
