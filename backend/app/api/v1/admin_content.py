"""管理员后台：计划、商品、公告、联系图片、邮箱与充值提示配置。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app.core.deps import get_admin_user, get_db
from app.core.errors import BizError, ErrCode
from app.core.responses import ok
from app.db.session import utcnow
from app.models import Announcement, Product, Task, User
from app.schemas import (
    AdminAnnouncementIn,
    AdminProductIn,
    AdminTaskIn,
    ContactSettingIn,
    EmailSettingIn,
    EmailTestIn,
    RechargePromptIn,
)
from app.services.email_codes import send_test_email
from app.services.email_settings import email_settings_dict, save_email_config
from app.services.pagination import paginate
from app.services.products import normalize_product_cover
from app.services.serializers import announcement_dict, product_dict, task_dict
from app.services.site_settings import (
    get_contact_image,
    get_recharge_prompt_setting,
    set_contact_image,
    set_recharge_prompt,
)

router = APIRouter(tags=["管理"])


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


def _apply_product(product: Product, body: AdminProductIn) -> None:
    product.title = body.title.strip()
    if not product.title:
        raise BizError(ErrCode.PARAM_ERROR, "商品标题不能为空")
    product.cover = normalize_product_cover(body.cover)
    product.points_price = body.points_price
    product.stock = body.stock
    product.status = body.status
    product.description = body.description.strip()


def _apply_announcement(item: Announcement, body: AdminAnnouncementIn) -> None:
    item.title = body.title.strip()
    item.content = body.content.strip()
    if not item.title:
        raise BizError(ErrCode.PARAM_ERROR, "公告标题不能为空")
    if not item.content:
        raise BizError(ErrCode.PARAM_ERROR, "公告内容不能为空")
    item.type = body.type
    item.is_top = body.is_top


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
