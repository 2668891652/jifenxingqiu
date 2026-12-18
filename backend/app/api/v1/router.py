"""汇总 v1 路由。"""

from fastapi import APIRouter

from app.api.v1 import (
    addresses,
    admin,
    auth,
    content,
    fragments,
    invite,
    mall,
    orders,
    tasks,
    wallet,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(addresses.router)
api_router.include_router(invite.router)
api_router.include_router(wallet.router)
api_router.include_router(fragments.router)
api_router.include_router(tasks.router)
api_router.include_router(orders.router)
api_router.include_router(mall.router)
api_router.include_router(content.router)
api_router.include_router(admin.router)
