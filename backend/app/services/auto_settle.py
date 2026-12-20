"""后台自动结算到期收益。

应用启动后由 lifespan 拉起一个异步循环，定期把所有已到期的计划收益入账，
并同步发放团队奖励/SVIP 奖励；不再依赖用户打开页面或管理员手动点结算。
"""

import asyncio
import logging

from app.db.session import SessionLocal
from app.services.settle import settle_due_rewards

logger = logging.getLogger("app.auto_settle")


def settle_due_once() -> int:
    """结算一次所有到期收益，返回本次入账的期数。"""
    db = SessionLocal()
    try:
        credited = settle_due_rewards(db, None)
        db.commit()
        return credited
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


async def auto_settle_loop(interval_seconds: float) -> None:
    """每隔 interval_seconds 自动结算一次到期收益。"""
    while True:
        try:
            credited = await asyncio.to_thread(settle_due_once)
            if credited:
                logger.info("自动结算到期收益 %s 期", credited)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("自动结算到期收益失败")
        await asyncio.sleep(interval_seconds)
