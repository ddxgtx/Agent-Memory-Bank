"""数据库模块。

SQLAlchemy 2 异步引擎、会话工厂和依赖注入。
"""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings
from app.models import Base


def _make_engine() -> AsyncEngine:
    """创建异步数据库引擎。"""
    settings = get_settings()
    return create_async_engine(
        settings.database_url,
        echo=settings.debug,
        pool_pre_ping=True,
    )


def _make_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """创建异步会话工厂。"""
    return async_sessionmaker(engine, expire_on_commit=False)


_engine = _make_engine()
_session_factory = _make_session_factory(_engine)


async def get_session() -> AsyncIterator[AsyncSession]:
    """获取数据库会话依赖。"""
    async with _session_factory() as session:
        yield session


# FastAPI 依赖注入类型别名
SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def dispose_engine() -> None:
    """关闭数据库引擎。"""
    await _engine.dispose()


async def init_db() -> None:
    """初始化数据库（创建表）。"""
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
