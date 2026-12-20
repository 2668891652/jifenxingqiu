"""商城商品图片测试：封面校验与旧 emoji 迁移。"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import os
import unittest

TEST_DB = Path(__file__).with_name("test_product_covers.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["PBKDF2_ITERATIONS"] = "1000"

from app.core.errors import BizError, ErrCode  # noqa: E402
from app.db.session import (  # noqa: E402
    Base,
    SessionLocal,
    _migrate_product_covers,
    engine,
)
from app.models import Product  # noqa: E402
from app.services.products import normalize_product_cover  # noqa: E402

PIXEL = (
    "data:image/png;base64,"
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
)

class ProductCoverTestCase(unittest.TestCase):
    def setUp(self) -> None:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()

    def tearDown(self) -> None:
        self.db.close()
        engine.dispose()
        if TEST_DB.exists():
            TEST_DB.unlink()

    def test_accepts_static_image_data_url_and_legacy_emoji(self):
        self.assertEqual(
            normalize_product_cover("/products/notebook.svg"),
            "/products/notebook.svg",
        )
        self.assertEqual(
            normalize_product_cover("  /products/notebook.svg  "),
            "/products/notebook.svg",
        )
        self.assertEqual(normalize_product_cover(PIXEL), PIXEL)
        self.assertEqual(normalize_product_cover("🛍️"), "🛍️")

    def test_rejects_empty_and_invalid_cover(self):
        for value in ("", "   ", None):
            with self.assertRaises(BizError) as ctx:
                normalize_product_cover(value)
            self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)

        with self.assertRaises(BizError) as ctx:
            normalize_product_cover(
                "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=="
            )
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)

        with self.assertRaises(BizError) as ctx:
            normalize_product_cover("not-an-image-" + "x" * 40)
        self.assertEqual(ctx.exception.code, ErrCode.PARAM_ERROR)

    def test_migration_converts_legacy_emoji_covers(self):
        products = [
            Product(title="贴纸套装", cover="✨", points_price=100, stock=1),
            Product(title="咖啡兑换券", cover="☕", points_price=100, stock=1),
            Product(title="自定义商品", cover="🎁", points_price=100, stock=1),
            Product(
                title="已有图片",
                cover="/products/keyboard.svg",
                points_price=100,
                stock=1,
            ),
        ]
        self.db.add_all(products)
        self.db.commit()

        _migrate_product_covers()
        self.db.expire_all()
        covers = {
            product.title: product.cover
            for product in self.db.query(Product).all()
        }
        self.assertEqual(covers["贴纸套装"], "/products/sticker.svg")
        self.assertEqual(covers["咖啡兑换券"], "/products/coffee.svg")
        self.assertEqual(covers["自定义商品"], "/products/default.svg")
        self.assertEqual(covers["已有图片"], "/products/keyboard.svg")

if __name__ == "__main__":
    unittest.main(verbosity=2)
