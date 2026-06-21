"""Agent 扫描 API。

提供扫描和导入其他 Agent 会话的接口。
"""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.adapters.agent_readers import (
    AGENT_READERS,
    get_agent_reader,
    scan_all_agents,
)
from app.core.database import SessionDep
from app.models import AgentSession

router = APIRouter(prefix="/agents", tags=["Agent 扫描"])


class AgentInfo(BaseModel):
    """Agent 信息。"""
    agent_type: str
    name: str
    description: str
    session_count: int = 0
    is_available: bool = True


class ScanResult(BaseModel):
    """扫描结果。"""
    total_agents: int
    total_sessions: int
    agents: dict[str, int]


class ImportRequest(BaseModel):
    """导入请求。"""
    agent_type: str
    workspace_id: str
    limit: int = 10


@router.get("", response_model=list[AgentInfo])
async def list_agents() -> list[AgentInfo]:
    """列出所有支持的 Agent。"""
    agents = []
    for agent_type, reader_class in AGENT_READERS.items():
        reader_class()
        agents.append(AgentInfo(
            agent_type=agent_type,
            name=agent_type.replace("-", " ").title(),
            description=f"读取 {agent_type} 的会话文件",
            is_available=True,
        ))
    return agents


@router.get("/scan", response_model=ScanResult)
async def scan_agents() -> ScanResult:
    """扫描所有 Agent 的会话。"""
    results = scan_all_agents()
    total_sessions = sum(len(sessions) for sessions in results.values())

    return ScanResult(
        total_agents=len(results),
        total_sessions=total_sessions,
        agents={agent: len(sessions) for agent, sessions in results.items()},
    )


@router.post("/import")
async def import_from_agent(
    request: ImportRequest,
    session: SessionDep,
) -> dict[str, Any]:
    """从指定 Agent 导入会话。"""
    reader = get_agent_reader(request.agent_type)
    if not reader:
        raise HTTPException(status_code=400, detail=f"不支持的 Agent 类型: {request.agent_type}")

    # 读取会话
    sessions = reader.read_latest_sessions(limit=request.limit)
    if not sessions:
        return {"message": "未找到会话", "imported": 0}

    # 导入会话
    imported_count = 0
    for session_data in sessions:
        events = session_data.get("events", [])
        if not events:
            continue

        # 创建会话记录
        new_session = AgentSession(
            id=events[0].get("session_id", ""),
            workspace_id=request.workspace_id,
            agent_type=request.agent_type,
            external_session_id=session_data.get("file", ""),
            started_at=events[0].get("occurred_at"),
            status="completed",
            event_count=len(events),
            summary=f"从 {request.agent_type} 导入的会话",
        )
        session.add(new_session)
        imported_count += 1

    await session.commit()

    return {
        "message": f"成功导入 {imported_count} 个会话",
        "imported": imported_count,
        "total_events": sum(len(s.get("events", [])) for s in sessions),
    }


@router.get("/{agent_type}/sessions")
async def get_agent_sessions(
    agent_type: str,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """获取指定 Agent 的会话列表。"""
    reader = get_agent_reader(agent_type)
    if not reader:
        raise HTTPException(status_code=400, detail=f"不支持的 Agent 类型: {agent_type}")

    sessions = reader.read_latest_sessions(limit=limit)
    return sessions


@router.post("/{agent_type}/read")
async def read_agent_sessions(
    agent_type: str,
    workspace_id: str,
    limit: int = 10,
) -> dict[str, Any]:
    """读取指定 Agent 的会话并提取记忆。"""
    reader = get_agent_reader(agent_type)
    if not reader:
        raise HTTPException(status_code=400, detail=f"不支持的 Agent 类型: {agent_type}")

    # 读取会话
    sessions = reader.read_latest_sessions(limit=limit)
    if not sessions:
        return {"message": "未找到会话", "sessions": 0, "memories": 0}

    # 提取记忆
    from app.services.extraction import MemoryExtractor
    extractor = MemoryExtractor()

    total_memories = 0
    for session_data in sessions:
        events = session_data.get("events", [])
        if events:
            memories = extractor.extract_memories(events, workspace_id)
            total_memories += len(memories)

    return {
        "message": f"读取 {len(sessions)} 个会话，提取 {total_memories} 条记忆",
        "sessions": len(sessions),
        "memories": total_memories,
    }
