"""业务层单元测试（不启动 HTTP 服务）。

运行：
    python tests/test_settlement.py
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

# 必须在 import app.* 之前设置环境变量，Settings 在导入时读取
TEST_DB = Path(__file__).with_name("test_settlement.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.core.errors import BizError, ErrCode  # noqa: E402
from app.db.session import Base, SessionLocal, engine, utcnow  # noqa: E402
from app.models import (  # noqa: E402
    Order,
    OrderReward,
    Product,
    Task,
    User,
    WalletTransaction,
)
from app.services.mall import exchange_product  # noqa: E402
from app.services.orders import (  # noqa: E402
    build_reward_plan,
    create_order,
    daily_reward_per_unit,
)
from app.services.points import change_points  # noqa: E402
from app.services.serializers import order_detail_dict  # noqa: E402
from app.services.settle import settle_due_rewards  # noqa: E402

class ServiceTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()
        self.counter = 0

    def tearDown(self) -> None:
        self.db.close()
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    # ------------------------------ helpers ------------------------------ #
    def _make_user(self, points: int = 0) -> User:
        self.counter += 1
        email = f"1390000{self.counter:04d}@example.com"
        user = User(
            email=email,
            password_hash="x",
            nickname=f"测试用户{self.counter}",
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
        return user

    def _make_task(
        self,
        *,
        cycle_days: int = 3,
        unit_points: int = 100,
        total_rate: str = "0.03",
        total_units: int = 10,
        min_units: int = 1,
        per_user_limit: int = 5,
    ) -> Task:
        task = Task(
            title="测试计划",
            cycle_days=cycle_days,
            unit_points=unit_points,
            total_rate=Decimal(total_rate),
            total_units=total_units,
            sold_units=0,
            min_units=min_units,
            per_user_limit=per_user_limit,
            status=1,
        )
        self.db.add(task)
        self.db.flush()
        return task

    def _reload(self, obj):
        self.db.expire_all()
        return self.db.get(type(obj), obj.id)

    # ------------------------------ tests ------------------------------ #
    def test_change_points_writes_ledger(self):
        user = self._make_user()
        self.db.commit()

        change_points(self.db, user, 100, "admin_adjust", remark="增加")
        change_points(self.db, user, -30, "mall_spend", remark="兑换")
        self.db.commit()

        user = self._reload(user)
        self.assertEqual(user.points, 70)
        txs = (
            self.db.query(WalletTransaction)
            .filter(WalletTransaction.user_id == user.id)
            .order_by(WalletTransaction.id)
            .all()
        )
        self.assertEqual([tx.amount for tx in txs], [100, -30])
        self.assertEqual([tx.balance_after for tx in txs], [100, 70])

        with self.assertRaises(BizError) as ctx:
            change_points(self.db, user, -100, "mall_spend")
        self.assertEqual(ctx.exception.code, ErrCode.POINTS_INSUFFICIENT)
        self.db.rollback()
        self.assertEqual(self._reload(user).points, 70)

    def test_subscribe_deducts_points_and_builds_reward_plan(self):
        user = self._make_user(points=1000)
        task = self._make_task()
        self.db.commit()

        order = create_order(self.db, user, task, 2)
        self.db.commit()

        self.assertEqual(order.amount, 200)
        self.assertEqual(order.expected_reward, 6)  # 200 * 0.01 * 3
        self.assertEqual(self._reload(user).points, 800)
        self.assertEqual(self._reload(task).sold_units, 2)

        daily = [r for r in order.rewards if r.kind == "daily"]
        self.assertEqual(len(daily), 3)
        self.assertEqual(sum(r.amount for r in daily), 6)
        self.assertEqual(len(order.rewards), 3)
        self.assertTrue(all(r.kind == "daily" for r in order.rewards))

        tx = (
            self.db.query(WalletTransaction)
            .filter_by(user_id=user.id, kind="task_spend")
            .one()
        )
        self.assertEqual(tx.amount, -200)
        self.assertEqual(tx.balance_after, 800)

    def test_reward_plan_sum_is_exact_when_not_divisible(self):
        user = self._make_user(points=1000)
        task = self._make_task(
            cycle_days=7, unit_points=333, total_rate="0.0861", per_user_limit=10
        )
        self.db.commit()

        order = create_order(self.db, user, task, 1)
        self.db.commit()

        daily_total = sum(
            r.amount for r in order.rewards if r.kind == "daily"
        )
        self.assertEqual(daily_total, order.expected_reward)
        self.assertEqual(len(order.rewards), 7)
        self.assertTrue(all(r.kind == "daily" for r in order.rewards))
        self.assertEqual(order.expected_reward, Decimal("28.67"))
        self.assertEqual(
            [r.amount for r in order.rewards],
            [
                Decimal("4.10"),
                Decimal("4.10"),
                Decimal("4.10"),
                Decimal("4.10"),
                Decimal("4.09"),
                Decimal("4.09"),
                Decimal("4.09"),
            ],
        )

    def test_rewards_are_due_every_24_hours_from_purchase(self):
        user = self._make_user(points=1000)
        task = self._make_task(cycle_days=3)
        self.db.commit()
        start = datetime(2026, 1, 1, 13, 7, 45, 123456)

        order = create_order(self.db, user, task, 1, now=start)
        self.db.commit()
        self.assertEqual(order.start_at, start)
        self.assertEqual(order.end_at, start + timedelta(hours=72))
        self.assertEqual(
            [reward.due_at for reward in order.rewards],
            [start + timedelta(hours=24 * index) for index in (1, 2, 3)],
        )
        detail = order_detail_dict(order)
        self.assertEqual(
            detail["next_reward_at"],
            (start + timedelta(hours=24)).isoformat(),
        )

        # 购买后不到 24 小时不产出，满 24 小时才产出第一期
        self.assertEqual(
            settle_due_rewards(
                self.db, user, now=start + timedelta(hours=23, minutes=59)
            ),
            0,
        )
        self.db.commit()
        self.assertEqual(
            settle_due_rewards(self.db, user, now=start + timedelta(hours=24)),
            1,
        )
        self.db.commit()
        rewards = sorted(order.rewards, key=lambda item: item.seq)
        self.assertEqual(
            [reward.status for reward in rewards],
            ["credited", "pending", "pending"],
        )

    def test_decimal_daily_rewards_are_supported(self):
        user = self._make_user(points=1000)
        task = self._make_task(
            cycle_days=7, unit_points=100, total_rate="0.084", per_user_limit=5
        )
        self.db.commit()
        self.assertEqual(daily_reward_per_unit(task), Decimal("1.20"))

        start = utcnow() - timedelta(days=8)
        order = create_order(self.db, user, task, 1, now=start)
        self.db.commit()
        self.assertEqual(order.expected_reward, Decimal("8.40"))
        self.assertEqual(
            [r.amount for r in order.rewards], [Decimal("1.20")] * 7
        )

        credited = settle_due_rewards(self.db, user, now=utcnow())
        self.db.commit()
        self.assertEqual(credited, 7)
        user = self._reload(user)
        self.assertEqual(user.points, Decimal("908.40"))
        self.assertEqual(user.total_reward, Decimal("8.40"))
        self.assertEqual(self._reload(order).status, "settled")

    def test_failed_order_leaves_no_trace(self):
        user = self._make_user(points=250)
        task = self._make_task(total_units=5, unit_points=100)
        self.db.commit()

        before_tx = self.db.query(WalletTransaction).count()
        with self.assertRaises(BizError) as ctx:
            create_order(self.db, user, task, 3)  # 需要 300，余额 250
        self.assertEqual(ctx.exception.code, ErrCode.POINTS_INSUFFICIENT)
        self.db.rollback()

        self.assertEqual(self._reload(user).points, 250)
        self.assertEqual(self._reload(task).sold_units, 0)
        self.assertEqual(self.db.query(Order).count(), 0)
        self.assertEqual(self.db.query(WalletTransaction).count(), before_tx)

    def test_settlement_is_due_based_and_idempotent(self):
        user = self._make_user(points=1000)
        task = self._make_task(cycle_days=2, unit_points=100, total_rate="0.02")
        self.db.commit()

        start = utcnow() - timedelta(days=3)
        order = create_order(self.db, user, task, 1, now=start)
        self.db.commit()

        credited = settle_due_rewards(self.db, user, now=utcnow())
        self.db.commit()
        self.assertEqual(credited, 2)  # 只有 2 天收益，不返还本金

        user = self._reload(user)
        self.assertEqual(user.points, 902)  # 1000 - 100 + 2 收益
        self.assertEqual(user.total_reward, 2)
        order = self._reload(order)
        self.assertEqual(order.status, "settled")
        self.assertEqual(
            len([r for r in order.rewards if r.status == "credited"]), 2
        )

        again = settle_due_rewards(self.db, user, now=utcnow())
        self.db.commit()
        self.assertEqual(again, 0)
        self.assertEqual(self._reload(user).points, 902)

    def test_legacy_principal_reward_is_cancelled_not_credited(self):
        user = self._make_user(points=1000)
        task = self._make_task(cycle_days=2, unit_points=100, total_rate="0.02")
        self.db.commit()

        start = utcnow() - timedelta(days=3)
        order = create_order(self.db, user, task, 1, now=start)
        self.db.commit()

        # 模拟旧版本遗留的待入账本金记录
        legacy = OrderReward(
            order_id=order.id,
            user_id=user.id,
            kind="principal",
            seq=3,
            amount=100,
            status="pending",
            due_at=start + timedelta(days=2),
        )
        self.db.add(legacy)
        self.db.commit()

        credited = settle_due_rewards(self.db, user, now=utcnow())
        self.db.commit()

        self.assertEqual(credited, 2)
        self.assertEqual(self._reload(user).points, 902)
        self.assertEqual(self._reload(user).total_reward, 2)
        self.assertEqual(self._reload(order).status, "settled")
        self.assertEqual(self._reload(legacy).status, "cancelled")
        self.assertEqual(
            self.db.query(WalletTransaction)
            .filter_by(kind="principal_back")
            .count(),
            0,
        )

    def test_partial_settlement_keeps_order_running(self):
        user = self._make_user(points=1000)
        task = self._make_task(cycle_days=3, unit_points=100, total_rate="0.03")
        self.db.commit()

        order = create_order(
            self.db, user, task, 1, now=utcnow() - timedelta(days=1)
        )
        self.db.commit()

        credited = settle_due_rewards(self.db, user, now=utcnow())
        self.db.commit()
        self.assertEqual(credited, 1)
        order = self._reload(order)
        self.assertEqual(order.status, "running")
        self.assertEqual(
            len([r for r in order.rewards if r.status == "credited"]), 1
        )

    def test_mall_exchange_deducts_points_and_stock(self):
        user = self._make_user(points=250)
        product = Product(
            title="测试商品", cover="🎁", points_price=100, stock=2, status=1
        )
        self.db.add(product)
        self.db.commit()

        order = exchange_product(self.db, user, product, 2)
        self.db.commit()

        user = self._reload(user)
        product = self._reload(product)
        self.assertEqual(user.points, 50)
        self.assertEqual(product.stock, 0)
        self.assertEqual(product.exchanged, 2)
        self.assertEqual(order.points_cost, 200)

        with self.assertRaises(BizError) as ctx:
            exchange_product(self.db, user, product, 1)
        self.assertEqual(ctx.exception.code, ErrCode.STOCK_INSUFFICIENT)
        self.db.rollback()
        self.assertEqual(self._reload(user).points, 50)

    def test_admin_ignores_share_limits(self):
        admin = self._make_user(points=1000)
        admin.is_admin = True
        user = self._make_user(points=1000)
        task = self._make_task(total_units=2, min_units=2, per_user_limit=2)
        task.sold_units = 2
        self.db.commit()

        with self.assertRaises(BizError) as ctx:
            create_order(self.db, user, task, 2)
        self.assertEqual(ctx.exception.code, ErrCode.TASK_SOLD_OUT)
        self.db.rollback()

        # 管理员可以买少于最少份数、超过剩余份数和每人限购的数量。
        first = create_order(self.db, admin, task, 1)
        self.db.commit()
        self.assertEqual(first.units, 1)
        self.assertEqual(self._reload(task).sold_units, 3)

        second = create_order(self.db, admin, task, 2)
        self.db.commit()
        self.assertEqual(second.units, 2)
        self.assertEqual(self._reload(task).sold_units, 5)
        self.assertEqual(self._reload(admin).points, 700)

if __name__ == "__main__":
    unittest.main(verbosity=2)
