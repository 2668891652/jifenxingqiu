"""建库 + 演示数据（会清空当前数据库，适合教学项目反复重置）。"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from datetime import timedelta
from decimal import Decimal

from app.core.security import hash_password
from app.db.session import Base, SessionLocal, engine, utcnow
from app.models import Announcement, Product, Task, User
from app.services.invites import create_invite_code, ensure_invite_code
from app.services.orders import create_order
from app.services.points import change_points
from app.services.settle import settle_due_rewards

BULK_USER_COUNT = 300

def bulk_user_specs() -> list[dict]:
    """生成 300 个批量演示用户（邮箱 13700000001@example.com 起）。"""
    surnames = [
        "王", "李", "张", "刘", "陈", "杨", "黄", "赵", "吴", "周",
        "徐", "孙", "马", "朱", "胡", "郭", "何", "高", "林", "罗",
    ]
    givens = [
        "伟", "芳", "娜", "敏", "静", "丽", "强", "磊", "军", "洋",
        "勇", "艳", "杰", "娟", "涛",
    ]
    now = utcnow()
    specs = []
    for index in range(BULK_USER_COUNT):
        number = index + 1
        specs.append(
            {
                "email": f"13700000{number:03d}@example.com",
                "nickname": (
                    surnames[index % len(surnames)]
                    + givens[(index // len(surnames)) % len(givens)]
                ),
                "status": 0 if index % 25 == 24 else 1,
                "points_cents": 50000 + (index * 1373) % 450001,
                "created_at": now
                - timedelta(
                    days=(index * 7) % 330,
                    minutes=(index * 13) % 1440,
                ),
            }
        )
    return specs

def main() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        admin = User(
            email="13800000000@example.com",
            password_hash=hash_password("admin123"),
            nickname="管理员",
            is_admin=True,
            level="svip",
        )
        demo_a = User(
            email="13900000001@example.com",
            password_hash=hash_password("123456"),
            nickname="小星",
        )
        demo_b = User(
            email="13900000002@example.com",
            password_hash=hash_password("123456"),
            nickname="阿月",
        )
        extra_specs = [
            ("13900000003@example.com", "小明", 1200, 1),
            ("13900000004@example.com", "小红", 800, 1),
            ("13900000005@example.com", "阿杰", 2560, 0),
            ("13900000006@example.com", "小雨", 0, 1),
            ("13900000007@example.com", "老王", 5000, 1),
            ("13900000008@example.com", "小美", 360, 1),
        ]
        extra_users = [
            User(
                email=email,
                password_hash=hash_password("123456"),
                nickname=nickname,
                status=status,
            )
            for email, nickname, _points, status in extra_specs
        ]
        db.add_all([admin, demo_a, demo_b, *extra_users])
        db.flush()

        for user in (demo_a, demo_b):
            change_points(
                db,
                user,
                3000,
                "admin_adjust",
                remark="初始积分",
            )

        for (
            _email,
            _nickname,
            target_points,
            _status,
        ), user in zip(extra_specs, extra_users):
            if target_points > 0:
                change_points(
                    db,
                    user,
                    target_points,
                    "admin_adjust",
                    remark="初始积分",
                )

        xiaoming, xiaohong, _ajie, _xiaoyu, _laowang, xiaomei = extra_users
        # 演示邀请链：小星 → 小明 → 小红 → 小美
        ensure_invite_code(db, demo_a)
        create_invite_code(db, xiaoming, invited_by=demo_a.id)
        create_invite_code(db, xiaohong, invited_by=xiaoming.id)
        create_invite_code(db, xiaomei, invited_by=xiaohong.id)

        bulk_specs = bulk_user_specs()
        bulk_password_hash = hash_password("123456")
        bulk_users = [
            User(
                email=spec["email"],
                password_hash=bulk_password_hash,
                nickname=spec["nickname"],
                status=spec["status"],
                created_at=spec["created_at"],
            )
            for spec in bulk_specs
        ]
        db.add_all(bulk_users)
        db.flush()
        for spec, user in zip(bulk_specs, bulk_users):
            if spec["points_cents"] > 0:
                change_points(
                    db,
                    user,
                    Decimal(spec["points_cents"]) / Decimal(100),
                    "admin_adjust",
                    remark="初始积分",
                )

        # 批量用户按顺序轮流分配给 6 位启用中的演示用户，每人 50 个直推
        leaders = [demo_a, demo_b, xiaoming, xiaohong, _xiaoyu, _laowang]
        for leader in leaders:
            ensure_invite_code(db, leader)
        for index, user in enumerate(bulk_users):
            leader = leaders[index % len(leaders)]
            create_invite_code(db, user, invited_by=leader.id)

        tasks = [
            Task(
                title="新手体验计划",
                subtitle="用少量积分开始一份收益计划",
                cover="🌱",
                tag="新人专享",
                plan_type="trial",
                fragment_reward=1,
                cycle_days=7,
                unit_points=100,
                total_rate=Decimal("0.0840"),
                total_units=100,
                sold_units=12,
                min_units=1,
                per_user_limit=5,
                description=(
                    "认购后每 24 小时产生一期收益；到期只结算每期收益，不返还认购所用积分。"
                ),
            ),
            Task(
                title="每日积分计划",
                subtitle="周期短、门槛低",
                cover="📅",
                tag="稳健",
                plan_type="standard",
                fragment_reward=2,
                cycle_days=3,
                unit_points=200,
                total_rate=Decimal("0.0240"),
                total_units=50,
                sold_units=5,
                min_units=1,
                per_user_limit=3,
                description="周期 3 天，购买后每 24 小时产生一期积分收益；到期后不返还认购所用积分。",
            ),
            Task(
                title="进阶挑战计划",
                subtitle="周期更长，收益更可观",
                cover="🚀",
                tag="进阶",
                plan_type="standard",
                fragment_reward=10,
                cycle_days=14,
                unit_points=500,
                total_rate=Decimal("0.2100"),
                total_units=30,
                sold_units=3,
                min_units=2,
                per_user_limit=2,
                description="最少认购 2 份，周期 14 天。",
            ),
            Task(
                title="限时体验计划",
                subtitle="限时开放，先到先得",
                cover="⏳",
                tag="限时",
                plan_type="trial",
                fragment_reward=5,
                cycle_days=2,
                unit_points=50,
                total_rate=Decimal("0.0200"),
                total_units=20,
                sold_units=20,
                min_units=1,
                per_user_limit=1,
                description="本期限量份额已售罄。",
            ),
        ]
        db.add_all(tasks)
        db.flush()

        products = [
            Product(title="贴纸套装", cover="/products/sticker.svg", points_price=100, stock=50, description="可爱贴纸一套"),
            Product(title="咖啡兑换券", cover="/products/coffee.svg", points_price=300, stock=20, description="电子兑换券"),
            Product(title="帆布袋", cover="/products/tote.svg", points_price=800, stock=5, description="帆布袋一个"),
            Product(title="机械键盘", cover="/products/keyboard.svg", points_price=3000, stock=2, description="键盘一把"),
            Product(title="笔记本", cover="/products/notebook.svg", points_price=500, stock=10, description="笔记本一本"),
            Product(title="限量徽章", cover="/products/badge.svg", points_price=1200, stock=0, description="库存为 0，暂时无法兑换"),
        ]
        db.add_all(products)
        db.flush()

        announcements = [
            Announcement(
                title="欢迎来到积分星球",
                content="欢迎使用积分星球。你可以在积分计划中选择计划，在积分商城兑换商品，也可以邀请好友加入团队。",
                is_top=True,
            ),
        ]
        db.add_all(announcements)
        db.flush()

        now = utcnow()

        # 演示用户 1：一笔已到期的订单（会全部结算）
        create_order(db, demo_a, tasks[0], 2, now=now - timedelta(days=10))
        settle_due_rewards(db, demo_a, now=now)

        # 演示用户 1：一笔运行中的订单（只入账已到期的部分）
        create_order(db, demo_a, tasks[1], 1, now=now - timedelta(days=1))
        settle_due_rewards(db, demo_a, now=now)

        db.commit()

        print("种子数据完成：")
        print("  管理员    13800000000@example.com / admin123")
        print("  演示用户A 13900000001@example.com / 123456（有小星的历史订单）")
        print("  演示用户B 13900000002@example.com / 123456")
        print("  额外演示用户 13900000003~08@example.com / 123456（13900000005@example.com 默认禁用）")
        print("  演示邀请链: 小星 → 小明 → 小红 → 小美")
        print("  批量演示用户 300 个: 13700000001~13700000300@example.com / 123456")
        print("  批量邀请关系: 6 位团队长各 50 个直推")
        print("任务数:", len(tasks), "商品数:", len(products), "公告数:", len(announcements))
    finally:
        db.close()

if __name__ == "__main__":
    main()
