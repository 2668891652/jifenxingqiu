"""充值、提现与转赠业务层测试。

运行：
    python tests/test_wallet_ops.py
"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import unittest
from decimal import Decimal

TEST_DB = Path(__file__).with_name("test_wallet_ops.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.core.errors import BizError, ErrCode  # noqa: E402
from app.core.user_ids import internal_user_id, public_uid  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.models import User, WalletTransaction  # noqa: E402
from app.services.points import change_points  # noqa: E402
from app.services.wallet_ops import (  # noqa: E402
    recharge_points,
    transfer_points,
    withdraw_points,
)

class WalletOpsTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()

    def tearDown(self) -> None:
        self.db.close()
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    def _make_user(
        self, phone: str, points: int = 0, status: int = 1
    ) -> User:
        user = User(
            email=f"{phone}@example.com",
            password_hash="x",
            nickname=f"用户{phone[-4:]}",
            status=status,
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

    def test_recharge_and_withdraw_write_ledger(self):
        user = self._make_user("13900000001")
        recharge_points(self.db, user, 100)
        self.db.commit()
        withdraw_points(self.db, user, 40)
        self.db.commit()

        self.db.expire_all()
        user = self.db.get(User, user.id)
        self.assertEqual(user.points, 60)
        txs = (
            self.db.query(WalletTransaction)
            .filter(WalletTransaction.user_id == user.id)
            .order_by(WalletTransaction.id)
            .all()
        )
        self.assertEqual(
            [(tx.kind, tx.amount, tx.balance_after) for tx in txs],
            [("recharge", 100, 100), ("withdraw", -40, 60)],
        )
        self.assertEqual(txs[0].remark, "充值")
        self.assertEqual(txs[1].remark, "提现")

    def test_withdraw_insufficient_raises(self):
        user = self._make_user("13900000002", points=30)
        with self.assertRaises(BizError) as ctx:
            withdraw_points(self.db, user, 50)
        self.assertEqual(ctx.exception.code, ErrCode.POINTS_INSUFFICIENT)
        self.db.rollback()

        self.db.expire_all()
        user = self.db.get(User, user.id)
        self.assertEqual(user.points, 30)
        self.assertEqual(
            self.db.query(WalletTransaction)
            .filter(WalletTransaction.kind == "withdraw")
            .count(),
            0,
        )

    def test_transfer_moves_points_and_writes_both_ledgers(self):
        sender = self._make_user("13900000003", points=200)
        recipient = self._make_user("13900000004")
        sender_id = sender.id
        recipient_id = recipient.id

        out_sender, out_recipient = transfer_points(
            self.db,
            sender,
            recipient.email,
            80,
            remark="学习基金",
        )
        self.db.commit()
        self.assertEqual(out_sender.points, 120)
        self.assertEqual(out_recipient.points, 80)

        self.db.expire_all()
        self.assertEqual(self.db.get(User, sender_id).points, 120)
        self.assertEqual(self.db.get(User, recipient_id).points, 80)
        sender_tx = (
            self.db.query(WalletTransaction)
            .filter(
                WalletTransaction.user_id == sender_id,
                WalletTransaction.kind == "transfer_out",
            )
            .one()
        )
        recipient_tx = (
            self.db.query(WalletTransaction)
            .filter(
                WalletTransaction.user_id == recipient_id,
                WalletTransaction.kind == "transfer_in",
            )
            .one()
        )
        self.assertEqual(sender_tx.amount, -80)
        self.assertEqual(sender_tx.ref_type, "transfer")
        self.assertEqual(sender_tx.ref_id, recipient_id)
        self.assertIn("转赠给", sender_tx.remark)
        self.assertIn("学习基金", sender_tx.remark)
        self.assertEqual(recipient_tx.amount, 80)
        self.assertEqual(recipient_tx.ref_type, "transfer")
        self.assertEqual(recipient_tx.ref_id, sender_id)
        self.assertIn("来自", recipient_tx.remark)
        self.assertIn("学习基金", recipient_tx.remark)

    def test_transfer_rejects_self_unknown_and_disabled(self):
        sender = self._make_user("13900000005", points=100)
        disabled = self._make_user("13900000006", status=0)
        sender_id = sender.id
        disabled_id = disabled.id

        with self.assertRaises(BizError) as ctx:
            transfer_points(self.db, sender, sender.email, 10)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.db.rollback()

        with self.assertRaises(BizError) as ctx:
            transfer_points(self.db, sender, "13900009999", 10)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.db.rollback()

        with self.assertRaises(BizError) as ctx:
            transfer_points(self.db, sender, disabled.email, 10)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.db.rollback()

        self.db.expire_all()
        self.assertEqual(self.db.get(User, sender_id).points, 100)
        self.assertEqual(self.db.get(User, disabled_id).points, 0)
        self.assertEqual(
            self.db.query(WalletTransaction)
            .filter(
                WalletTransaction.kind.in_(("transfer_out", "transfer_in"))
            )
            .count(),
            0,
        )

    def test_transfer_by_public_uid(self):
        sender = self._make_user("13900000009", points=100)
        recipient = self._make_user("13900000010")
        self.assertEqual(public_uid(1), "100001")
        self.assertEqual(public_uid(2), "514567")
        self.assertEqual(public_uid(3), "672215")
        uid = public_uid(recipient.id)
        self.assertEqual(uid, "514567")
        self.assertTrue(184990 <= int(uid) <= 999999)
        self.assertEqual(internal_user_id(uid), recipient.id)

        out_sender, out_recipient = transfer_points(
            self.db, sender, uid, 30
        )
        self.db.commit()
        self.assertEqual(out_sender.points, 70)
        self.assertEqual(out_recipient.points, 30)

        self.db.expire_all()
        txs = (
            self.db.query(WalletTransaction)
            .filter(WalletTransaction.kind == "transfer_out")
            .all()
        )
        self.assertEqual(len(txs), 1)
        self.assertEqual(txs[0].amount, -30)
        self.assertEqual(txs[0].ref_id, recipient.id)

    def test_decimal_recharge_withdraw_and_transfer(self):
        sender = self._make_user("13900000011")
        recipient = self._make_user("13900000012")
        sender_id = sender.id
        recipient_id = recipient.id

        recharge_points(self.db, sender, Decimal("100.50"))
        self.db.commit()
        withdraw_points(self.db, sender, Decimal("40.25"))
        self.db.commit()
        transfer_points(
            self.db, sender, recipient.email, Decimal("10.10")
        )
        self.db.commit()

        self.db.expire_all()
        sender = self.db.get(User, sender_id)
        recipient = self.db.get(User, recipient_id)
        self.assertEqual(sender.points, Decimal("50.15"))
        self.assertEqual(recipient.points, Decimal("10.10"))
        txs = (
            self.db.query(WalletTransaction)
            .filter(WalletTransaction.user_id == sender_id)
            .order_by(WalletTransaction.id)
            .all()
        )
        self.assertEqual(
            [tx.amount for tx in txs],
            [Decimal("100.50"), Decimal("-40.25"), Decimal("-10.10")],
        )

    def test_transfer_insufficient_leaves_balances_unchanged(self):
        sender = self._make_user("13900000007", points=30)
        recipient = self._make_user("13900000008")
        sender_id = sender.id
        recipient_id = recipient.id

        with self.assertRaises(BizError) as ctx:
            transfer_points(self.db, sender, recipient.email, 50)
        self.assertEqual(ctx.exception.code, ErrCode.POINTS_INSUFFICIENT)
        self.db.rollback()

        self.db.expire_all()
        self.assertEqual(self.db.get(User, sender_id).points, 30)
        self.assertEqual(self.db.get(User, recipient_id).points, 0)
        self.assertEqual(
            self.db.query(WalletTransaction)
            .filter(
                WalletTransaction.kind.in_(("transfer_out", "transfer_in"))
            )
            .count(),
            0,
        )

    def test_withdraw_and_transfer_min_one_point(self):
        sender = self._make_user("13900000013", points=100)
        recipient = self._make_user("13900000014")
        sender_id = sender.id
        recipient_id = recipient.id

        with self.assertRaises(BizError) as ctx:
            withdraw_points(self.db, sender, Decimal("0.99"))
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.assertIn("至少 1", ctx.exception.message)

        with self.assertRaises(BizError) as ctx:
            transfer_points(self.db, sender, recipient.email, Decimal("0.99"))
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.assertIn("至少 1", ctx.exception.message)
        self.db.rollback()

        # 1 个起：刚好 1 个可以正常提现和转赠
        withdraw_points(self.db, sender, Decimal("1"))
        transfer_points(self.db, sender, recipient.email, Decimal("1"))
        self.db.commit()
        self.db.expire_all()
        self.assertEqual(self.db.get(User, sender_id).points, 98)
        self.assertEqual(self.db.get(User, recipient_id).points, 1)

if __name__ == "__main__":
    unittest.main(verbosity=2)
