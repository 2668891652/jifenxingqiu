"""星球碎片赠送测试：只能给直推下级赠送体验计划。"""

import os
import unittest
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

TEST_DB = Path(__file__).with_name("test_fragment_gifts.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.core.errors import BizError, ErrCode  # noqa: E402
from app.core.user_ids import public_uid  # noqa: E402
from app.db.session import Base, SessionLocal, engine, utcnow  # noqa: E402
from app.models import Order, Task, User, WalletTransaction  # noqa: E402
from app.services.fragments import (  # noqa: E402
    FRAGMENT_GIFT_COST,
    get_gift_options,
    gift_experience_plan,
)
from app.services.invites import create_invite_code  # noqa: E402
from app.services.points import change_points  # noqa: E402
from app.services.settle import settle_due_rewards  # noqa: E402


class FragmentGiftTestCase(unittest.TestCase):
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
        phone: str,
        *,
        points: int = 0,
        fragments: int = 0,
        verified: bool = True,
    ) -> User:
        user = User(
            email=f"{phone}@example.com",
            password_hash="x",
            nickname=f"用户{phone[-4:]}",
            fragments=fragments,
            identity_verified=verified,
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
        plan_type: str = "trial",
        fragment_reward: int = 5,
        total_units: int = 10,
        sold_units: int = 0,
    ) -> Task:
        task = Task(
            title="体验计划" if plan_type == "trial" else "普通计划",
            plan_type=plan_type,
            fragment_reward=fragment_reward,
            cycle_days=2,
            unit_points=100,
            total_rate=Decimal("0.02"),
            total_units=total_units,
            sold_units=sold_units,
            min_units=1,
            per_user_limit=5,
        )
        self.db.add(task)
        self.db.commit()
        return task

    def test_gift_creates_experience_plan_for_direct_downline(self):
        giver = self._make_user(
            "13900000001", fragments=2, verified=True
        )
        create_invite_code(self.db, giver)
        recipient = self._make_user("13900000002", points=100)
        create_invite_code(self.db, recipient, invited_by=giver.id)
        task = self._make_task(plan_type="trial", fragment_reward=5)
        self.db.commit()

        options = get_gift_options(self.db, giver)
        self.assertEqual(options["cost"], FRAGMENT_GIFT_COST)
        self.assertEqual(options["fragments"], 2)
        self.assertEqual(
            [item["uid"] for item in options["recipients"]],
            [public_uid(recipient.id)],
        )
        self.assertTrue(options["recipients"][0]["identity_verified"])
        self.assertEqual([item["id"] for item in options["plans"]], [task.id])

        order, cost = gift_experience_plan(self.db, giver, recipient, task)
        self.db.commit()
        self.db.expire_all()
        giver = self.db.get(User, giver.id)
        recipient = self.db.get(User, recipient.id)
        order = self.db.get(Order, order.id)

        self.assertEqual(cost, 1)
        self.assertEqual(giver.fragments, 1)
        self.assertEqual(recipient.points, Decimal("100.00"))
        self.assertEqual(recipient.fragments, 0)
        self.assertEqual(recipient.level, "trial")
        self.assertEqual(order.user_id, recipient.id)
        self.assertEqual(order.task_id, task.id)
        self.assertEqual(order.payment_mode, "fragments")
        self.assertEqual(order.fragments_cost, 1)
        self.assertEqual(order.fragments_gained, 0)
        self.assertEqual(order.expected_reward, Decimal("2.00"))
        self.assertEqual(self.db.get(Task, task.id).sold_units, 1)

        # 下级持有体验计划后按每期产出；直推上级仍按体验计划规则获得每期 50%
        settle_due_rewards(
            self.db, recipient, now=utcnow() + timedelta(hours=24)
        )
        self.db.commit()
        self.db.expire_all()
        self.assertEqual(self.db.get(User, recipient.id).points, Decimal("101.00"))
        self.assertEqual(self.db.get(User, giver.id).points, Decimal("0.50"))
        tx = (
            self.db.query(WalletTransaction)
            .filter_by(user_id=giver.id, kind="team_commission")
            .one()
        )
        self.assertEqual(tx.amount, Decimal("0.50"))

    def test_gift_rejects_non_direct_and_self(self):
        giver = self._make_user("13900000003", fragments=5)
        create_invite_code(self.db, giver)
        middle = self._make_user("13900000004")
        create_invite_code(self.db, middle, invited_by=giver.id)
        indirect = self._make_user("13900000005")
        create_invite_code(self.db, indirect, invited_by=middle.id)
        task = self._make_task()
        self.db.commit()

        with self.assertRaises(BizError) as ctx:
            gift_experience_plan(self.db, giver, indirect, task)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.assertIn("直推下级", ctx.exception.message)
        self.db.rollback()

        with self.assertRaises(BizError) as ctx:
            gift_experience_plan(self.db, giver, giver, task)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.assertIn("直推下级", ctx.exception.message)
        self.db.rollback()

        self.db.expire_all()
        self.assertEqual(self.db.get(User, giver.id).fragments, 5)
        self.assertEqual(self.db.query(Order).count(), 0)

    def test_gift_rejects_non_trial_plan_and_insufficient_fragments(self):
        giver = self._make_user("13900000006", fragments=0)
        create_invite_code(self.db, giver)
        recipient = self._make_user("13900000007")
        create_invite_code(self.db, recipient, invited_by=giver.id)
        standard = self._make_task(plan_type="standard")
        trial = self._make_task(plan_type="trial")
        self.db.commit()

        with self.assertRaises(BizError) as ctx:
            gift_experience_plan(self.db, giver, recipient, standard)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.assertIn("体验计划", ctx.exception.message)
        self.db.rollback()

        with self.assertRaises(BizError) as ctx:
            gift_experience_plan(self.db, giver, recipient, trial)
        self.assertEqual(ctx.exception.code, ErrCode.FRAGMENT_INSUFFICIENT)
        self.db.rollback()

        self.db.expire_all()
        self.assertEqual(self.db.get(User, giver.id).fragments, 0)
        self.assertEqual(self.db.query(Order).count(), 0)

    def test_gift_requires_identity_verified(self):
        giver = self._make_user(
            "13900000008", fragments=5, verified=False
        )
        create_invite_code(self.db, giver)
        recipient = self._make_user("13900000009")
        create_invite_code(self.db, recipient, invited_by=giver.id)
        task = self._make_task()
        self.db.commit()

        with self.assertRaises(BizError) as ctx:
            gift_experience_plan(self.db, giver, recipient, task)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.assertIn("身份认证", ctx.exception.message)
        self.db.rollback()
        self.db.expire_all()
        self.assertEqual(self.db.get(User, giver.id).fragments, 5)
        self.assertEqual(self.db.query(Order).count(), 0)

    def test_gift_recipient_requires_identity_verified(self):
        giver = self._make_user(
            "13900000010", fragments=3, verified=True
        )
        create_invite_code(self.db, giver)
        recipient = self._make_user("13900000011", verified=False)
        create_invite_code(self.db, recipient, invited_by=giver.id)
        task = self._make_task()
        self.db.commit()

        options = get_gift_options(self.db, giver)
        self.assertEqual(len(options["recipients"]), 1)
        self.assertFalse(options["recipients"][0]["identity_verified"])

        with self.assertRaises(BizError) as ctx:
            gift_experience_plan(self.db, giver, recipient, task)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.assertIn("身份认证", ctx.exception.message)
        self.db.rollback()
        self.db.expire_all()
        self.assertEqual(self.db.get(User, giver.id).fragments, 3)
        self.assertEqual(self.db.query(Order).count(), 0)
        self.assertEqual(self.db.get(Task, task.id).sold_units, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
