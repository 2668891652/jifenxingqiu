"""展示用用户 ID。

- 管理员（内部 ID 1）固定为 100001
- 其他用户从 [184990, 999999] 中随机分配 6 位用户ID
- 使用稳定的可逆置换，同一个内部 ID 永远对应同一个用户ID，且不暴露注册顺序；
  不需要新增数据库字段
"""

import hashlib
import hmac

ADMIN_USER_ID = 1
ADMIN_UID = 100001
FIRST_USER_ID = 2
USER_UID_START = 184990
USER_UID_END = 999999

_DOMAIN_SIZE = USER_UID_END - USER_UID_START + 1
_BLOCK_BITS = 20
_HALF_BITS = 10
_HALF_MASK = (1 << _HALF_BITS) - 1
_ROUNDS = 6
_UID_KEY = b"points-platform-uid-v1"


def _round_value(right: int, round_no: int) -> int:
    digest = hmac.new(
        _UID_KEY,
        f"{round_no}:{right}".encode("ascii"),
        hashlib.sha256,
    ).digest()
    return int.from_bytes(digest[:2], "big") & _HALF_MASK


def _encrypt_block(value: int) -> int:
    left = (value >> _HALF_BITS) & _HALF_MASK
    right = value & _HALF_MASK
    for round_no in range(_ROUNDS):
        left, right = right, left ^ _round_value(right, round_no)
    return ((left << _HALF_BITS) | right) & ((1 << _BLOCK_BITS) - 1)


def _decrypt_block(value: int) -> int:
    left = (value >> _HALF_BITS) & _HALF_MASK
    right = value & _HALF_MASK
    for round_no in reversed(range(_ROUNDS)):
        left, right = right ^ _round_value(left, round_no), left
    return ((left << _HALF_BITS) | right) & ((1 << _BLOCK_BITS) - 1)


def public_uid(user_id: int) -> str:
    uid = int(user_id)
    if uid <= ADMIN_USER_ID:
        return str(ADMIN_UID)
    index = uid - FIRST_USER_ID
    if index >= _DOMAIN_SIZE:
        raise ValueError("用户数量超过可分配的用户ID范围")
    value = index
    while True:
        mapped = _encrypt_block(value)
        if mapped < _DOMAIN_SIZE:
            return str(USER_UID_START + mapped)
        value = mapped


def internal_user_id(uid_value: object) -> int | None:
    text = str(uid_value).strip()
    if not text.isdigit():
        return None
    value = int(text)
    if value == ADMIN_UID:
        return ADMIN_USER_ID
    if value < USER_UID_START or value > USER_UID_END:
        return None
    mapped = value - USER_UID_START
    while True:
        original = _decrypt_block(mapped)
        if original < _DOMAIN_SIZE:
            return FIRST_USER_ID + original
        mapped = original
