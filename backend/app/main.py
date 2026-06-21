"""FastAPI 应用入口。"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.agent_scanner import router as agent_router
from app.api.config import router as config_router
from app.api.conversations import router as conversations_router
from app.api.health import router as health_router
from app.api.import_api import router as import_router
from app.api.memories import router as memories_router
from app.api.profile import router as profile_router
from app.api.sessions import router as sessions_router
from app.api.status import router as status_router
from app.api.workspaces import router as workspaces_router
from app.core.config import get_settings
from app.core.database import dispose_engine, init_db
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.mcp.server import router as mcp_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """应用生命周期管理。"""
    setup_logging()
    await init_db()  # 初始化数据库表
    yield
    await dispose_engine()


def create_app() -> FastAPI:
    """创建 FastAPI 应用实例。"""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        lifespan=lifespan,
    )

    # CORS 中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 全局异常处理
    register_exception_handlers(app)

    # 注册路由
    app.include_router(health_router)
    app.include_router(agent_router, prefix="/api")
    app.include_router(config_router, prefix="/api")
    app.include_router(conversations_router, prefix="/api")
    app.include_router(profile_router, prefix="/api")
    app.include_router(workspaces_router, prefix="/api")
    app.include_router(sessions_router, prefix="/api")
    app.include_router(memories_router, prefix="/api")
    app.include_router(status_router, prefix="/api")
    app.include_router(import_router, prefix="/api")
    app.include_router(mcp_router, prefix="/api")

    return app


app = create_app()
