"""收货地址业务层的单元测试。

运行：
    python tests/test_addresses.py
"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import unittest

TEST_DB = Path(__file__).with_name("test_addresses.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.core.errors import BizError, ErrCode  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.models import Address, User  # noqa: E402
from app.schemas import AddressIn  # noqa: E402
from app.services.addresses import (  # noqa: E402
    create_address,
    delete_address,
    get_user_address,
    list_addresses,
    set_default_address,
    update_address,
)

class AddressServiceTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()
        self.user1 = User(
            email="13900000001@example.com", password_hash="x", nickname="用户一"
        )
        self.user2 = User(
            email="13900000002@example.com", password_hash="x", nickname="用户二"
        )
        self.db.add_all([self.user1, self.user2])
        self.db.commit()

    def tearDown(self) -> None:
        self.db.close()
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    def _address(self, **overrides) -> AddressIn:
        data = {
            "name": "张三",
            "phone": "13900000001",
            "region": "广东省 深圳市",
            "detail": "科技园 1 号",
            "is_default": False,
        }
        data.update(overrides)
        return AddressIn(**data)

    def test_first_address_becomes_default(self):
        first = create_address(self.db, self.user1, self._address())
        self.db.commit()
        second = create_address(
            self.db, self.user1, self._address(name="李四", is_default=False)
        )
        self.db.commit()

        self.db.refresh(first)
        self.db.refresh(second)
        self.assertTrue(first.is_default)
        self.assertFalse(second.is_default)
        self.assertEqual(len(list_addresses(self.db, self.user1)), 2)

    def test_creating_default_switches_default(self):
        first = create_address(self.db, self.user1, self._address())
        self.db.commit()
        second = create_address(
            self.db, self.user1, self._address(name="李四", is_default=True)
        )
        self.db.commit()

        self.db.refresh(first)
        self.db.refresh(second)
        self.assertFalse(first.is_default)
        self.assertTrue(second.is_default)

    def test_set_default_and_update_default(self):
        first = create_address(self.db, self.user1, self._address())
        self.db.commit()
        second = create_address(
            self.db, self.user1, self._address(name="李四")
        )
        self.db.commit()

        set_default_address(self.db, self.user1, second)
        self.db.commit()
        self.db.refresh(first)
        self.db.refresh(second)
        self.assertFalse(first.is_default)
        self.assertTrue(second.is_default)

        update_address(
            self.db,
            self.user1,
            second,
            self._address(name="李四改", is_default=False),
        )
        self.db.commit()
        self.db.refresh(first)
        self.db.refresh(second)
        self.assertTrue(first.is_default)
        self.assertFalse(second.is_default)

    def test_deleting_default_promotes_other_address(self):
        first = create_address(self.db, self.user1, self._address())
        self.db.commit()
        second = create_address(
            self.db, self.user1, self._address(name="李四")
        )
        self.db.commit()

        delete_address(self.db, self.user1, first)
        self.db.commit()
        self.db.refresh(second)
        self.assertTrue(second.is_default)
        self.assertEqual(len(list_addresses(self.db, self.user1)), 1)

    def test_other_user_cannot_get_address(self):
        address = create_address(self.db, self.user1, self._address())
        self.db.commit()

        with self.assertRaises(BizError) as ctx:
            get_user_address(self.db, self.user2, address.id)
        self.assertEqual(ctx.exception.code, ErrCode.NOT_FOUND)

    def test_blank_name_rejected(self):
        # Pydantic 允许纯空格（长度 >= 1），业务层 strip 后再拒绝
        with self.assertRaises(BizError) as ctx:
            create_address(self.db, self.user1, self._address(name="   "))
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.db.rollback()
        self.assertEqual(len(list_addresses(self.db, self.user1)), 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
