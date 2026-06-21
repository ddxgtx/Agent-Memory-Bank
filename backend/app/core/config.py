"""应用配置模块。

使用 Pydantic Settings 从环境变量和 .env 文件加载配置。
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置。

    所有配置项以 AMB_ 为前缀从环境变量读取。
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="AMB_",
        case_sensitive=False,
    )

    # 应用配置
    app_name: str = "Agent-Memory-Bank"
    debug: bool = False
    log_level: str = "INFO"

    # 数据库配置
    database_url: str = "sqlite+aiosqlite:///./agent_memory_bank.db"

    # CORS 配置
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """获取应用配置单例。"""
    return Settings()
