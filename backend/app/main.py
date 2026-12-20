"""FastAPI 入口。

启动（在 backend 目录）：
    python -m uvicorn app.main:app --reload --port 8000
文档：http://127.0.0.1:8000/docs
"""

import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.errors import BizError
from app.core.responses import envelope, ok
from app.db.session import init_db
from app.services.auto_settle import auto_settle_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    auto_task = None
    if settings.auto_settle_interval_seconds > 0:
        auto_task = asyncio.create_task(
            auto_settle_loop(settings.auto_settle_interval_seconds)
        )
    try:
        yield
    finally:
        if auto_task is not None:
            auto_task.cancel()
            with suppress(asyncio.CancelledError):
                await auto_task


app = FastAPI(
    title=settings.app_name,
    description="积分星球后端 API。",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(BizError)
async def handle_biz_error(_: Request, exc: BizError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.http_status,
        content=envelope(exc.code, exc.message),
    )


@app.exception_handler(RequestValidationError)
async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(part) for part in first.get("loc", [])[1:]) or "参数"
    return JSONResponse(
        status_code=422,
        content=envelope(422, f"{field}: {first.get('msg', '参数校验失败')}"),
    )


@app.exception_handler(StarletteHTTPException)
async def handle_http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=envelope(exc.status_code, str(exc.detail)),
    )


@app.exception_handler(Exception)
async def handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content=envelope(500, f"服务器内部错误：{exc}"),
    )


@app.get("/api/health", tags=["系统"], summary="健康检查")
def health() -> dict:
    return ok({"status": "UP"})


app.include_router(api_router, prefix=settings.api_prefix)
