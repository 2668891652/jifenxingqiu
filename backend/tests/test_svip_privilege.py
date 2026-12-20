"""SVIP 特权测试：下级认购计划时，SVIP 上级立即获得认购积分的 5%。"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import unittest
from decimal import Decimal

TEST_DB = Path(__file__).with_name("test_svip_privilege.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.core.errors import BizError, ErrCode  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.models import Order, Task, User, WalletTransaction  # noqa: E402
from app.services.invites import create_invite_code, get_invite_info  # noqa: E402
from app.services.orders import create_order  # noqa: E402
from app.services.points import change_points  # noqa: E402

class SvipPrivilegeTestCase(unittest.TestCase):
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
        self, phone: str, points: int = 0, level: str | None = None
    ) -> User:
        user = User(
            email=f"{phone}@example.com",
            password_hash="x",
            nickname=f"用户{phone[-4:]}",
            **({"level": level} if level else {}),
        )
        self.db.add(user)
        self.db.flush()
        if points:
            change_points(
                self.db, user, points, "admin_adjust", remark="测试初始积分"
            )
        self.db.commit()
        return user

    def _make_task(
        self,
        *,
        plan_type: str = "standard",
        unit_points: int = 200,
        cycle_days: int = 2,
        total_rate: str = "0.02",
    ) -> Task:
        task = Task(
            title="测试计划",
            plan_type=plan_type,
            cycle_days=cycle_days,
            unit_points=unit_points,
            total_rate=Decimal(total_rate),
            total_units=20,
            min_units=1,
            per_user_limit=10,
        )
        self.db.add(task)
        self.db.commit()
        return task

    def _svip_txs(self, user_id: int):
        return (
            self.db.query(WalletTransaction)
            .filter(
                WalletTransaction.user_id == user_id,
                WalletTransaction.kind == "svip_privilege",
            )
            .order_by(WalletTransaction.id)
            .all()
        )

    def test_indirect_svip_ancestor_gets_5_percent_immediately(self):
        svip = self._make_user("13900000001", level="svip")
        create_invite_code(self.db, svip)
        middle = self._make_user("13900000002")
        create_invite_code(self.db, middle, invited_by=svip.id)
        buyer = self._make_user("13900000003", points=1000)
        create_invite_code(self.db, buyer, invited_by=middle.id)
        task = self._make_task(plan_type="standard", unit_points=200)
        self.db.commit()

        order = create_order(self.db, buyer, task, 1)
        self.db.commit()
        self.db.expire_all()
        self.assertEqual(self.db.get(User, buyer.id).points, Decimal("800.00"))
        self.assertEqual(self.db.get(User, middle.id).points, Decimal("0.00"))
        self.assertEqual(self.db.get(User, svip.id).points, Decimal("10.00"))

        txs = self._svip_txs(svip.id)
        self.assertEqual(len(txs), 1)
        tx = txs[0]
        self.assertEqual(tx.amount, Decimal("10.00"))
        self.assertEqual(tx.ref_type, "order")
        self.assertEqual(tx.ref_id, order.id)
        self.assertIn("SVIP特权奖励 5%", tx.remark)
        self.assertEqual(
            get_invite_info(self.db, svip)["team_reward_total"], 10.0
        )

    def test_multiple_svip_ancestors_each_get_5_percent_on_standard_plan(self):
        top_svip = self._make_user("13900000004", level="svip")
        create_invite_code(self.db, top_svip)
        direct_svip = self._make_user("13900000005", level="svip")
        create_invite_code(self.db, direct_svip, invited_by=top_svip.id)
        buyer = self._make_user("13900000006", points=1000)
        create_invite_code(self.db, buyer, invited_by=direct_svip.id)
        task = self._make_task(
            plan_type="standard", unit_points=100, cycle_days=2, total_rate="0.02"
        )
        self.db.commit()

        create_order(self.db, buyer, task, 1)
        self.db.commit()
        self.db.expire_all()
        self.assertEqual(self.db.get(User, buyer.id).points, Decimal("900.00"))
        self.assertEqual(
            self.db.get(User, direct_svip.id).points, Decimal("5.00")
        )
        self.assertEqual(self.db.get(User, top_svip.id).points, Decimal("5.00"))
        self.assertEqual(len(self._svip_txs(direct_svip.id)), 1)
        self.assertEqual(len(self._svip_txs(top_svip.id)), 1)

    def test_trial_plan_does_not_trigger_svip_privilege(self):
        top_svip = self._make_user("13900000012", level="svip")
        create_invite_code(self.db, top_svip)
        direct_svip = self._make_user("13900000013", level="svip")
        create_invite_code(self.db, direct_svip, invited_by=top_svip.id)
        buyer = self._make_user("13900000014", points=1000)
        create_invite_code(self.db, buyer, invited_by=direct_svip.id)
        task = self._make_task(
            plan_type="trial", unit_points=100, cycle_days=2, total_rate="0.02"
        )
        self.db.commit()

        create_order(self.db, buyer, task, 1)
        self.db.commit()
        self.db.expire_all()
        self.assertEqual(self.db.get(User, buyer.id).points, Decimal("900.00"))
        self.assertEqual(self.db.get(User, direct_svip.id).points, Decimal("0.00"))
        self.assertEqual(self.db.get(User, top_svip.id).points, Decimal("0.00"))
        self.assertEqual(self._svip_txs(direct_svip.id), [])
        self.assertEqual(self._svip_txs(top_svip.id), [])

    def test_non_svip_or_self_svip_does_not_receive(self):
        normal = self._make_user("13900000007")
        create_invite_code(self.db, normal)
        buyer = self._make_user("13900000008", points=1000)
        create_invite_code(self.db, buyer, invited_by=normal.id)
        task = self._make_task()
        self.db.commit()

        create_order(self.db, buyer, task, 1)
        self.db.commit()
        self.assertEqual(self._svip_txs(normal.id), [])
        self.assertEqual(self._svip_txs(buyer.id), [])

        # 自己是 SVIP，但自己不是自己的“下面的人”
        svip_buyer = self._make_user(
            "13900000009", points=1000, level="svip"
        )
        create_invite_code(self.db, svip_buyer, invited_by=normal.id)
        self.db.commit()
        create_order(self.db, svip_buyer, task, 1)
        self.db.commit()
        self.assertEqual(self._svip_txs(svip_buyer.id), [])
        self.assertEqual(self._svip_txs(normal.id), [])

    def test_failed_order_does_not_pay_svip(self):
        svip = self._make_user("13900000010", level="svip")
        create_invite_code(self.db, svip)
        buyer = self._make_user("13900000011", points=50)
        create_invite_code(self.db, buyer, invited_by=svip.id)
        task = self._make_task(unit_points=200)
        self.db.commit()

        with self.assertRaises(BizError) as ctx:
            create_order(self.db, buyer, task, 1)
        self.assertEqual(ctx.exception.code, ErrCode.POINTS_INSUFFICIENT)
        self.db.rollback()

        self.db.expire_all()
        self.assertEqual(self.db.get(User, svip.id).points, Decimal("0.00"))
        self.assertEqual(self._svip_txs(svip.id), [])
        self.assertEqual(self.db.query(Order).count(), 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
