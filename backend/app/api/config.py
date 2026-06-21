"""配置管理 API。"""

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings

router = APIRouter(prefix="/config", tags=["配置管理"])


class ConfigResponse(BaseModel):
    """配置响应。"""
    app_name: str
    version: str
    debug: bool
    log_level: str
    database_url: str
    cors_origins: list[str]


class ConfigUpdate(BaseModel):
    """配置更新请求。"""
    debug: bool | None = None
    log_level: str | None = None
    cors_origins: list[str] | None = None


@router.get("")
async def get_config() -> ConfigResponse:
    """获取当前配置。"""
    settings = get_settings()
    return ConfigResponse(
        app_name=settings.app_name,
        version="0.1.0",
        debug=settings.debug,
        log_level=settings.log_level,
        database_url=settings.database_url,
        cors_origins=settings.cors_origins,
    )


@router.patch("")
async def update_config(update: ConfigUpdate) -> ConfigResponse:
    """更新配置（运行时）。"""
    # 注意：运行时配置更新需要重启服务才能完全生效
    # 这里主要用于演示前端控制能力
    settings = get_settings()

    if update.debug is not None:
        settings.debug = update.debug
    if update.log_level is not None:
        settings.log_level = update.log_level
    if update.cors_origins is not None:
        settings.cors_origins = update.cors_origins

    return ConfigResponse(
        app_name=settings.app_name,
        version="0.1.0",
        debug=settings.debug,
        log_level=settings.log_level,
        database_url=settings.database_url,
        cors_origins=settings.cors_origins,
    )
