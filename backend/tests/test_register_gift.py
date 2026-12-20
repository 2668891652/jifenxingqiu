"""注册送星球碎片：老用户补发迁移测试。"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import unittest

TEST_DB = Path(__file__).with_name("test_register_gift.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from sqlalchemy import select, text  # noqa: E402

from app.db.session import (  # noqa: E402
    Base,
    SessionLocal,
    _ensure_user_fragment_gift,
    engine,
)
from app.models import User  # noqa: E402

class RegisterFragmentGiftTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        db.add_all(
            [
                User(
                    email="gift1@example.com",
                    password_hash="x",
                    nickname="老用户一",
                    fragments=0,
                ),
                User(
                    email="gift2@example.com",
                    password_hash="x",
                    nickname="老用户二",
                    fragments=7,
                ),
                User(
                    email="giftadmin@example.com",
                    password_hash="x",
                    nickname="管理员",
                    fragments=100,
                    is_admin=True,
                ),
            ]
        )
        db.commit()
        db.close()

    def tearDown(self) -> None:
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    def test_old_users_get_two_fragments_once(self):
        # 模拟旧库没有 fragment_gift_granted 字段。
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE users DROP COLUMN fragment_gift_granted"))

        _ensure_user_fragment_gift()
        db = SessionLocal()
        try:
            users = db.scalars(select(User).order_by(User.id)).all()
            self.assertEqual([user.fragments for user in users], [2, 9, 102])
            self.assertTrue(all(user.fragment_gift_granted for user in users))
        finally:
            db.close()

        # 再次执行不会重复补发。
        _ensure_user_fragment_gift()
        db = SessionLocal()
        try:
            users = db.scalars(select(User).order_by(User.id)).all()
            self.assertEqual([user.fragments for user in users], [2, 9, 102])
        finally:
            db.close()

if __name__ == "__main__":
    unittest.main(verbosity=2)
