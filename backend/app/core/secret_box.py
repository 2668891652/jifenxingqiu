"""轻量加密，用于把 Gmail 应用专用密码加密后存库。

仅使用标准库，适合本地教学演示；生产环境请使用 KMS 或专用密钥管理服务。
"""

import base64
import hashlib
import hmac
import os

from app.core.config import settings

_PREFIX = "enc1:"


def _keystream(nonce: bytes, length: int) -> bytes:
    key = settings.secret_key.encode("utf-8")
    output = bytearray()
    counter = 0
    while len(output) < length:
        block = hmac.new(
            key, nonce + counter.to_bytes(4, "big"), hashlib.sha256
        ).digest()
        output.extend(block)
        counter += 1
    return bytes(output[:length])


def _xor(data: bytes, nonce: bytes) -> bytes:
    stream = _keystream(nonce, len(data))
    return bytes(a ^ b for a, b in zip(data, stream))


def encrypt_secret(value: str | None) -> str:
    text = (value or "").strip()
    if not text:
        return ""
    raw = text.encode("utf-8")
    nonce = os.urandom(16)
    token = base64.urlsafe_b64encode(nonce + _xor(raw, nonce)).decode("ascii")
    return _PREFIX + token


def decrypt_secret(token: str | None) -> str:
    text = (token or "").strip()
    if not text:
        return ""
    if not text.startswith(_PREFIX):
        return text
    try:
        payload = base64.urlsafe_b64decode(text[len(_PREFIX):].encode("ascii"))
    except Exception:  # noqa: BLE001 - 解密失败时按未配置处理
        return ""
    if len(payload) < 16:
        return ""
    nonce, cipher = payload[:16], payload[16:]
    try:
        return _xor(cipher, nonce).decode("utf-8")
    except UnicodeDecodeError:
        return ""
