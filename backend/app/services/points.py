"""积分账本：所有积分增减的唯一入口。"""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import BizError, ErrCode
from app.core.points_math import round_points
from app.db.session import utcnow
from app.models import User, WalletTransaction


def change_points(
    db: Session,
    user: User,
    amount: int | Decimal,
    kind: str,
    *,
    ref_type: str | None = None,
    ref_id: int | None = None,
    remark: str | None = None,
) -> WalletTransaction | None:
    """修改余额并写流水（同一事务）。余额不足时抛业务异常。

    kind 约定：
      register_gift / task_spend / task_reward / principal_back（历史）/
      mall_spend / admin_adjust /
      recharge / withdraw / transfer_out / transfer_in
    """
    amount = round_points(amount)
    if amount == 0:
        return None
    new_balance = round_points(round_points(user.points or 0) + amount)
    if new_balance < 0:
        raise BizError(ErrCode.POINTS_INSUFFICIENT, "积分余额不足")

    user.points = new_balance
    if kind == "task_reward":
        user.total_reward = round_points(
            round_points(user.total_reward or 0) + amount
        )

    tx = WalletTransaction(
        user_id=user.id,
        kind=kind,
        amount=amount,
        balance_after=new_balance,
        ref_type=ref_type,
        ref_id=ref_id,
        remark=remark,
        created_at=utcnow(),
    )
    db.add(tx)
    db.flush()
    return tx
