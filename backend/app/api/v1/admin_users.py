"""管理员后台：用户管理。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.deps import get_admin_user, get_db
from app.core.errors import BizError, ErrCode
from app.core.responses import ok
from app.core.user_ids import internal_user_id, public_uid
from app.models import InviteCode, User
from app.schemas import AdminPointsIn, AdminStatusIn, AdminUserLevelIn
from app.services.accounts import revoke_identity
from app.services.fragments import revoke_unverified_gift_orders
from app.services.invites import get_team_counts, get_team_members
from app.services.orders import stop_user_products
from app.services.pagination import paginate
from app.services.points import change_points
from app.services.serializers import admin_user_dict

router = APIRouter(tags=["管理"])


@router.get("/users", summary="用户列表")
def list_users(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    keyword: str | None = Query(default=None),
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    stmt = select(User)
    if keyword and keyword.strip():
        raw = keyword.strip()
        like = f"%{raw}%"
        conditions = [User.email.like(like), User.nickname.like(like)]
        uid_internal = internal_user_id(raw)
        if uid_internal is not None:
            conditions.append(User.id == uid_internal)
        stmt = stmt.where(or_(*conditions))
    stmt = stmt.order_by(User.id.desc())
    items, meta = paginate(db, stmt, page, size)
    user_ids = [item.id for item in items]
    counts = get_team_counts(db, user_ids)
    invite_rows = (
        db.execute(
            select(InviteCode.user_id, InviteCode.code, InviteCode.invited_by).where(
                InviteCode.user_id.in_(user_ids)
            )
        ).all()
        if user_ids
        else []
    )
    invite_map = {row[0]: (row[1], row[2]) for row in invite_rows}
    inviter_ids = {row[2] for row in invite_rows if row[2] is not None}
    inviters = (
        {
            user.id: user
            for user in db.scalars(select(User).where(User.id.in_(inviter_ids))).all()
        }
        if inviter_ids
        else {}
    )
    users = []
    for item in items:
        data = admin_user_dict(item)
        data.update(counts.get(item.id, {"direct_count": 0, "team_count": 0}))
        invite_code, inviter_id = invite_map.get(item.id, (None, None))
        inviter = inviters.get(inviter_id) if inviter_id is not None else None
        data["invite_code"] = invite_code
        data["inviter"] = (
            {
                "id": inviter.id,
                "uid": public_uid(inviter.id),
                "nickname": inviter.nickname,
                "email": inviter.email,
            }
            if inviter is not None
            else None
        )
        users.append(data)
    return ok({"list": users, **meta})


@router.put("/users/{user_id}/status", summary="启用/禁用用户")
def update_user_status(
    user_id: int,
    body: AdminStatusIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise BizError(ErrCode.NOT_FOUND, "用户不存在")
    if user.is_admin and body.status == 0:
        raise BizError(ErrCode.PARAM_ERROR, "不能禁用管理员账号")
    user.status = body.status
    db.flush()
    stopped_orders = []
    if body.status == 0:
        stopped_orders = stop_user_products(db, user)
    db.commit()
    db.refresh(user)
    data = admin_user_dict(user)
    data["stopped_orders"] = len(stopped_orders)
    return ok(data)


@router.put("/users/{user_id}/level", summary="设置用户等级")
def update_user_level(
    user_id: int,
    body: AdminUserLevelIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise BizError(ErrCode.NOT_FOUND, "用户不存在")
    user.level = body.level
    db.commit()
    db.refresh(user)
    return ok(admin_user_dict(user))


@router.post("/users/{user_id}/identity/revoke", summary="撤销用户实名认证")
def revoke_user_identity(
    user_id: int,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise BizError(ErrCode.NOT_FOUND, "用户不存在")
    revoke_identity(user)
    db.flush()
    revoked_gift_orders = revoke_unverified_gift_orders(db, recipient_id=user.id)
    db.commit()
    db.refresh(user)
    data = admin_user_dict(user)
    data["revoked_gift_orders"] = len(revoked_gift_orders)
    return ok(data)


@router.get("/users/{user_id}/team", summary="查看用户的团队成员")
def admin_user_team(
    user_id: int,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if user is None:
        raise BizError(ErrCode.NOT_FOUND, "用户不存在")
    members = get_team_members(
        db, user, masked=False, include_account=True
    )
    direct_count = sum(1 for member in members if member["team_level"] == 1)
    return ok(
        {
            "user": admin_user_dict(user),
            "direct_count": direct_count,
            "team_count": len(members),
            "members": members,
        }
    )


@router.post("/users/{user_id}/points", summary="调整用户积分")
def adjust_user_points(
    user_id: int,
    body: AdminPointsIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    if body.amount == 0:
        raise BizError(ErrCode.PARAM_ERROR, "调整积分不能为 0")
    user = db.scalar(select(User).where(User.id == user_id).with_for_update())
    if user is None:
        raise BizError(ErrCode.NOT_FOUND, "用户不存在")
    remark = (body.remark or "").strip() or "管理员调整"
    change_points(
        db,
        user,
        body.amount,
        "admin_adjust",
        ref_type="admin",
        ref_id=admin.id,
        remark=remark,
    )
    db.commit()
    db.refresh(user)
    return ok(admin_user_dict(user))
