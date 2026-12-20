"""管理员后台：全局统计与手动结算。"""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_admin_user, get_db
from app.core.responses import ok
from app.core.user_ids import public_uid
from app.models import (
    ExchangeOrder,
    InviteCode,
    Order,
    Product,
    Task,
    User,
    WalletRequest,
    WalletTransaction,
)
from app.services.invites import get_team_counts
from app.services.settle import settle_due_rewards_committed

router = APIRouter(tags=["管理"])


@router.get("/stats", summary="全局统计")
def stats(
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    def count(model, *where):
        stmt = select(func.count()).select_from(model)
        if where:
            stmt = stmt.where(*where)
        return int(db.scalar(stmt) or 0)

    points_issued = round(
        float(
            db.scalar(
                select(func.coalesce(func.sum(WalletTransaction.amount), 0)).where(
                    WalletTransaction.amount > 0
                )
            )
            or 0
        ),
        2,
    )
    total_points = round(
        float(db.scalar(select(func.coalesce(func.sum(User.points), 0))) or 0),
        2,
    )
    inviter_rows = db.execute(
        select(InviteCode.invited_by, func.count())
        .where(InviteCode.invited_by.is_not(None))
        .group_by(InviteCode.invited_by)
    ).all()
    inviter_ids = [row[0] for row in inviter_rows]
    inviter_users = (
        {
            user.id: user
            for user in db.scalars(select(User).where(User.id.in_(inviter_ids))).all()
        }
        if inviter_ids
        else {}
    )
    team_counts = get_team_counts(db, inviter_ids)
    top_inviters = []
    for inviter_id in inviter_ids:
        inviter = inviter_users.get(inviter_id)
        if inviter is None:
            continue
        stats_row = team_counts.get(
            inviter_id, {"direct_count": 0, "team_count": 0}
        )
        top_inviters.append(
            {
                "id": inviter.id,
                "uid": public_uid(inviter.id),
                "nickname": inviter.nickname,
                "level": inviter.level,
                "direct_count": stats_row["direct_count"],
                "team_count": stats_row["team_count"],
            }
        )
    top_inviters.sort(
        key=lambda item: (-item["team_count"], -item["direct_count"], item["id"])
    )
    return ok(
        {
            "user_count": count(User),
            "task_count": count(Task),
            "active_task_count": count(Task, Task.status == 1),
            "product_count": count(Product),
            "order_count": count(Order),
            "exchange_count": count(ExchangeOrder),
            "points_issued": points_issued,
            "total_points": total_points,
            "invite_count": sum(int(row[1]) for row in inviter_rows),
            "inviter_count": len(inviter_rows),
            "top_inviters": top_inviters[:6],
            "pending_recharge_count": count(
                WalletRequest,
                WalletRequest.kind == "recharge",
                WalletRequest.status == "pending",
            ),
            "pending_withdraw_count": count(
                WalletRequest,
                WalletRequest.kind == "withdraw",
                WalletRequest.status == "pending",
            ),
            "verified_user_count": count(
                User, User.identity_verified.is_(True)
            ),
        }
    )


@router.post("/settle", summary="手动结算所有到期收益")
def settle_all(
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    credited = settle_due_rewards_committed(db, None)
    return ok({"credited_rewards": credited})
