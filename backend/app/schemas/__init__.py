"""请求体校验（Pydantic v2）。"""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class RegisterIn(BaseModel):
    email: str = Field(min_length=3, max_length=254, description="邮箱")
    password: str = Field(min_length=6, max_length=64)
    nickname: str | None = Field(default=None, max_length=20)
    invite_code: str = Field(min_length=1, max_length=20, description="邀请码（必填）")
    email_code: str = Field(min_length=6, max_length=6, description="邮箱验证码")


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=64)


class EmailCodeIn(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    purpose: Literal["register"]


class UpdateMeIn(BaseModel):
    nickname: str | None = Field(default=None, max_length=20)
    avatar: str | None = Field(default=None, max_length=500_000)

    @model_validator(mode="after")
    def require_update(self):
        if self.nickname is None and self.avatar is None:
            raise ValueError("请提供要修改的内容")
        return self


class ChangePasswordIn(BaseModel):
    old_password: str = Field(min_length=1, max_length=64)
    new_password: str = Field(min_length=6, max_length=64)
    email_code: str = Field(min_length=6, max_length=6)


class PayPasswordIn(BaseModel):
    old_password: str | None = Field(default=None, pattern=r"^\d{6}$")
    new_password: str = Field(pattern=r"^\d{6}$")


class IdentityIn(BaseModel):
    real_name: str = Field(min_length=2, max_length=30, description="姓名")
    id_number: str = Field(
        pattern=r"^[1-9]\d{16}[\dXx]$",
        description="18 位身份证号（含出生日期和校验位）",
    )


class FragmentGiftIn(BaseModel):
    recipient_uid: str = Field(min_length=1, max_length=20)
    task_id: int = Field(ge=1)


class ContactSettingIn(BaseModel):
    image: str | None = Field(default=None, max_length=5_000_000)


class EmailSettingIn(BaseModel):
    smtp_host: str = Field(default="smtp.gmail.com", max_length=100)
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_user: str = Field(default="", max_length=254)
    smtp_password: str | None = Field(default=None, max_length=200)
    smtp_from: str = Field(default="", max_length=254)
    email_test_recipient: str = Field(default="", max_length=254)
    dev_mode: bool = True
    code_ttl_seconds: int = Field(default=600, ge=60, le=3600)
    code_resend_seconds: int = Field(default=60, ge=10, le=600)


class EmailTestIn(BaseModel):
    to_email: str | None = Field(default=None, max_length=254)


class RechargePromptIn(BaseModel):
    text: str | None = Field(default=None, max_length=1000)


class SubscribeIn(BaseModel):
    units: int = Field(ge=1)


class ExchangeIn(BaseModel):
    qty: int = Field(ge=1)


class WalletAmountIn(BaseModel):
    amount: Decimal = Field(gt=0, le=1_000_000, decimal_places=2)


class WithdrawIn(WalletAmountIn):
    pay_password: str | None = Field(default=None, pattern=r"^\d{6}$")
    remark: str | None = Field(default=None, max_length=200)


class RechargeIn(WalletAmountIn):
    proof_image: str | None = Field(default=None, max_length=3_000_000)


class TransferIn(WalletAmountIn):
    email: str | None = Field(default=None, min_length=3, max_length=254)
    uid: str | int | None = None
    remark: str | None = Field(default=None, max_length=100)
    pay_password: str | None = Field(default=None, pattern=r"^\d{6}$")

    @model_validator(mode="after")
    def require_target(self):
        has_email = bool((self.email or "").strip())
        has_uid = self.uid is not None and str(self.uid).strip() != ""
        if not has_email and not has_uid:
            raise ValueError("请填写对方用户ID或邮箱")
        return self


class WalletRejectIn(BaseModel):
    reason: str | None = Field(default=None, max_length=200)


class AddressIn(BaseModel):
    name: str = Field(min_length=1, max_length=20)
    phone: str = Field(pattern=r"^1\d{10}$")
    region: str = Field(min_length=1, max_length=50)
    detail: str = Field(min_length=1, max_length=200)
    is_default: bool = False


class AdminStatusIn(BaseModel):
    status: int = Field(ge=0, le=1)


class AdminUserLevelIn(BaseModel):
    level: Literal["normal", "trial", "vip", "svip"]


class AdminPointsIn(BaseModel):
    amount: Decimal = Field(decimal_places=2)
    remark: str | None = Field(default=None, max_length=200)


class AdminTaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    subtitle: str = Field(default="", max_length=200)
    cover: str = Field(default="✨", max_length=16)
    tag: str = Field(default="稳健", max_length=30)
    plan_type: Literal["trial", "standard"] = "standard"
    fragment_reward: int = Field(default=0, ge=0, le=1_000_000)
    cycle_days: int = Field(ge=1, le=365)
    unit_points: int = Field(ge=1)
    total_rate: Decimal = Field(ge=0, decimal_places=4)
    total_units: int = Field(ge=1)
    min_units: int = Field(ge=1)
    per_user_limit: int = Field(ge=1)
    status: int = Field(default=1, ge=0, le=1)
    description: str = Field(default="", max_length=2000)

    @model_validator(mode="after")
    def check_units(self):
        if self.min_units > self.total_units:
            raise ValueError("最少认购份数不能大于总份数")
        if self.min_units > self.per_user_limit:
            raise ValueError("每人限购不能小于最少认购份数")
        return self


class AdminProductIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    cover: str = Field(default="/products/default.svg", max_length=3_000_000)
    points_price: int = Field(ge=1)
    stock: int = Field(ge=0)
    status: int = Field(default=1, ge=0, le=1)
    description: str = Field(default="", max_length=2000)


class AdminAnnouncementIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=10000)
    type: str = Field(default="notice", pattern="^(notice|news)$")
    is_top: bool = False
