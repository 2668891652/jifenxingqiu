"""公告与首页公开内容。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_db
from app.core.errors import BizError, ErrCode
from app.core.responses import ok
from app.models import Announcement, Product, Task, User, WalletTransaction
from app.services.pagination import paginate
from app.services.serializers import announcement_dict
from app.services.site_settings import get_contact_image

router = APIRouter(prefix="/content", tags=["内容"])


@router.get("/home", summary="首页数据")
def home(db: Session = Depends(get_db)):
    notices = db.scalars(
        select(Announcement)
        .order_by(Announcement.is_top.desc(), Announcement.published_at.desc())
        .limit(3)
    ).all()
    total_users = int(db.scalar(select(func.count()).select_from(User)) or 0)
    total_tasks = int(
        db.scalar(select(func.count()).select_from(Task).where(Task.status == 1)) or 0
    )
    total_products = int(
        db.scalar(
            select(func.count()).select_from(Product).where(Product.status == 1)
        )
        or 0
    )
    points_issued = int(
        db.scalar(
            select(func.coalesce(func.sum(WalletTransaction.amount), 0)).where(
                WalletTransaction.amount > 0
            )
        )
        or 0
    )
    return ok(
        {
            "notices": [announcement_dict(item) for item in notices],
            "stats": {
                "total_users": total_users,
                "total_tasks": total_tasks,
                "total_products": total_products,
                "points_issued": points_issued,
            },
        }
    )


@router.get("/contact", summary="联系我们图片")
def contact(db: Session = Depends(get_db)):
    return ok(get_contact_image(db))


@router.get("/announcements", summary="公告列表")
def list_announcements(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    stmt = select(Announcement).order_by(
        Announcement.is_top.desc(),
        Announcement.published_at.desc(),
        Announcement.id.desc(),
    )
    items, meta = paginate(db, stmt, page, size)
    return ok({"list": [announcement_dict(item) for item in items], **meta})


@router.get("/announcements/popup", summary="进入应用时弹窗展示的公告")
def popup_announcements(
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    items = db.scalars(
        select(Announcement)
        .order_by(
            Announcement.is_top.desc(),
            Announcement.published_at.desc(),
            Announcement.id.desc(),
        )
        .limit(limit)
    ).all()
    return ok({"list": [announcement_dict(item, with_content=True) for item in items]})


@router.get("/announcements/{announcement_id}", summary="公告详情")
def get_announcement(announcement_id: int, db: Session = Depends(get_db)):
    item = db.get(Announcement, announcement_id)
    if item is None:
        raise BizError(ErrCode.NOT_FOUND, "公告不存在")
    return ok(announcement_dict(item, with_content=True))
