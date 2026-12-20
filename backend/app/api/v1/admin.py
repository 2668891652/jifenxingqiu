"""管理员后台接口入口：汇总各管理子路由。"""

from fastapi import APIRouter

from app.api.v1.admin_content import router as content_router
from app.api.v1.admin_overview import router as overview_router
from app.api.v1.admin_users import router as users_router
from app.api.v1.admin_wallet import router as wallet_router

router = APIRouter(prefix="/admin", tags=["管理"])

# 保持原有路径与顺序：统计/结算 → 用户 → 充值提现 → 内容/配置
router.include_router(overview_router)
router.include_router(users_router)
router.include_router(wallet_router)
router.include_router(content_router)
