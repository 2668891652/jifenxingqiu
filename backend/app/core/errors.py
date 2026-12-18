"""业务错误码与业务异常。"""

from enum import IntEnum


class ErrCode(IntEnum):
    PARAM_ERROR = 4000
    POINTS_INSUFFICIENT = 4001
    STOCK_INSUFFICIENT = 4002
    LIMIT_EXCEEDED = 4003
    TASK_SOLD_OUT = 4004
    NOT_FOUND = 4005
    TASK_OFFLINE = 4007
    INVALID_UNITS = 4008
    PRODUCT_OFFLINE = 4009
    EMAIL_REGISTERED = 4010
    BAD_CREDENTIALS = 4011
    ACCOUNT_DISABLED = 4012
    INVITE_CODE_INVALID = 4013
    FRAGMENT_INSUFFICIENT = 4014
    EMAIL_CODE_INVALID = 4015
    EMAIL_CODE_RATE_LIMITED = 4016
    EMAIL_NOT_REGISTERED = 4017
    EMAIL_SEND_FAILED = 4018
    ADMIN_ONLY = 4030


class BizError(Exception):
    """业务错误：默认 HTTP 200，由响应信封里的 code 表达失败原因。"""

    def __init__(self, code: int, message: str, http_status: int = 200) -> None:
        super().__init__(message)
        self.code = int(code)
        self.message = message
        self.http_status = http_status
