"""统一响应信封：{code, message, data}。"""

from typing import Any


def envelope(code: int = 0, message: str = "ok", data: Any = None) -> dict:
    return {"code": code, "message": message, "data": data}


def ok(data: Any = None, message: str = "ok") -> dict:
    return envelope(0, message, data)
