"""SQLAlchemy 引擎、Base、Session 与统一 UTC 时间。"""

from datetime import datetime, timezone

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings
from app.core.levels import DEFAULT_USER_LEVEL


def utcnow() -> datetime:
    """数据库里统一存“无时区的 UTC 时间”，前端展示时再转本地时间。"""
    return datetime.now(timezone.utc).replace(tzinfo=None)


connect_args = {"check_same_thread": False} if settings.is_sqlite else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    # 导入 models 后，表才会注册到 Base.metadata
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _migrate_user_email_column()
    _ensure_user_level_column()
    _ensure_user_security_columns()
    _ensure_user_identity_columns()
    _ensure_fragment_columns()
    _ensure_user_fragment_gift()
    _migrate_task_rate_column()
    _ensure_task_plan_type()
    _migrate_product_covers()
    _ensure_wallet_request_remark()
    _ensure_wallet_request_proof()


def _migrate_user_email_column() -> None:
    """兼容旧库：users.phone 升级为 users.email，旧手机号映射为 <手机号>@example.com。"""
    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("users")}
    if "phone" in columns and "email" not in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE users RENAME COLUMN phone TO email"))
    if "email" in columns or "phone" in columns:
        with engine.begin() as conn:
            conn.execute(
                text("UPDATE users SET email = LOWER(email) WHERE email LIKE '%@%'")
            )
            conn.execute(
                text(
                    "UPDATE users SET email = LOWER(email) || '@example.com' "
                    "WHERE email NOT LIKE '%@%'"
                )
            )


_PRODUCT_COVER_FILES = {
    "贴纸套装": "/products/sticker.svg",
    "咖啡兑换券": "/products/coffee.svg",
    "帆布袋": "/products/tote.svg",
    "机械键盘": "/products/keyboard.svg",
    "笔记本": "/products/notebook.svg",
    "限量徽章": "/products/badge.svg",
}


def _migrate_product_covers() -> None:
    """兼容旧库：把商品 emoji 图标迁移为默认商品图片，后台仍可重新上传。"""
    inspector = inspect(engine)
    if "products" not in inspector.get_table_names():
        return
    with engine.begin() as conn:
        rows = conn.execute(text("SELECT id, title, cover FROM products")).fetchall()
        for product_id, title, cover in rows:
            text_cover = (cover or "").strip()
            if (
                text_cover.startswith("/")
                or text_cover.startswith("data:image/")
                or text_cover.startswith("http://")
                or text_cover.startswith("https://")
            ):
                continue
            new_cover = _PRODUCT_COVER_FILES.get(
                title, "/products/default.svg"
            )
            conn.execute(
                text("UPDATE products SET cover = :cover WHERE id = :id"),
                {"cover": new_cover, "id": product_id},
            )


def _ensure_wallet_request_remark() -> None:
    """兼容旧库：wallet_requests 增加用户填写的提现备注。"""
    inspector = inspect(engine)
    if "wallet_requests" not in inspector.get_table_names():
        return
    columns = {
        column["name"] for column in inspector.get_columns("wallet_requests")
    }
    if "remark" in columns:
        return
    with engine.begin() as conn:
        conn.execute(
            text("ALTER TABLE wallet_requests ADD COLUMN remark VARCHAR(200)")
        )


def _ensure_wallet_request_proof() -> None:
    """兼容旧库：wallet_requests 增加充值凭证图片。"""
    inspector = inspect(engine)
    if "wallet_requests" not in inspector.get_table_names():
        return
    columns = {
        column["name"] for column in inspector.get_columns("wallet_requests")
    }
    if "proof_image" in columns:
        return
    with engine.begin() as conn:
        conn.execute(
            text("ALTER TABLE wallet_requests ADD COLUMN proof_image TEXT")
        )


def _ensure_user_fragment_gift() -> None:
    """兼容旧库：注册赠送 2 个星球碎片，并给之前注册的老用户补发一次。"""
    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("users")}
    if "fragment_gift_granted" in columns:
        return
    gift = max(0, settings.register_gift_fragments)
    with engine.begin() as conn:
        conn.execute(
            text(
                "ALTER TABLE users ADD COLUMN fragment_gift_granted "
                "BOOLEAN NOT NULL DEFAULT 0"
            )
        )
        if gift > 0:
            conn.execute(
                text(
                    "UPDATE users SET fragments = COALESCE(fragments, 0) + :gift, "
                    "fragment_gift_granted = 1"
                ),
                {"gift": gift},
            )
        else:
            conn.execute(text("UPDATE users SET fragment_gift_granted = 1"))


