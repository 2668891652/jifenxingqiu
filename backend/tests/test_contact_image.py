"""联系我们图片配置测试。"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import unittest

TEST_DB = Path(__file__).with_name("test_contact_image.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.core.errors import BizError, ErrCode  # noqa: E402
from app.db.session import Base, SessionLocal, engine  # noqa: E402
from app.services.site_settings import (  # noqa: E402
    get_contact_image,
    normalize_contact_image,
    set_contact_image,
)

PIXEL = (
    "data:image/png;base64,"
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
)

class ContactImageTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()

    def tearDown(self) -> None:
        self.db.close()
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    def test_set_and_get_contact_image(self):
        initial = get_contact_image(self.db)
        self.assertIsNone(initial["image"])
        self.assertIsNone(initial["updated_at"])

        saved = set_contact_image(self.db, PIXEL)
        self.db.commit()
        self.assertEqual(saved["image"], PIXEL)
        self.assertIsNotNone(saved["updated_at"])
        current = get_contact_image(self.db)
        self.assertEqual(current["image"], PIXEL)
        self.assertEqual(current["updated_at"], saved["updated_at"])

    def test_clear_contact_image(self):
        set_contact_image(self.db, PIXEL)
        self.db.commit()
        cleared = set_contact_image(self.db, "")
        self.db.commit()
        self.assertIsNone(cleared["image"])
        self.assertIsNone(get_contact_image(self.db)["image"])
        normalized = normalize_contact_image(None)
        self.assertIsNone(normalized)

    def test_invalid_contact_image_is_rejected(self):
        with self.assertRaises(BizError) as ctx:
            set_contact_image(self.db, "not-an-image")
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)

        with self.assertRaises(BizError) as ctx:
            set_contact_image(
                self.db, "data:image/png;base64,@@@not-base64@@@"
            )
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)

        with self.assertRaises(BizError) as ctx:
            set_contact_image(
                self.db,
                "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==",
            )
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)
        self.assertIsNone(get_contact_image(self.db)["image"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
