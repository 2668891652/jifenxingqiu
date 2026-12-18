"""把 ORM 对象转成前端好用的 dict。"""

from decimal import Decimal

from app.core.user_ids import public_uid
from app.models import (
    Address,
    Announcement,
    ExchangeOrder,
    Order,
    OrderReward,
    Product,
    Task,
    User,
    WalletRequest,
    WalletTransaction,
)
from app.services.orders import daily_reward_per_unit


def _dt(value):
    return value.isoformat() if value is not None else None


def _money(value) -> float:
    return round(float(value or 0), 2)


def user_dict(user: User) -> dict:
    return {
        "id": user.id,
        "uid": public_uid(user.id),
        "email": user.email,
        "nickname": user.nickname,
        "avatar": user.avatar or None,
        "has_pay_password": bool(user.pay_password_hash),
        "identity_verified": bool(user.identity_verified),
        "identity_name": user.identity_name or None,
        "identity_number_masked": user.identity_number_masked or None,
        "identity_verified_at": _dt(user.identity_verified_at),
        "level": user.level,
        "points": _money(user.points),
        "fragments": int(user.fragments or 0),
        "total_reward": _money(user.total_reward),
        "is_admin": user.is_admin,
    }


def admin_user_dict(user: User) -> dict:
    data = user_dict(user)
    data["status"] = user.status
    data["created_at"] = _dt(user.created_at)
    return data


def task_dict(task: Task, *, my_units: int | None = None, can_subscribe=None) -> dict:
    remaining = max(task.total_units - task.sold_units, 0)
    progress = (task.sold_units / task.total_units) if task.total_units else 0.0
    data = {
        "id": task.id,
        "title": task.title,
        "subtitle": task.subtitle,
        "cover": task.cover,
        "tag": task.tag,
        "plan_type": task.plan_type or "standard",
        "fragment_reward": int(task.fragment_reward or 0),
        "cycle_days": task.cycle_days,
        "unit_points": task.unit_points,
        "total_rate": float(task.total_rate),
        "daily_reward_per_unit": _money(daily_reward_per_unit(task)),
        "total_units": task.total_units,
        "sold_units": task.sold_units,
        "remaining_units": remaining,
        "min_units": task.min_units,
        "per_user_limit": task.per_user_limit,
        "progress": round(progress, 8),
        "status": task.status,
        "description": task.description,
    }
    if my_units is not None:
        data["my_units"] = my_units
        data["can_subscribe"] = bool(can_subscribe)
        data["sold_out"] = remaining <= 0
    return data


def order_dict(order: Order) -> dict:
    received = sum(
        reward.amount
        for reward in order.rewards
        if reward.kind == "daily" and reward.status == "credited"
    )
    pending_due = [
        reward.due_at
        for reward in order.rewards
        if reward.kind == "daily" and reward.status == "pending"
    ]
    return {
        "id": order.id,
        "order_no": order.order_no,
        "task_id": order.task_id,
        "task_title": order.task.title if order.task else "",
        "units": order.units,
        "amount": order.amount,
        "fragments_gained": int(order.fragments_gained or 0),
        "payment_mode": order.payment_mode or "points",
        "fragments_cost": int(order.fragments_cost or 0),
        "expected_reward": _money(order.expected_reward),
        "received_reward": _money(received),
        "status": order.status,
        "start_at": _dt(order.start_at),
        "end_at": _dt(order.end_at),
        "next_reward_at": _dt(min(pending_due)) if pending_due else None,
        "created_at": _dt(order.created_at),
    }


def reward_dict(reward: OrderReward) -> dict:
    return {
        "id": reward.id,
        "kind": reward.kind,
        "seq": reward.seq,
        "amount": _money(reward.amount),
        "status": reward.status,
        "due_at": _dt(reward.due_at),
        "credited_at": _dt(reward.credited_at),
    }


def order_detail_dict(order: Order) -> dict:
    data = order_dict(order)
    data["rewards"] = [reward_dict(reward) for reward in order.rewards]
    return data


def transaction_dict(tx: WalletTransaction) -> dict:
    return {
        "id": tx.id,
        "kind": tx.kind,
        "amount": _money(tx.amount),
        "balance_after": _money(tx.balance_after),
        "remark": tx.remark,
        "created_at": _dt(tx.created_at),
    }


def product_dict(product: Product) -> dict:
    return {
        "id": product.id,
        "title": product.title,
        "cover": product.cover,
        "points_price": product.points_price,
        "stock": product.stock,
        "exchanged": product.exchanged,
        "status": product.status,
        "description": product.description,
    }


def exchange_order_dict(order: ExchangeOrder) -> dict:
    return {
        "id": order.id,
        "order_no": order.order_no,
        "product_id": order.product_id,
        "product_title": order.product.title if order.product else "",
        "product_cover": order.product.cover if order.product else "",
        "qty": order.qty,
        "points_cost": order.points_cost,
        "status": order.status,
        "created_at": _dt(order.created_at),
    }


def address_dict(address: Address) -> dict:
    return {
        "id": address.id,
        "name": address.name,
        "phone": address.phone,
        "region": address.region,
        "detail": address.detail,
        "is_default": address.is_default,
        "created_at": _dt(address.created_at),
        "updated_at": _dt(address.updated_at),
    }


def announcement_dict(item: Announcement, *, with_content: bool = False) -> dict:
    data = {
        "id": item.id,
        "title": item.title,
        "type": item.type,
        "is_top": item.is_top,
        "published_at": _dt(item.published_at),
    }
    if with_content:
        data["content"] = item.content
    return data


def wallet_request_dict(
    request: WalletRequest,
    *,
    user: User | None = None,
    reviewer: User | None = None,
) -> dict:
    data = {
        "id": request.id,
        "kind": request.kind,
        "amount": _money(request.amount),
        "status": request.status,
        "proof_image": request.proof_image or None,
        "remark": request.remark or None,
        "reject_reason": request.reject_reason or None,
        "created_at": _dt(request.created_at),
        "reviewed_at": _dt(request.reviewed_at),
    }
    if user is not None:
        data["user"] = {
            "id": user.id,
            "uid": public_uid(user.id),
            "email": user.email,
            "nickname": user.nickname,
            "avatar": user.avatar or None,
            "points": _money(user.points),
            "status": user.status,
        }
    if reviewer is not None:
        data["reviewer"] = {
            "id": reviewer.id,
            "uid": public_uid(reviewer.id),
            "nickname": reviewer.nickname,
        }
    else:
        data["reviewer"] = None
    return data
