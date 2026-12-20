"""星球碎片业务层测试：认购计划时按计划配置赠送碎片。"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import unittest
from decimal import Decimal

TEST_DB = Path(__file__).with_name("test_fragments.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.core.errors import BizError, ErrCode  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.models import Order, Task, User  # noqa: E402
from app.services.orders import create_order  # noqa: E402
from app.services.points import change_points  # noqa: E402
from app.services.serializers import order_dict, user_dict  # noqa: E402

class FragmentTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()

    def tearDown(self) -> None:
        self.db.close()
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    def _make_user(self, phone: str, points: int = 1000) -> User:
        user = User(
            email=f"{phone}@example.com",
            password_hash="x",
            nickname="测试用户",
        )
        self.db.add(user)
        self.db.flush()
        change_points(self.db, user, points, "admin_adjust", remark="测试初始积分")
        self.db.commit()
        return user

    def _make_task(self, fragment_reward: int) -> Task:
        task = Task(
            title="测试计划",
            plan_type="standard",
            fragment_reward=fragment_reward,
            cycle_days=2,
            unit_points=100,
            total_rate=Decimal("0.02"),
            total_units=20,
            min_units=1,
            per_user_limit=10,
        )
        self.db.add(task)
        self.db.commit()
        return task

    def test_buying_plan_grants_fragments_per_unit(self):
        user = self._make_user("13900000001")
        task = self._make_task(fragment_reward=3)
        order = create_order(self.db, user, task, 2)
        self.db.commit()
        self.db.expire_all()

        user = self.db.get(User, user.id)
        order = self.db.get(Order, order.id)
        self.assertEqual(order.fragments_gained, 6)
        self.assertEqual(user.fragments, 6)
        self.assertEqual(order_dict(order)["fragments_gained"], 6)
        self.assertEqual(user_dict(user)["fragments"], 6)
        self.assertEqual(user.points, Decimal("800.00"))

    def test_zero_fragment_reward_grants_nothing(self):
        user = self._make_user("13900000002")
        task = self._make_task(fragment_reward=0)
        order = create_order(self.db, user, task, 2)
        self.db.commit()
        self.db.expire_all()
        self.assertEqual(self.db.get(Order, order.id).fragments_gained, 0)
        self.assertEqual(self.db.get(User, user.id).fragments, 0)

    def test_failed_order_does_not_grant_fragments(self):
        user = self._make_user("13900000003", points=50)
        task = self._make_task(fragment_reward=5)
        with self.assertRaises(BizError) as ctx:
            create_order(self.db, user, task, 1)
        self.assertEqual(ctx.exception.code, ErrCode.POINTS_INSUFFICIENT)
        self.db.rollback()
        self.db.expire_all()
        self.assertEqual(self.db.get(User, user.id).fragments, 0)
        self.assertEqual(self.db.query(Order).count(), 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
