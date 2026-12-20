"""注册 / 登录 / 个人资料。"""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user, get_db
from app.core.email import normalize_email, require_mainstream_email
from app.core.errors import BizError, ErrCode
from app.core.responses import ok
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models import InviteCode, User
from app.schemas import (
    ChangePasswordIn,
    EmailCodeIn,
    IdentityIn,
    LoginIn,
    PayPasswordIn,
    RegisterIn,
    UpdateMeIn,
)
from app.services.accounts import normalize_avatar, verify_identity
from app.services.email_codes import (
    request_email_code,
    verify_email_code,
)
from app.services.points import change_points
from app.services.serializers import user_dict
from app.services.invites import create_invite_code

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register", summary="注册（邀请码必填，赠送积分）")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = require_mainstream_email(body.email)
    invite_code = body.invite_code.strip().upper()
    if not invite_code:
        raise BizError(ErrCode.PARAM_ERROR, "请输入邀请码")
    code_row = db.scalar(
        select(InviteCode).where(InviteCode.code == invite_code)
    )
    if code_row is None:
        raise BizError(ErrCode.INVITE_CODE_INVALID, "邀请码无效")
    inviter = db.scalar(
        select(User)
        .where(User.id == code_row.user_id)
        .with_for_update()
    )
    if inviter is None or inviter.status != 1:
        raise BizError(ErrCode.INVITE_CODE_INVALID, "邀请码无效")

    exists = db.scalar(select(User.id).where(User.email == email))
    if exists is not None:
        raise BizError(ErrCode.EMAIL_REGISTERED, "邮箱已注册")

    nickname = (body.nickname or "").strip() or f"用户{email.split('@')[0][-4:]}"
    verify_email_code(db, email, "register", body.email_code)
    user = User(
        email=email,
        password_hash=hash_password(body.password),
        nickname=nickname,
        level="normal",
        fragments=max(0, settings.register_gift_fragments),
        fragment_gift_granted=True,
    )
    db.add(user)
    db.flush()

    create_invite_code(db, user, invited_by=inviter.id)

    if settings.register_gift_points > 0:
        change_points(
            db,
            user,
            settings.register_gift_points,
            "register_gift",
            ref_type="register",
            remark="注册赠送积分",
        )

    db.commit()
    return ok({"token": create_access_token(user.id), "user": user_dict(user)})


@router.post("/email-code", summary="发送邮箱验证码（注册 / 登录）")
def send_email_code(body: EmailCodeIn, db: Session = Depends(get_db)):
    if body.purpose == "register":
        require_mainstream_email(body.email)
    result = request_email_code(db, body.email, body.purpose)
    db.commit()
    return ok(result)


@router.post("/change-password-code", summary="发送修改登录密码验证码")
def send_change_password_code(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = request_email_code(db, current_user.email, "change_password")
    db.commit()
    return ok(result)


@router.post("/login", summary="登录（邮箱 + 密码）")
def login(body: LoginIn, db: Session = Depends(get_db)):
    email = normalize_email(body.email)
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(body.password, user.password_hash):
        raise BizError(ErrCode.BAD_CREDENTIALS, "邮箱或密码错误")
    if user.status != 1:
        raise BizError(ErrCode.ACCOUNT_DISABLED, "账号已被禁用")
    return ok({"token": create_access_token(user.id), "user": user_dict(user)})


@router.get("/me", summary="当前用户")
def me(current_user: User = Depends(get_current_user)):
    return ok(user_dict(current_user))


@router.post("/identity", summary="提交身份认证")
def submit_identity(
    body: IdentityIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    verify_identity(current_user, body.real_name, body.id_number)
    db.commit()
    db.refresh(current_user)
    return ok(user_dict(current_user))


@router.put("/me", summary="修改昵称")
def update_me(
    body: UpdateMeIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    changed = False
    if body.nickname is not None:
        nickname = body.nickname.strip()
        if not nickname:
            raise BizError(ErrCode.PARAM_ERROR, "昵称不能为空")
        current_user.nickname = nickname
        changed = True
    if body.avatar is not None:
        current_user.avatar = normalize_avatar(body.avatar)
        changed = True
    if not changed:
        raise BizError(ErrCode.PARAM_ERROR, "请提供要修改的内容")
    db.commit()
    db.refresh(current_user)
    return ok(user_dict(current_user))


@router.put("/password", summary="修改登录密码")
def change_password(
    body: ChangePasswordIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(body.old_password, current_user.password_hash):
        raise BizError(ErrCode.PARAM_ERROR, "旧密码不正确")
    verify_email_code(
        db, current_user.email, "change_password", body.email_code
    )
    current_user.password_hash = hash_password(body.new_password)
    db.commit()
    return ok(None)


@router.put("/payment-password", summary="设置/修改支付密码")
def update_payment_password(
    body: PayPasswordIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.pay_password_hash:
        if not body.old_password:
            raise BizError(ErrCode.PARAM_ERROR, "请输入原支付密码")
        if not verify_password(body.old_password, current_user.pay_password_hash):
            raise BizError(ErrCode.PARAM_ERROR, "原支付密码不正确")
        if body.new_password == body.old_password:
            raise BizError(ErrCode.PARAM_ERROR, "新支付密码不能与原支付密码相同")
    current_user.pay_password_hash = hash_password(body.new_password)
    db.commit()
    db.refresh(current_user)
    return ok(user_dict(current_user))
