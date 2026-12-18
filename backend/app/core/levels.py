"""用户等级定义（仅用于身份展示，不附加权限或收益）。"""

USER_LEVELS: dict[str, str] = {
    "normal": "普通用户",
    "trial": "体验用户",
    "vip": "VIP用户",
    "svip": "SVIP用户",
}

USER_LEVEL_CODES = tuple(USER_LEVELS)
DEFAULT_USER_LEVEL = "normal"
