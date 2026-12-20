"""禁用用户后停止计划产出测试。"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import unittest
from datetime import timedelta
from decimal import Decimal

TEST_DB = Path(__file__).with_name("test_disable_products.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.db.session import Base, SessionLocal, engine, utcnow  # noqa: E402
from app.models import Order, Task, User  # noqa: E402
from app.services.fragments import gift_experience_plan  # noqa: E402
from app.services.invites import create_invite_code  # noqa: E402
from app.services.orders import create_order, stop_user_products  # noqa: E402
from app.services.points import change_points  # noqa: E402
from app.services.settle import settle_due_rewards  # noqa: E402

class DisableProductsTestCase(unittest.TestCase):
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
        self,
        email: str,
        *,
        points: int = 0,
        fragments: int = 0,
        status: int = 1,
        level: str = "normal",
        identity_verified: bool = True,
    ) -> User:
        user = User(
            email=email,
            password_hash="x",
            nickname=email.split("@")[0],
            fragments=fragments,
            status=status,
            level=level,
            identity_verified=identity_verified,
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
        cycle_days: int = 2,
        unit_points: int = 100,
        total_rate: str = "0.02",
        total_units: int = 10,
    ) -> Task:
        task = Task(
            title="测试计划",
            plan_type=plan_type,
            cycle_days=cycle_days,
            unit_points=unit_points,
            total_rate=Decimal(total_rate),
            total_units=total_units,
            sold_units=0,
            min_units=1,
            per_user_limit=5,
            status=1,
        )
        self.db.add(task)
        self.db.commit()
        return task

    def test_stop_user_products_cancels_running_points_order(self):
        user = self._make_user("disabled-buyer@example.com", points=1000)
        task = self._make_task()
        order = create_order(self.db, user, task, 2)
        self.db.commit()
        self.assertEqual(self.db.get(User, user.id).points, 800)
        self.assertEqual(self.db.get(Task, task.id).sold_units, 2)

        result = stop_user_products(self.db, self.db.get(User, user.id))
        self.db.commit()
        self.db.expire_all()
        order = self.db.get(Order, order.id)
        user = self.db.get(User, user.id)
        task = self.db.get(Task, task.id)
        self.assertEqual(len(result), 1)
        self.assertEqual(order.status, "cancelled")
        self.assertTrue(all(r.status == "cancelled" for r in order.rewards))
        self.assertEqual(task.sold_units, 0)
        self.assertEqual(user.points, 800)  # 积分购买不退还本金
        self.assertEqual(user.level, "normal")

        self.assertEqual(stop_user_products(self.db, user), [])
        self.db.commit()

    def test_stop_user_products_does_not_refund_fragment_gift(self):
        giver = self._make_user("disabled-giver@example.com", fragments=2)
        create_invite_code(self.db, giver)
        recipient = self._make_user("disabled-recipient@example.com")
        create_invite_code(self.db, recipient, invited_by=giver.id)
        task = self._make_task(plan_type="trial")
        order, _ = gift_experience_plan(self.db, giver, recipient, task)
        self.db.commit()
        self.assertEqual(self.db.get(User, giver.id).fragments, 1)
        self.assertEqual(self.db.get(Task, task.id).sold_units, 1)
        self.assertEqual(self.db.get(User, recipient.id).level, "trial")

        result = stop_user_products(
            self.db, self.db.get(User, recipient.id)
        )
        self.db.commit()
        self.db.expire_all()
        order = self.db.get(Order, order.id)
        giver = self.db.get(User, giver.id)
        recipient = self.db.get(User, recipient.id)
        task = self.db.get(Task, task.id)
        self.assertEqual(len(result), 1)
        self.assertEqual(order.status, "cancelled")
        self.assertTrue(all(r.status == "cancelled" for r in order.rewards))
        self.assertEqual(giver.fragments, 1)  # 封禁不退回碎片
        self.assertEqual(task.sold_units, 0)
        self.assertEqual(recipient.level, "normal")

    def test_disabled_user_order_not_settled(self):
        user = self._make_user("disabled-settle@example.com", points=1000)
        task = self._make_task()
        order = create_order(self.db, user, task, 1)
        self.db.commit()
        user = self.db.get(User, user.id)
        user.status = 0
        self.db.commit()

        credited = settle_due_rewards(
            self.db, now=utcnow() + timedelta(days=3)
        )
        self.db.commit()
        self.assertEqual(credited, 0)
        self.db.expire_all()
        order = self.db.get(Order, order.id)
        self.assertEqual(order.status, "running")
        self.assertTrue(all(r.status == "pending" for r in order.rewards))
        self.assertEqual(self.db.get(User, user.id).points, 900)

    def test_disabled_upline_gets_no_team_or_svip_reward(self):
        upline = self._make_user(
            "disabled-upline@example.com", status=0, level="svip"
        )
        buyer = self._make_user("active-buyer@example.com", points=1000)
        create_invite_code(self.db, buyer, invited_by=upline.id)
        task = self._make_task()

        create_order(self.db, buyer, task, 1)
        self.db.commit()
        # SVIP 特权奖励跳过已禁用上级
        self.assertEqual(self.db.get(User, upline.id).points, 0)

        settle_due_rewards(
            self.db, now=utcnow() + timedelta(days=3)
        )
        self.db.commit()
        self.db.expire_all()
        upline = self.db.get(User, upline.id)
        self.assertEqual(upline.points, 0)
        self.assertEqual(upline.level, "svip")

if __name__ == "__main__":
    unittest.main(verbosity=2)
