"""积分计划列表、详情与认购。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db
from app.core.errors import BizError, ErrCode
from app.core.responses import ok
from app.models import Order, Task, User
from app.schemas import SubscribeIn
from app.services.accounts import require_identity_verified
from app.services.orders import create_order
from app.services.pagination import paginate
from app.services.serializers import order_detail_dict, task_dict

router = APIRouter(prefix="/tasks", tags=["积分计划"])


@router.get("", summary="计划列表")
def list_tasks(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=50),
    tag: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Task).where(Task.status == 1)
    if tag and tag != "全部":
        stmt = stmt.where(Task.tag == tag)
    stmt = stmt.order_by(
        case((Task.plan_type == "trial", 0), else_=1),
        Task.id.desc(),
    )

    items, meta = paginate(db, stmt, page, size)
    return ok({"list": [task_dict(item) for item in items], **meta})


@router.get("/tags", summary="计划标签")
def list_tags(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tags = db.scalars(
        select(Task.tag).where(Task.status == 1).distinct().order_by(Task.tag)
    ).all()
    return ok(list(tags))


@router.get("/{task_id}", summary="计划详情")
def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)
    if task is None or task.status != 1:
        raise BizError(ErrCode.NOT_FOUND, "任务不存在或已下架")

    my_units = int(
        db.scalar(
            select(func.coalesce(func.sum(Order.units), 0)).where(
                Order.user_id == current_user.id, Order.task_id == task.id
            )
        )
        or 0
    )
    remaining = task.total_units - task.sold_units
    if current_user.is_admin:
        # 管理员不受份数限制，只需积分足够认购 1 份。
        can_subscribe = current_user.points >= task.unit_points
    else:
        can_subscribe = (
            remaining >= task.min_units
            and my_units + task.min_units <= task.per_user_limit
            and current_user.points >= task.unit_points * task.min_units
        )
    return ok(
        task_dict(task, my_units=my_units, can_subscribe=can_subscribe)
    )


@router.post("/{task_id}/subscribe", summary="认购计划")
def subscribe(
    task_id: int,
    body: SubscribeIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_identity_verified(current_user)
    task = db.scalar(select(Task).where(Task.id == task_id).with_for_update())
    if task is None:
        raise BizError(ErrCode.NOT_FOUND, "任务不存在")
    if task.status != 1:
        raise BizError(ErrCode.TASK_OFFLINE, "任务已下架")

    locked_user = db.scalar(
        select(User).where(User.id == current_user.id).with_for_update()
    )
    order = create_order(db, locked_user, task, body.units)
    db.commit()
    return ok(order_detail_dict(order))