def _ensure_user_level_column() -> None:
    """兼容旧库：升级后自动给 users 表补上 level 字段。"""
    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("users")}
    if "level" in columns:
        return
    with engine.begin() as conn:
        conn.execute(
            text(
                "ALTER TABLE users ADD COLUMN level "
                f"VARCHAR(20) NOT NULL DEFAULT '{DEFAULT_USER_LEVEL}'"
            )
        )


def _migrate_task_rate_column() -> None:
    """兼容旧库：把日收益率换算为总收益率（保持原计划收益不变）。"""
    inspector = inspect(engine)
    if "tasks" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("tasks")}
    if "daily_rate" not in columns or "total_rate" in columns:
        return
    with engine.begin() as conn:
        conn.execute(
            text("ALTER TABLE tasks RENAME COLUMN daily_rate TO total_rate")
        )
        conn.execute(
            text(
                "UPDATE tasks SET total_rate = ROUND(total_rate * cycle_days, 4)"
            )
        )


def _ensure_user_security_columns() -> None:
    """兼容旧库：补充头像和支付密码哈希字段。"""
    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("users")}
    statements = []
    if "avatar" not in columns:
        statements.append("ALTER TABLE users ADD COLUMN avatar TEXT")
    if "pay_password_hash" not in columns:
        statements.append(
            "ALTER TABLE users ADD COLUMN pay_password_hash VARCHAR(255)"
        )
    if not statements:
        return
    with engine.begin() as conn:
        for statement in statements:
            conn.execute(text(statement))


def _ensure_task_plan_type() -> None:
    """兼容旧库：补上计划类型；已有标题含“体验”的计划归为体验计划。"""
    inspector = inspect(engine)
    if "tasks" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("tasks")}
    if "plan_type" in columns:
        return
    with engine.begin() as conn:
        conn.execute(
            text(
                "ALTER TABLE tasks ADD COLUMN plan_type "
                "VARCHAR(20) NOT NULL DEFAULT 'standard'"
            )
        )
        conn.execute(
            text("UPDATE tasks SET plan_type = 'trial' WHERE title LIKE '%体验%'")
        )


def _ensure_user_identity_columns() -> None:
    """兼容旧库：补充模拟身份认证字段。"""
    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("users")}
    statements = []
    if "identity_name" not in columns:
        statements.append("ALTER TABLE users ADD COLUMN identity_name VARCHAR(50)")
    if "identity_number_masked" not in columns:
        statements.append(
            "ALTER TABLE users ADD COLUMN identity_number_masked VARCHAR(32)"
        )
    if "identity_verified" not in columns:
        statements.append(
            "ALTER TABLE users ADD COLUMN identity_verified "
            "BOOLEAN NOT NULL DEFAULT 0"
        )
    if "identity_verified_at" not in columns:
        statements.append(
            "ALTER TABLE users ADD COLUMN identity_verified_at DATETIME"
        )
    if not statements:
        return
    with engine.begin() as conn:
        for statement in statements:
            conn.execute(text(statement))


def _ensure_fragment_columns() -> None:
    """兼容旧库：补充星球碎片余额、计划赠碎片数、订单已赠碎片数。"""
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    checks = (
        ("users", "fragments", "INTEGER NOT NULL DEFAULT 0"),
        ("tasks", "fragment_reward", "INTEGER NOT NULL DEFAULT 0"),
        ("orders", "fragments_gained", "INTEGER NOT NULL DEFAULT 0"),
        ("orders", "payment_mode", "VARCHAR(20) NOT NULL DEFAULT 'points'"),
        ("orders", "fragments_cost", "INTEGER NOT NULL DEFAULT 0"),
    )
    statements = []
    for table, column, definition in checks:
        if table not in tables:
            continue
        columns = {item["name"] for item in inspector.get_columns(table)}
        if column not in columns:
            statements.append(
                f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
            )
    if not statements:
        return
    with engine.begin() as conn:
        for statement in statements:
            conn.execute(text(statement))
