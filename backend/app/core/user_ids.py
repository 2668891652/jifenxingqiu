"""展示用用户 ID：100000 + 内部自增 ID（例如内部 ID 2 → 用户ID 100002）。"""

UID_BASE = 100000


def public_uid(user_id: int) -> str:
    return str(UID_BASE + user_id)


def internal_user_id(uid_value: object) -> int | None:
    text = str(uid_value).strip()
    if not text.isdigit():
        return None
    value = int(text)
    if value <= UID_BASE:
        return None
    return value - UID_BASE
