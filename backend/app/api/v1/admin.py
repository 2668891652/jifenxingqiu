"""管理员后台接口：统计、结算、用户、积分计划、商品与公告管理。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.core.deps import get_admin_user, get_db
from app.core.errors import BizError, ErrCode
from app.core.responses import ok
from app.core.user_ids import internal_user_id, public_uid
from app.db.session import utcnow
from app.models import (
    Announcement,
    ExchangeOrder,
    InviteCode,
    Order,
    Product,
    Task,
    User,
    WalletRequest,
    WalletTransaction,
)
from app.schemas import (
    AdminAnnouncementIn,
    AdminPointsIn,
    AdminProductIn,
    AdminStatusIn,
    AdminTaskIn,
    AdminUserLevelIn,
    ContactSettingIn,
    EmailSettingIn,
    EmailTestIn,
    RechargePromptIn,
    WalletRejectIn,
)
from app.services.pagination import paginate
from app.services.points import change_points
from app.services.accounts import revoke_identity
from app.services.products import normalize_product_cover
from app.services.invites import get_team_counts, get_team_members
from app.services.serializers import (
    admin_user_dict,
    announcement_dict,
    product_dict,
    task_dict,
    wallet_request_dict,
)
from app.services.settle import settle_due_rewards_committed
from app.services.email_codes import send_test_email
from app.services.email_settings import email_settings_dict, save_email_config
from app.services.fragments import revoke_unverified_gift_orders
from app.services.orders import stop_user_products
from app.services.site_settings import get_contact_image, set_contact_image
from app.services.site_settings import (
    get_recharge_prompt_setting,
    set_recharge_prompt,
)
from app.services.wallet_reviews import (
    approve_request as approve_wallet_request,
    reject_request as reject_wallet_request,
)

router = APIRouter(prefix="/admin", tags=["管理"])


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
        {user.id: user for user in db.scalars(select(User).where(User.id.in_(inviter_ids))).all()}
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


# ------------------------------ 用户管理 ------------------------------ #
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


# ------------------------------ 充值提现审核 ------------------------------ #
@router.get("/wallet/requests", summary="充值提现申请列表")
def list_wallet_requests(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    status: str | None = Query(default=None),
    kind: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    stmt = select(WalletRequest)
    if status in ("pending", "approved", "rejected"):
        stmt = stmt.where(WalletRequest.status == status)
    if kind in ("recharge", "withdraw"):
        stmt = stmt.where(WalletRequest.kind == kind)
    if keyword and keyword.strip():
        raw = keyword.strip()
        like = f"%{raw}%"
        conditions = [User.email.like(like), User.nickname.like(like)]
        uid_internal = internal_user_id(raw)
        if uid_internal is not None:
            conditions.append(User.id == uid_internal)
        stmt = stmt.where(
            WalletRequest.user_id.in_(select(User.id).where(or_(*conditions)))
        )
    stmt = stmt.order_by(WalletRequest.id.desc())
    items, meta = paginate(db, stmt, page, size)
    user_ids = {item.user_id for item in items}
    reviewer_ids = {item.reviewed_by for item in items if item.reviewed_by}
    users = (
        {user.id: user for user in db.scalars(select(User).where(User.id.in_(user_ids))).all()}
        if user_ids
        else {}
    )
    reviewers = (
        {user.id: user for user in db.scalars(select(User).where(User.id.in_(reviewer_ids))).all()}
        if reviewer_ids
        else {}
    )
    data = [
        wallet_request_dict(
            item,
            user=users.get(item.user_id),
            reviewer=reviewers.get(item.reviewed_by) if item.reviewed_by else None,
        )
        for item in items
    ]
    return ok({"list": data, **meta})


@router.post("/wallet/requests/{request_id}/approve", summary="通过充值/提现申请")
def admin_approve_wallet_request(
    request_id: int,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    request = db.get(WalletRequest, request_id)
    if request is None:
        raise BizError(ErrCode.NOT_FOUND, "申请不存在")
    request, user = approve_wallet_request(db, request, admin)
    db.commit()
    db.refresh(request)
    return ok(wallet_request_dict(request, user=user, reviewer=admin))


@router.post("/wallet/requests/{request_id}/reject", summary="拒绝充值/提现申请")
def admin_reject_wallet_request(
    request_id: int,
    body: WalletRejectIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    request = db.get(WalletRequest, request_id)
    if request is None:
        raise BizError(ErrCode.NOT_FOUND, "申请不存在")
    request = reject_wallet_request(db, request, admin, body.reason)
    db.commit()
    db.refresh(request)
    return ok(
        wallet_request_dict(
            request,
            user=db.get(User, request.user_id),
            reviewer=admin,
        )
    )


# ------------------------------ 积分计划管理 ------------------------------ #
def _apply_task(task: Task, body: AdminTaskIn) -> None:
    task.title = body.title.strip()
    if not task.title:
        raise BizError(ErrCode.PARAM_ERROR, "计划标题不能为空")
    task.subtitle = body.subtitle.strip()
    task.cover = body.cover.strip() or "✨"
    task.tag = body.tag.strip() or "稳健"
    task.plan_type = body.plan_type
    task.fragment_reward = body.fragment_reward
    task.cycle_days = body.cycle_days
    task.unit_points = body.unit_points
    task.total_rate = body.total_rate
    task.total_units = body.total_units
    task.min_units = body.min_units
    task.per_user_limit = body.per_user_limit
    task.status = body.status
    task.description = body.description.strip()


@router.get("/tasks", summary="计划列表（含下架）")
def admin_list_tasks(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    stmt = select(Task).order_by(
        case((Task.plan_type == "trial", 0), else_=1),
        Task.id.desc(),
    )
    items, meta = paginate(db, stmt, page, size)
    return ok({"list": [task_dict(item) for item in items], **meta})


@router.post("/tasks", summary="新增积分计划")
def admin_create_task(
    body: AdminTaskIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    task = Task(sold_units=0, created_at=utcnow())
    _apply_task(task, body)
    db.add(task)
    db.commit()
    db.refresh(task)
    return ok(task_dict(task))


@router.put("/tasks/{task_id}", summary="修改积分计划")
def admin_update_task(
    task_id: int,
    body: AdminTaskIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if task is None:
        raise BizError(ErrCode.NOT_FOUND, "计划不存在")
    if body.total_units < task.sold_units:
        raise BizError(
            ErrCode.PARAM_ERROR,
            f"总份数不能小于已售份数（当前已售 {task.sold_units}）",
        )
    _apply_task(task, body)
    db.commit()
    db.refresh(task)
    return ok(task_dict(task))


# ------------------------------ 商品管理 ------------------------------ #
def _apply_product(product: Product, body: AdminProductIn) -> None:
    product.title = body.title.strip()
    if not product.title:
        raise BizError(ErrCode.PARAM_ERROR, "商品标题不能为空")
    product.cover = normalize_product_cover(body.cover)
    product.points_price = body.points_price
    product.stock = body.stock
    product.status = body.status
    product.description = body.description.strip()


@router.get("/products", summary="商品列表（含下架）")
def admin_list_products(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    stmt = select(Product).order_by(Product.id.desc())
    items, meta = paginate(db, stmt, page, size)
    return ok({"list": [product_dict(item) for item in items], **meta})


@router.post("/products", summary="新增商品")
def admin_create_product(
    body: AdminProductIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    product = Product(exchanged=0, created_at=utcnow())
    _apply_product(product, body)
    db.add(product)
    db.commit()
    db.refresh(product)
    return ok(product_dict(product))


@router.put("/products/{product_id}", summary="修改商品")
def admin_update_product(
    product_id: int,
    body: AdminProductIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)
    if product is None:
        raise BizError(ErrCode.NOT_FOUND, "商品不存在")
    _apply_product(product, body)
    db.commit()
    db.refresh(product)
    return ok(product_dict(product))


# ------------------------------ 公告管理 ------------------------------ #
def _apply_announcement(item: Announcement, body: AdminAnnouncementIn) -> None:
    item.title = body.title.strip()
    item.content = body.content.strip()
    if not item.title:
        raise BizError(ErrCode.PARAM_ERROR, "公告标题不能为空")
    if not item.content:
        raise BizError(ErrCode.PARAM_ERROR, "公告内容不能为空")
    item.type = body.type
    item.is_top = body.is_top


@router.get("/announcements", summary="公告列表（含正文）")
def admin_list_announcements(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    stmt = select(Announcement).order_by(
        Announcement.is_top.desc(),
        Announcement.published_at.desc(),
        Announcement.id.desc(),
    )
    items, meta = paginate(db, stmt, page, size)
    return ok(
        {
            "list": [
                announcement_dict(item, with_content=True) for item in items
            ],
            **meta,
        }
    )


@router.post("/announcements", summary="发布公告")
def admin_create_announcement(
    body: AdminAnnouncementIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    now = utcnow()
    item = Announcement(published_at=now, created_at=now)
    _apply_announcement(item, body)
    db.add(item)
    db.commit()
    db.refresh(item)
    return ok(announcement_dict(item, with_content=True))


@router.put("/announcements/{announcement_id}", summary="修改公告")
def admin_update_announcement(
    announcement_id: int,
    body: AdminAnnouncementIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    item = db.get(Announcement, announcement_id)
    if item is None:
        raise BizError(ErrCode.NOT_FOUND, "公告不存在")
    _apply_announcement(item, body)
    db.commit()
    db.refresh(item)
    return ok(announcement_dict(item, with_content=True))


@router.delete("/announcements/{announcement_id}", summary="删除公告")
def admin_delete_announcement(
    announcement_id: int,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    item = db.get(Announcement, announcement_id)
    if item is None:
        raise BizError(ErrCode.NOT_FOUND, "公告不存在")
    db.delete(item)
    db.commit()
    return ok(None)


# ------------------------------ 联系我们图片 ------------------------------ #
@router.get("/contact", summary="获取联系我们图片")
def admin_get_contact(
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    return ok(get_contact_image(db))


@router.put("/contact", summary="设置联系我们图片")
def admin_set_contact(
    body: ContactSettingIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    result = set_contact_image(db, body.image)
    db.commit()
    return ok(result)


# ------------------------------ 邮箱配置 ------------------------------ #
@router.get("/email-settings", summary="获取邮箱配置（不返回密码明文）")
def admin_get_email_settings(
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    return ok(email_settings_dict(db))


@router.put("/email-settings", summary="保存邮箱配置")
def admin_update_email_settings(
    body: EmailSettingIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    result = save_email_config(db, body)
    db.commit()
    return ok(result)


@router.post("/email-settings/test", summary="发送测试邮件")
def admin_test_email(
    body: EmailTestIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    result = send_test_email(db, body.to_email)
    return ok(result)


# ------------------------------ 充值提示 ------------------------------ #
@router.get("/recharge-prompt", summary="获取充值提示")
def admin_get_recharge_prompt(
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    return ok(get_recharge_prompt_setting(db))


@router.put("/recharge-prompt", summary="设置充值提示")
def admin_set_recharge_prompt(
    body: RechargePromptIn,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    result = set_recharge_prompt(db, body.text)
    db.commit()
    return ok(result)
