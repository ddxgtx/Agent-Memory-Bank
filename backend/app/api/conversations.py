"""对话详情 API。"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from app.core.database import SessionDep
from app.models import AgentEvent, AgentSession

router = APIRouter(prefix="/conversations", tags=["对话详情"])


class EventResponse(BaseModel):
    """事件响应。"""
    id: str
    session_id: str
    event_type: str
    content: str
    occurred_at: str


class ConversationResponse(BaseModel):
    """对话响应。"""
    session_id: str
    agent_type: str
    summary: str
    event_count: int
    events: list[EventResponse]


@router.get("/{session_id}", response_model=ConversationResponse)
async def get_conversation(
    session_id: str,
    session: SessionDep,
) -> ConversationResponse:
    """获取对话详情。"""
    # 获取会话信息
    result = await session.execute(
        select(AgentSession).where(AgentSession.id == session_id)
    )
    agent_session = result.scalar_one_or_none()
    if not agent_session:
        raise HTTPException(status_code=404, detail="会话不存在")

    # 获取事件列表
    events_result = await session.execute(
        select(AgentEvent)
        .where(AgentEvent.session_id == session_id)
        .order_by(AgentEvent.occurred_at)
        .limit(100)
    )
    events = events_result.scalars().all()

    return ConversationResponse(
        session_id=session_id,
        agent_type=agent_session.agent_type,
        summary=agent_session.summary or "",
        event_count=len(events),
        events=[
            EventResponse(
                id=e.id,
                session_id=e.session_id,
                event_type=e.event_type,
                content=e.content,
                occurred_at=str(e.occurred_at),
            )
            for e in events
        ],
    )


@router.get("/{session_id}/messages", response_model=list[EventResponse])
async def get_messages(
    session_id: str,
    session: SessionDep,
    limit: int = 50,
) -> list[EventResponse]:
    """获取对话消息列表。"""
    result = await session.execute(
        select(AgentEvent)
        .where(AgentEvent.session_id == session_id)
        .order_by(AgentEvent.occurred_at)
        .limit(limit)
    )
    events = result.scalars().all()

    return [
        EventResponse(
            id=e.id,
            session_id=e.session_id,
            event_type=e.event_type,
            content=e.content,
            occurred_at=str(e.occurred_at),
        )
        for e in events
    ]
