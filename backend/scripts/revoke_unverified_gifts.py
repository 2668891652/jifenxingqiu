"""撤销未认证接收方的体验计划赠送订单，并把碎片退回上级。

用法：
    python scripts/revoke_unverified_gifts.py          # 只预览，不修改数据库
    python scripts/revoke_unverified_gifts.py --apply  # 真正执行

脚本可重复执行；已经撤销的订单不会再次处理。
"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import argparse
import json

from app.db.session import SessionLocal
from app.services.fragments import revoke_unverified_gift_orders

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apply",
        action="store_true",
        help="真正撤销订单并退回碎片；不加时只预览",
    )
    args = parser.parse_args()
    db = SessionLocal()
    try:
        result = revoke_unverified_gift_orders(db, dry_run=not args.apply)
        if args.apply:
            db.commit()
        else:
            db.rollback()
        print(
            json.dumps(
                {"apply": args.apply, "count": len(result), "orders": result},
                ensure_ascii=False,
                indent=2,
            )
        )
    finally:
        db.close()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
