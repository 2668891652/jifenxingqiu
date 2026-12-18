"""邀请好友：邀请码、邀请记录与奖励。"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db
from app.core.responses import ok
from app.models import User
from app.services.invites import get_invite_info

router = APIRouter(prefix="/invite", tags=["邀请"])


@router.get("/info", summary="我的邀请信息")
def info(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = get_invite_info(db, current_user)
    db.commit()
    return ok(data)
