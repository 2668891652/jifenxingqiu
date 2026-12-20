"""停止所有已禁用用户运行中的计划（取消未到期收益，不退回赠送碎片）。

用法：
    python scripts/stop_disabled_products.py          # 只预览，不修改数据库
    python scripts/stop_disabled_products.py --apply  # 真正执行

可重复执行；已经停止的订单不会再次处理。
"""

import sys
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

import argparse
import json

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import Order, User
from app.services.orders import stop_user_products

def preview(db) -> dict:
    users = db.scalars(
        select(User).where(User.status == 0).order_by(User.id)
    ).all()
    orders = []
    for user in users:
        running = db.scalars(
            select(Order)
            .where(Order.user_id == user.id, Order.status == "running")
            .order_by(Order.id)
        ).all()
        for order in running:
            orders.append(
                {
                    "order_id": order.id,
                    "order_no": order.order_no,
                    "user_id": user.id,
                    "email": user.email,
                    "payment_mode": order.payment_mode or "points",
                    "fragments_cost": int(order.fragments_cost or 0),
                    "units": int(order.units or 0),
                    "pending_rewards": sum(
                        1 for r in order.rewards if r.status == "pending"
                    ),
                    "credited_rewards": sum(
                        1 for r in order.rewards if r.status == "credited"
                    ),
                }
            )
    return {
        "apply": False,
        "disabled_users": len(users),
        "running_orders": len(orders),
        "orders": orders,
    }

def apply(db) -> dict:
    users = db.scalars(
        select(User).where(User.status == 0).order_by(User.id)
    ).all()
    results = []
    stopped_count = 0
    for user in users:
        stopped = stop_user_products(db, user)
        if not stopped:
            continue
        stopped_count += len(stopped)
        results.append(
            {
                "user_id": user.id,
                "email": user.email,
                "orders": stopped,
            }
        )
    db.commit()
    return {
        "apply": True,
        "disabled_users": len(users),
        "stopped_orders": stopped_count,
        "users": results,
    }

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apply",
        action="store_true",
        help="真正停止计划；不加时只预览",
    )
    args = parser.parse_args()
    db = SessionLocal()
    try:
        if args.apply:
            result = apply(db)
        else:
            result = preview(db)
            db.rollback()
        print(json.dumps(result, ensure_ascii=False, indent=2))
    finally:
        db.close()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
