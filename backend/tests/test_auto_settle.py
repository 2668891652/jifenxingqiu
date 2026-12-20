"""后台自动结算到期收益测试。"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import asyncio
import contextlib
import os
import unittest
from datetime import timedelta
from decimal import Decimal

TEST_DB = Path(__file__).with_name("test_auto_settle.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.db.session import Base, SessionLocal, engine, utcnow  # noqa: E402
from app.models import Order, OrderReward, Task, User  # noqa: E402
from app.services.auto_settle import (  # noqa: E402
    auto_settle_loop,
    settle_due_once,
)
from app.services.orders import create_order  # noqa: E402
from app.services.points import change_points  # noqa: E402

class AutoSettleTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()
        self.task = Task(
            title="自动结算测试计划",
            plan_type="standard",
            cycle_days=2,
            unit_points=100,
            total_rate=Decimal("0.02"),
            total_units=10,
            sold_units=0,
            min_units=1,
            per_user_limit=5,
            status=1,
        )
        self.db.add(self.task)
        self.db.commit()

    def tearDown(self) -> None:
        self.db.close()
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    def _make_user(self, email: str, *, points: int = 1000, status: int = 1) -> User:
        user = User(
            email=email,
            password_hash="x",
            nickname=email.split("@")[0],
            status=status,
        )
        self.db.add(user)
        self.db.flush()
        change_points(self.db, user, points, "admin_adjust", remark="测试初始积分")
        self.db.commit()
        return user

    def _make_due_order(self, user: User) -> Order:
        order = create_order(self.db, user, self.task, 1)
        self.db.commit()
        for reward in order.rewards:
            reward.due_at = utcnow() - timedelta(hours=1)
        self.db.commit()
        return order

    def test_settle_due_once_credits_and_is_idempotent(self):
        user = self._make_user("auto-once@example.com")
        order = self._make_due_order(user)
        user_id, order_id = user.id, order.id

        self.assertEqual(settle_due_once(), 2)
        self.db.expire_all()
        self.assertEqual(self.db.get(User, user_id).points, Decimal("902"))
        rewards = (
            self.db.query(OrderReward)
            .filter(OrderReward.order_id == order_id)
            .all()
        )
        self.assertEqual([r.status for r in rewards], ["credited", "credited"])

        self.assertEqual(settle_due_once(), 0)
        self.db.expire_all()
        self.assertEqual(self.db.get(User, user_id).points, Decimal("902"))

    def test_settle_due_once_skips_disabled_users(self):
        active = self._make_user("auto-active@example.com")
        disabled = self._make_user("auto-disabled@example.com")
        active_order = self._make_due_order(active)
        disabled_order = self._make_due_order(disabled)
        disabled_id = disabled.id
        self.db.expire_all()
        disabled = self.db.get(User, disabled_id)
        disabled.status = 0
        self.db.commit()

        self.assertEqual(settle_due_once(), 2)
        self.db.expire_all()
        active_rewards = (
            self.db.query(OrderReward)
            .filter(OrderReward.order_id == active_order.id)
            .all()
        )
        disabled_rewards = (
            self.db.query(OrderReward)
            .filter(OrderReward.order_id == disabled_order.id)
            .all()
        )
        self.assertTrue(all(r.status == "credited" for r in active_rewards))
        self.assertTrue(all(r.status == "pending" for r in disabled_rewards))
        self.assertEqual(self.db.get(User, disabled_id).points, Decimal("900"))

    def test_auto_settle_loop_credits_due_rewards(self):
        user = self._make_user("auto-loop@example.com")
        order = self._make_due_order(user)
        user_id, order_id = user.id, order.id

        async def run_loop():
            task = asyncio.create_task(auto_settle_loop(0.02))
            try:
                await asyncio.sleep(0.15)
            finally:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task

        asyncio.run(run_loop())
        self.db.expire_all()
        self.assertEqual(self.db.get(User, user_id).points, Decimal("902"))
        rewards = (
            self.db.query(OrderReward)
            .filter(OrderReward.order_id == order_id)
            .all()
        )
        self.assertTrue(all(r.status == "credited" for r in rewards))

if __name__ == "__main__":
    unittest.main(verbosity=2)
