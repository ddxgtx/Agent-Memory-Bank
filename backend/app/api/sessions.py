"""会话管理 API。"""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select

from app.core.database import SessionDep
from app.models import AgentSession

router = APIRouter(prefix="/sessions", tags=["会话管理"])


class SessionResponse(BaseModel):
    """会话响应。"""
    id: str
    workspace_id: str
    agent_type: str
    external_session_id: str
    started_at: datetime
    ended_at: datetime | None
    summary: str
    status: str
    event_count: int


class SessionCreate(BaseModel):
    """创建会话请求。"""
    workspace_id: str
    agent_type: str
    external_session_id: str = ""


class SessionUpdate(BaseModel):
    """更新会话请求。"""
    summary: str | None = None
    status: str | None = None


@router.get("")
async def list_sessions(
    session: SessionDep,
    workspace_id: Annotated[str | None, Query(description="按工作空间筛选")] = None,
    agent_type: Annotated[str | None, Query(description="按 Agent 类型筛选")] = None,
    status: Annotated[str | None, Query(description="按状态筛选")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[SessionResponse]:
    """列出会话。"""
    query = select(AgentSession)

    if workspace_id:
        query = query.where(AgentSession.workspace_id == workspace_id)
    if agent_type:
        query = query.where(AgentSession.agent_type == agent_type)
    if status:
        query = query.where(AgentSession.status == status)

    query = query.order_by(AgentSession.started_at.desc()).limit(limit)
    result = await session.execute(query)
    sessions = result.scalars().all()

    return [
        SessionResponse(
            id=s.id,
            workspace_id=s.workspace_id,
            agent_type=s.agent_type,
            external_session_id=s.external_session_id,
            started_at=s.started_at,
            ended_at=s.ended_at,
            summary=s.summary,
            status=s.status,
            event_count=s.event_count,
        )
        for s in sessions
    ]


@router.post("", status_code=201)
async def create_session(
    session_data: SessionCreate, session: SessionDep
) -> SessionResponse:
    """创建会话。"""
    now = datetime.now(UTC)
    new_session = AgentSession(
        id=str(uuid.uuid4()),
        workspace_id=session_data.workspace_id,
        agent_type=session_data.agent_type,
        external_session_id=session_data.external_session_id,
        started_at=now,
        status="active",
    )
    session.add(new_session)
    await session.commit()
    await session.refresh(new_session)

    return SessionResponse(
        id=new_session.id,
        workspace_id=new_session.workspace_id,
        agent_type=new_session.agent_type,
        external_session_id=new_session.external_session_id,
        started_at=new_session.started_at,
        ended_at=new_session.ended_at,
        summary=new_session.summary,
        status=new_session.status,
        event_count=new_session.event_count,
    )


@router.get("/{session_id}")
async def get_session(session_id: str, session: SessionDep) -> SessionResponse:
    """获取会话详情。"""
    result = await session.execute(
        select(AgentSession).where(AgentSession.id == session_id)
    )
    agent_session = result.scalar_one_or_none()
    if not agent_session:
        raise HTTPException(status_code=404, detail="会话不存在")

    return SessionResponse(
        id=agent_session.id,
        workspace_id=agent_session.workspace_id,
        agent_type=agent_session.agent_type,
        external_session_id=agent_session.external_session_id,
        started_at=agent_session.started_at,
        ended_at=agent_session.ended_at,
        summary=agent_session.summary,
        status=agent_session.status,
        event_count=agent_session.event_count,
    )


@router.patch("/{session_id}")
async def update_session(
    session_id: str, update: SessionUpdate, session: SessionDep
) -> SessionResponse:
    """更新会话。"""
    result = await session.execute(
        select(AgentSession).where(AgentSession.id == session_id)
    )
    agent_session = result.scalar_one_or_none()
    if not agent_session:
        raise HTTPException(status_code=404, detail="会话不存在")

    if update.summary is not None:
        agent_session.summary = update.summary
    if update.status is not None:
        agent_session.status = update.status
        if update.status == "completed":
            agent_session.ended_at = datetime.now(UTC)

    await session.commit()
    await session.refresh(agent_session)

    return SessionResponse(
        id=agent_session.id,
        workspace_id=agent_session.workspace_id,
        agent_type=agent_session.agent_type,
        external_session_id=agent_session.external_session_id,
        started_at=agent_session.started_at,
        ended_at=agent_session.ended_at,
        summary=agent_session.summary,
        status=agent_session.status,
        event_count=agent_session.event_count,
    )


@router.post("/{session_id}/complete")
async def complete_session(session_id: str, session: SessionDep) -> SessionResponse:
    """完成会话。"""
    result = await session.execute(
        select(AgentSession).where(AgentSession.id == session_id)
    )
    agent_session = result.scalar_one_or_none()
    if not agent_session:
        raise HTTPException(status_code=404, detail="会话不存在")

    agent_session.status = "completed"
    agent_session.ended_at = datetime.now(UTC)

    await session.commit()
    await session.refresh(agent_session)

    return SessionResponse(
        id=agent_session.id,
        workspace_id=agent_session.workspace_id,
        agent_type=agent_session.agent_type,
        external_session_id=agent_session.external_session_id,
        started_at=agent_session.started_at,
        ended_at=agent_session.ended_at,
        summary=agent_session.summary,
        status=agent_session.status,
        event_count=agent_session.event_count,
    )


@router.delete("/{session_id}", status_code=204)
async def delete_session(session_id: str, session: SessionDep) -> None:
    """删除会话。"""
    result = await session.execute(
        select(AgentSession).where(AgentSession.id == session_id)
    )
    agent_session = result.scalar_one_or_none()
    if not agent_session:
        raise HTTPException(status_code=404, detail="会话不存在")

    await session.delete(agent_session)
    await session.commit()
