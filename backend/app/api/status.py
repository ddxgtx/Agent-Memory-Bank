"""系统状态 API。"""

from datetime import UTC, datetime

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import func, select

from app.core.database import SessionDep
from app.models import AgentSession, MemoryItem, Workspace

router = APIRouter(prefix="/status", tags=["系统状态"])


class SystemStatus(BaseModel):
    """系统状态模型。"""
    status: str
    uptime_seconds: float
    memory_count: int
    session_count: int
    workspace_count: int
    active_sessions: int
    candidate_memories: int
    active_memories: int
    last_activity: datetime | None = None


class AgentStatus(BaseModel):
    """Agent 状态模型。"""
    agent_type: str
    status: str
    last_seen: datetime | None = None
    session_count: int = 0


# 启动时间
_start_time = datetime.now(UTC)


@router.get("")
async def get_system_status(session: SessionDep) -> SystemStatus:
    """获取系统状态。"""
    now = datetime.now(UTC)
    uptime = (now - _start_time).total_seconds()

    # 统计工作空间数量
    workspace_count = await session.scalar(
        select(func.count()).select_from(Workspace)
    )

    # 统计会话数量
    session_count = await session.scalar(
        select(func.count()).select_from(AgentSession)
    )

    # 统计活跃会话数量
    active_sessions = await session.scalar(
        select(func.count()).select_from(AgentSession).where(
            AgentSession.status == "active"
        )
    )

    # 统计记忆数量
    memory_count = await session.scalar(
        select(func.count()).select_from(MemoryItem)
    )

    # 统计候选记忆数量
    candidate_memories = await session.scalar(
        select(func.count()).select_from(MemoryItem).where(
            MemoryItem.status == "candidate"
        )
    )

    # 统计活跃记忆数量
    active_memories = await session.scalar(
        select(func.count()).select_from(MemoryItem).where(
            MemoryItem.status == "active"
        )
    )

    # 获取最后活动时间
    last_activity_result = await session.execute(
        select(AgentSession.ended_at)
        .where(AgentSession.ended_at.isnot(None))
        .order_by(AgentSession.ended_at.desc())
        .limit(1)
    )
    last_activity = last_activity_result.scalar_one_or_none()

    return SystemStatus(
        status="running",
        uptime_seconds=uptime,
        memory_count=memory_count or 0,
        session_count=session_count or 0,
        workspace_count=workspace_count or 0,
        active_sessions=active_sessions or 0,
        candidate_memories=candidate_memories or 0,
        active_memories=active_memories or 0,
        last_activity=last_activity,
    )


@router.get("/agents")
async def get_agent_status(session: SessionDep) -> list[AgentStatus]:
    """获取各 Agent 状态。"""
    agent_types = ["claude-code", "opencode", "gemini-cli", "codex", "cursor"]
    result = []

    for agent_type in agent_types:
        # 统计会话数量
        session_count = await session.scalar(
            select(func.count()).select_from(AgentSession).where(
                AgentSession.agent_type == agent_type
            )
        )

        # 统计活跃会话数量
        active_count = await session.scalar(
            select(func.count()).select_from(AgentSession).where(
                AgentSession.agent_type == agent_type,
                AgentSession.status == "active",
            )
        )

        # 获取最后活动时间
        last_seen_result = await session.execute(
            select(AgentSession.ended_at)
            .where(
                AgentSession.agent_type == agent_type,
                AgentSession.ended_at.isnot(None),
            )
            .order_by(AgentSession.ended_at.desc())
            .limit(1)
        )
        last_seen = last_seen_result.scalar_one_or_none()

        result.append(AgentStatus(
            agent_type=agent_type,
            status="active" if active_count and active_count > 0 else "idle",
            last_seen=last_seen,
            session_count=session_count or 0,
        ))

    return result


@router.post("/reset", status_code=204)
async def reset_system(session: SessionDep) -> None:
    """重置系统（清空所有数据）。"""
    from sqlalchemy import delete

    # 删除所有数据（按外键依赖顺序）
    await session.execute(delete(MemoryItem))
    await session.execute(delete(AgentSession))
    await session.execute(delete(Workspace))
    await session.commit()
