"""团队奖励业务层测试：计划每期产出时给直推/上上级发放。

运行：
    python tests/test_team_commission.py
"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import unittest
from datetime import datetime, timedelta
from decimal import Decimal

TEST_DB = Path(__file__).with_name("test_team_commission.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.models import Task, User, WalletTransaction  # noqa: E402
from app.services.invites import create_invite_code, get_invite_info  # noqa: E402
from app.services.orders import create_order  # noqa: E402
from app.services.points import change_points  # noqa: E402
from app.services.settle import settle_due_rewards  # noqa: E402

class TeamCommissionTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()
        self.start = datetime(2026, 1, 1, 13, 7, 45, 123456)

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

    def _make_task(
        self, plan_type: str, total_rate: str = "0.02"
    ) -> Task:
        task = Task(
            title="体验计划" if plan_type == "trial" else "普通计划",
            plan_type=plan_type,
            cycle_days=2,
            unit_points=100,
            total_rate=Decimal(total_rate),
            total_units=10,
            min_units=1,
            per_user_limit=10,
        )
        self.db.add(task)
        self.db.commit()
        return task

    def _commissions(self, user_id: int | None = None):
        query = self.db.query(WalletTransaction).filter(
            WalletTransaction.kind == "team_commission"
        )
        if user_id is not None:
            query = query.filter(WalletTransaction.user_id == user_id)
        return query.order_by(WalletTransaction.id).all()

    def test_trial_plan_direct_upline_gets_50_percent(self):
        direct = self._make_user("13900000001")
        create_invite_code(self.db, direct)
        user = self._make_user("13900000002", points=1000)
        create_invite_code(self.db, user, invited_by=direct.id)
        task = self._make_task("trial", "0.02")
        self.db.commit()

        order = create_order(self.db, user, task, 1, now=self.start)
        self.db.commit()
        first_reward = order.rewards[0]
        self.assertEqual(first_reward.amount, Decimal("1.00"))

        credited = settle_due_rewards(
            self.db, user, now=self.start + timedelta(hours=24)
        )
        self.db.commit()
        self.assertEqual(credited, 1)
        self.db.expire_all()
        self.assertEqual(self.db.get(User, user.id).points, Decimal("901.00"))
        self.assertEqual(self.db.get(User, direct.id).points, Decimal("0.50"))

        commissions = self._commissions(direct.id)
        self.assertEqual(len(commissions), 1)
        tx = commissions[0]
        self.assertEqual(tx.amount, Decimal("0.50"))
        self.assertEqual(tx.balance_after, Decimal("0.50"))
        self.assertEqual(tx.ref_type, "order_reward")
        self.assertEqual(tx.ref_id, first_reward.id)
        self.assertIn("50%", tx.remark)
        self.assertIn("体验计划", tx.remark)
        self.assertEqual(get_invite_info(self.db, direct)["team_reward_total"], 0.5)

        # 重复结算不会重复发放团队奖励
        self.assertEqual(
            settle_due_rewards(
                self.db, user, now=self.start + timedelta(hours=24)
            ),
            0,
        )
        self.db.commit()
        self.assertEqual(len(self._commissions(direct.id)), 1)

    def test_standard_plan_direct_10_and_second_5_percent(self):
        top = self._make_user("13900000001")
        create_invite_code(self.db, top)
        direct = self._make_user("13900000002")
        create_invite_code(self.db, direct, invited_by=top.id)
        user = self._make_user("13900000003", points=1000)
        create_invite_code(self.db, user, invited_by=direct.id)
        task = self._make_task("standard", "0.20")
        self.db.commit()

        order = create_order(self.db, user, task, 1, now=self.start)
        self.db.commit()
        self.assertEqual(order.rewards[0].amount, Decimal("10.00"))

        self.assertEqual(
            settle_due_rewards(
                self.db, user, now=self.start + timedelta(hours=24)
            ),
            1,
        )
        self.db.commit()
        self.db.expire_all()
        self.assertEqual(self.db.get(User, user.id).points, Decimal("910.00"))
        self.assertEqual(self.db.get(User, direct.id).points, Decimal("1.00"))
        self.assertEqual(self.db.get(User, top.id).points, Decimal("0.50"))

        self.assertEqual(
            settle_due_rewards(
                self.db, user, now=self.start + timedelta(hours=48)
            ),
            1,
        )
        self.db.commit()
        self.db.expire_all()
        self.assertEqual(self.db.get(User, user.id).points, Decimal("920.00"))
        self.assertEqual(self.db.get(User, direct.id).points, Decimal("2.00"))
        self.assertEqual(self.db.get(User, top.id).points, Decimal("1.00"))
        self.assertEqual(len(self._commissions(direct.id)), 2)
        self.assertEqual(len(self._commissions(top.id)), 2)
        self.assertEqual(
            [tx.amount for tx in self._commissions(direct.id)],
            [Decimal("1.00"), Decimal("1.00")],
        )
        self.assertEqual(
            [tx.amount for tx in self._commissions(top.id)],
            [Decimal("0.50"), Decimal("0.50")],
        )
        self.assertIn("直推奖励 10%", self._commissions(direct.id)[0].remark)
        self.assertIn("上上级奖励 5%", self._commissions(top.id)[0].remark)
        self.assertEqual(get_invite_info(self.db, direct)["team_reward_total"], 2.0)
        self.assertEqual(get_invite_info(self.db, top)["team_reward_total"], 1.0)

    def test_no_inviter_means_no_commission(self):
        user = self._make_user("13900000004", points=1000)
        task = self._make_task("standard", "0.20")
        self.db.commit()

        create_order(self.db, user, task, 1, now=self.start)
        self.db.commit()
        settle_due_rewards(self.db, user, now=self.start + timedelta(hours=24))
        self.db.commit()
        self.assertEqual(self.db.get(User, user.id).points, Decimal("910.00"))
        self.assertEqual(self._commissions(), [])

    def test_trial_plan_does_not_pay_second_level(self):
        top = self._make_user("13900000005")
        create_invite_code(self.db, top)
        direct = self._make_user("13900000006")
        create_invite_code(self.db, direct, invited_by=top.id)
        user = self._make_user("13900000007", points=1000)
        create_invite_code(self.db, user, invited_by=direct.id)
        task = self._make_task("trial", "0.02")
        self.db.commit()

        create_order(self.db, user, task, 1, now=self.start)
        self.db.commit()
        settle_due_rewards(self.db, user, now=self.start + timedelta(hours=24))
        self.db.commit()
        self.db.expire_all()
        self.assertEqual(self.db.get(User, direct.id).points, Decimal("0.50"))
        self.assertEqual(self.db.get(User, top.id).points, Decimal("0"))
        self.assertEqual(self._commissions(top.id), [])

if __name__ == "__main__":
    unittest.main(verbosity=2)
