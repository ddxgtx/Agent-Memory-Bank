"""统一异常处理模块。

自定义应用异常和全局异常处理器。
"""

from dataclasses import dataclass

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = structlog.stdlib.get_logger()


@dataclass(frozen=True, slots=True)
class AppError(Exception):
    """应用业务异常。

    Attributes:
        status_code: HTTP 状态码
        message: 用户可见的错误消息
        code: 业务错误代码
    """

    status_code: int
    message: str
    code: str = "APP_ERROR"


def register_exception_handlers(app: FastAPI) -> None:
    """注册全局异常处理器。"""

    @app.exception_handler(AppError)
    async def app_exception_handler(
        request: Request,
        exc: AppError,
    ) -> JSONResponse:
        """处理应用业务异常。"""
        logger.warning(
            "业务异常",
            status_code=exc.status_code,
            message=exc.message,
            code=exc.code,
            path=str(request.url),
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                },
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        """处理未捕获异常。

        不向用户暴露内部错误细节。
        """
        logger.error(
            "未处理异常",
            exc_type=type(exc).__name__,
            exc_msg=str(exc),
            path=str(request.url),
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": f"服务器内部错误: {type(exc).__name__}: {exc!s}",
                },
            },
        )
