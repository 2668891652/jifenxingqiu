"""展示用用户 ID。

- 管理员（内部 ID 1）固定为 100001
- 其他用户从 184990 开始顺序分配：内部 ID 2 → 184990，内部 ID 3 → 184991
"""

ADMIN_USER_ID = 1
ADMIN_UID = 100001
FIRST_USER_ID = 2
USER_UID_START = 184990


def public_uid(user_id: int) -> str:
    uid = int(user_id)
    if uid <= ADMIN_USER_ID:
        return str(ADMIN_UID)
    return str(USER_UID_START + (uid - FIRST_USER_ID))


def internal_user_id(uid_value: object) -> int | None:
    text = str(uid_value).strip()
    if not text.isdigit():
        return None
    value = int(text)
    if value == ADMIN_UID:
        return ADMIN_USER_ID
    if value < USER_UID_START:
        return None
    return FIRST_USER_ID + (value - USER_UID_START)
