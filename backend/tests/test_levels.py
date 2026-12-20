"""用户等级自动规则测试。

运行：
    python tests/test_levels.py
"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import unittest
from decimal import Decimal

TEST_DB = Path(__file__).with_name("test_levels.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.models import Task, User  # noqa: E402
from app.services.levels import sync_user_level  # noqa: E402
from app.services.orders import create_order  # noqa: E402
from app.services.points import change_points  # noqa: E402

class LevelRuleTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()

    def tearDown(self) -> None:
        self.db.close()
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    def _make_user(self, phone: str, points: int = 1000, level: str | None = None) -> User:
        user = User(
            email=f"{phone}@example.com",
            password_hash="x",
            nickname=f"用户{phone[-4:]}",
            **({"level": level} if level else {}),
        )
        self.db.add(user)
        self.db.flush()
        change_points(
            self.db,
            user,
            points,
            "admin_adjust",
            remark="测试初始积分",
        )
        self.db.commit()
        return user

    def _make_task(self, title: str, plan_type: str) -> Task:
        task = Task(
            title=title,
            plan_type=plan_type,
            cycle_days=2,
            unit_points=100,
            total_rate=Decimal("0.0200"),
            total_units=10,
            min_units=1,
            per_user_limit=10,
        )
        self.db.add(task)
        self.db.commit()
        return task

    def test_new_user_is_normal_without_orders(self):
        user = self._make_user("13900000001")
        self.assertEqual(user.level, "normal")
        self.assertEqual(sync_user_level(self.db, user), "normal")
        self.db.commit()
        self.assertEqual(self.db.get(User, user.id).level, "normal")

    def test_only_trial_plans_set_trial(self):
        user = self._make_user("13900000002")
        trial = self._make_task("新手体验计划", "trial")
        create_order(self.db, user, trial, 1)
        self.db.commit()
        self.assertEqual(self.db.get(User, user.id).level, "trial")

        another_trial = self._make_task("限时体验计划", "trial")
        create_order(self.db, user, another_trial, 1)
        self.db.commit()
        self.assertEqual(self.db.get(User, user.id).level, "trial")

    def test_other_plan_upgrades_to_vip(self):
        user = self._make_user("13900000003")
        trial = self._make_task("新手体验计划", "trial")
        standard = self._make_task("每日积分计划", "standard")

        create_order(self.db, user, trial, 1)
        self.db.commit()
        self.assertEqual(self.db.get(User, user.id).level, "trial")

        create_order(self.db, user, standard, 1)
        self.db.commit()
        self.assertEqual(self.db.get(User, user.id).level, "vip")

        create_order(self.db, user, trial, 1)
        self.db.commit()
        self.assertEqual(self.db.get(User, user.id).level, "vip")

    def test_svip_is_only_changed_by_admin(self):
        svip = self._make_user("13900000004", level="svip")
        trial = self._make_task("新手体验计划", "trial")
        standard = self._make_task("每日积分计划", "standard")

        create_order(self.db, svip, trial, 1)
        create_order(self.db, svip, standard, 1)
        self.db.commit()
        self.assertEqual(self.db.get(User, svip.id).level, "svip")

        admin = User(
            email="13800000000@example.com",
            password_hash="x",
            nickname="管理员",
            is_admin=True,
            level="svip",
        )
        self.db.add(admin)
        self.db.flush()
        change_points(
            self.db,
            admin,
            1000,
            "admin_adjust",
            remark="测试初始积分",
        )
        self.db.commit()
        create_order(self.db, admin, trial, 1)
        self.db.commit()
        self.assertEqual(self.db.get(User, admin.id).level, "svip")

if __name__ == "__main__":
    unittest.main(verbosity=2)
