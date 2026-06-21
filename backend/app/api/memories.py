"""记忆管理 API。"""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import or_, select

from app.core.database import SessionDep
from app.models import MemoryItem

router = APIRouter(prefix="/memories", tags=["记忆管理"])


class MemoryResponse(BaseModel):
    """记忆响应。"""
    id: str
    workspace_id: str
    memory_type: str
    subject: str
    content: str
    status: str
    confidence: float
    importance: float
    valid_from: datetime
    valid_until: datetime | None
    created_at: datetime
    updated_at: datetime
    source_count: int


class MemoryCreate(BaseModel):
    """创建记忆请求。"""
    workspace_id: str
    memory_type: str
    subject: str
    content: str
    confidence: float = 0.8
    importance: float = 0.5


class MemoryUpdate(BaseModel):
    """更新记忆请求。"""
    subject: str | None = None
    content: str | None = None
    status: str | None = None
    confidence: float | None = None
    importance: float | None = None


def _to_response(memory: MemoryItem) -> MemoryResponse:
    """转换为响应模型。"""
    return MemoryResponse(
        id=memory.id,
        workspace_id=memory.workspace_id,
        memory_type=memory.memory_type,
        subject=memory.subject,
        content=memory.content,
        status=memory.status,
        confidence=memory.confidence,
        importance=memory.importance,
        valid_from=memory.valid_from,
        valid_until=memory.valid_until,
        created_at=memory.created_at,
        updated_at=memory.updated_at,
        source_count=0,  # 暂时设为 0，后续可以通过查询获取
    )


@router.get("")
async def list_memories(
    session: SessionDep,
    workspace_id: Annotated[str | None, Query(description="按工作空间筛选")] = None,
    memory_type: Annotated[str | None, Query(description="按记忆类型筛选")] = None,
    status: Annotated[str | None, Query(description="按状态筛选")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[MemoryResponse]:
    """列出记忆。"""
    query = select(MemoryItem)

    if workspace_id:
        query = query.where(MemoryItem.workspace_id == workspace_id)
    if memory_type:
        query = query.where(MemoryItem.memory_type == memory_type)
    if status:
        query = query.where(MemoryItem.status == status)

    query = query.order_by(MemoryItem.importance.desc()).offset(offset).limit(limit)
    result = await session.execute(query)
    memories = result.scalars().all()

    return [_to_response(m) for m in memories]


@router.post("", status_code=201)
async def create_memory(
    memory_data: MemoryCreate, session: SessionDep
) -> MemoryResponse:
    """创建记忆。"""
    now = datetime.now(UTC)
    new_memory = MemoryItem(
        id=str(uuid.uuid4()),
        workspace_id=memory_data.workspace_id,
        memory_type=memory_data.memory_type,
        subject=memory_data.subject,
        content=memory_data.content,
        status="candidate",
        confidence=memory_data.confidence,
        importance=memory_data.importance,
        valid_from=now,
        created_at=now,
        updated_at=now,
    )
    session.add(new_memory)
    await session.commit()
    await session.refresh(new_memory)

    return _to_response(new_memory)


@router.get("/search")
async def search_memories(
    session: SessionDep,
    query: Annotated[str, Query(description="搜索关键词")],
    workspace_id: Annotated[str | None, Query()] = None,
    memory_type: Annotated[str | None, Query()] = None,
    status: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[MemoryResponse]:
    """搜索记忆（简单文本匹配，Sprint 5 将使用 FTS5）。"""
    stmt = select(MemoryItem).where(
        or_(
            MemoryItem.subject.ilike(f"%{query}%"),
            MemoryItem.content.ilike(f"%{query}%"),
        )
    )

    if workspace_id:
        stmt = stmt.where(MemoryItem.workspace_id == workspace_id)
    if memory_type:
        stmt = stmt.where(MemoryItem.memory_type == memory_type)
    if status:
        stmt = stmt.where(MemoryItem.status == status)

    stmt = stmt.order_by(MemoryItem.importance.desc()).limit(limit)
    result = await session.execute(stmt)
    memories = result.scalars().all()

    return [_to_response(m) for m in memories]


@router.get("/types")
async def get_memory_types() -> list[str]:
    """获取所有记忆类型。"""
    return [
        "project_fact",
        "architecture_decision",
        "coding_convention",
        "task_state",
        "bug_solution",
        "failed_attempt",
        "environment_constraint",
        "user_preference",
        "workflow",
        "dependency",
        "security_rule",
        "repository_knowledge",
    ]


@router.get("/{memory_id}")
async def get_memory(memory_id: str, session: SessionDep) -> MemoryResponse:
    """获取记忆详情。"""
    result = await session.execute(
        select(MemoryItem).where(MemoryItem.id == memory_id)
    )
    memory = result.scalar_one_or_none()
    if not memory:
        raise HTTPException(status_code=404, detail="记忆不存在")

    return _to_response(memory)


@router.patch("/{memory_id}")
async def update_memory(
    memory_id: str, update: MemoryUpdate, session: SessionDep
) -> MemoryResponse:
    """更新记忆。"""
    result = await session.execute(
        select(MemoryItem).where(MemoryItem.id == memory_id)
    )
    memory = result.scalar_one_or_none()
    if not memory:
        raise HTTPException(status_code=404, detail="记忆不存在")

    if update.subject is not None:
        memory.subject = update.subject
    if update.content is not None:
        memory.content = update.content
    if update.status is not None:
        memory.status = update.status
    if update.confidence is not None:
        memory.confidence = update.confidence
    if update.importance is not None:
        memory.importance = update.importance
    memory.updated_at = datetime.now(UTC)

    await session.commit()
    await session.refresh(memory)

    return _to_response(memory)


@router.post("/{memory_id}/activate")
async def activate_memory(memory_id: str, session: SessionDep) -> MemoryResponse:
    """激活记忆（从候选变为活跃）。"""
    result = await session.execute(
        select(MemoryItem).where(MemoryItem.id == memory_id)
    )
    memory = result.scalar_one_or_none()
    if not memory:
        raise HTTPException(status_code=404, detail="记忆不存在")

    memory.status = "active"
    memory.updated_at = datetime.now(UTC)

    await session.commit()
    await session.refresh(memory)

    return _to_response(memory)


@router.post("/{memory_id}/reject")
async def reject_memory(memory_id: str, session: SessionDep) -> MemoryResponse:
    """拒绝记忆。"""
    result = await session.execute(
        select(MemoryItem).where(MemoryItem.id == memory_id)
    )
    memory = result.scalar_one_or_none()
    if not memory:
        raise HTTPException(status_code=404, detail="记忆不存在")

    memory.status = "rejected"
    memory.updated_at = datetime.now(UTC)

    await session.commit()
    await session.refresh(memory)

    return _to_response(memory)


@router.delete("/{memory_id}", status_code=204)
async def delete_memory(memory_id: str, session: SessionDep) -> None:
    """删除记忆。"""
    result = await session.execute(
        select(MemoryItem).where(MemoryItem.id == memory_id)
    )
    memory = result.scalar_one_or_none()
    if not memory:
        raise HTTPException(status_code=404, detail="记忆不存在")

    await session.delete(memory)
    await session.commit()
