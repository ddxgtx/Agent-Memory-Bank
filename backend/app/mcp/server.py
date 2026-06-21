"""MCP Server 实现。

Model Context Protocol 服务器，向其他 Agent 提供记忆服务。
"""

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.core.database import SessionDep
from app.models import AgentEvent, AgentSession, MemoryItem
from app.services.context_builder import ContextBuilder
from app.services.governance import MemoryGovernance

router = APIRouter(prefix="/mcp", tags=["MCP Server"])

# 服务实例
context_builder = ContextBuilder()
memory_governance = MemoryGovernance()


class MCPToolCall(BaseModel):
    """MCP 工具调用。"""
    name: str = Field(description="工具名称")
    arguments: dict[str, Any] = Field(default_factory=dict, description="工具参数")


class MCPToolResult(BaseModel):
    """MCP 工具结果。"""
    content: list[dict[str, Any]] = Field(description="结果内容")
    isError: bool = Field(default=False, description="是否为错误")


class MCPResource(BaseModel):
    """MCP 资源。"""
    uri: str = Field(description="资源 URI")
    name: str = Field(description="资源名称")
    description: str = Field(default="", description="资源描述")
    mimeType: str = Field(default="text/plain", description="MIME 类型")


# MCP 工具定义 - 包含实时上下文功能
MCP_TOOLS = [
    {
        "name": "memory_search",
        "description": "搜索记忆",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"},
                "workspace_id": {"type": "string", "description": "工作空间 ID"},
                "memory_type": {"type": "string", "description": "记忆类型"},
                "limit": {"type": "integer", "description": "返回数量限制", "default": 10},
            },
            "required": ["query"],
        },
    },
    {
        "name": "memory_get",
        "description": "获取记忆详情",
        "inputSchema": {
            "type": "object",
            "properties": {
                "memory_id": {"type": "string", "description": "记忆 ID"},
            },
            "required": ["memory_id"],
        },
    },
    {
        "name": "memory_context",
        "description": "获取项目上下文",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_id": {"type": "string", "description": "工作空间 ID"},
                "query": {"type": "string", "description": "查询关键词"},
                "token_budget": {"type": "integer", "description": "Token 预算", "default": 2500},
            },
            "required": ["workspace_id"],
        },
    },
    {
        "name": "memory_remember",
        "description": "创建新记忆",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_id": {"type": "string", "description": "工作空间 ID"},
                "memory_type": {"type": "string", "description": "记忆类型"},
                "subject": {"type": "string", "description": "记忆主题"},
                "content": {"type": "string", "description": "记忆内容"},
                "confidence": {"type": "number", "description": "置信度", "default": 0.8},
                "importance": {"type": "number", "description": "重要性", "default": 0.5},
            },
            "required": ["workspace_id", "memory_type", "subject", "content"],
        },
    },
    {
        "name": "memory_update",
        "description": "更新记忆",
        "inputSchema": {
            "type": "object",
            "properties": {
                "memory_id": {"type": "string", "description": "记忆 ID"},
                "subject": {"type": "string", "description": "新主题"},
                "content": {"type": "string", "description": "新内容"},
                "status": {"type": "string", "description": "新状态"},
            },
            "required": ["memory_id"],
        },
    },
    {
        "name": "memory_forget",
        "description": "删除记忆",
        "inputSchema": {
            "type": "object",
            "properties": {
                "memory_id": {"type": "string", "description": "记忆 ID"},
            },
            "required": ["memory_id"],
        },
    },
    {
        "name": "memory_feedback",
        "description": "提供记忆反馈",
        "inputSchema": {
            "type": "object",
            "properties": {
                "memory_id": {"type": "string", "description": "记忆 ID"},
                "feedback": {"type": "string", "description": "反馈类型: approve, reject, useful, not_useful"},
                "comment": {"type": "string", "description": "反馈评论"},
            },
            "required": ["memory_id", "feedback"],
        },
    },
    {
        "name": "memory_history",
        "description": "获取记忆历史",
        "inputSchema": {
            "type": "object",
            "properties": {
                "memory_id": {"type": "string", "description": "记忆 ID"},
            },
            "required": ["memory_id"],
        },
    },
    {
        "name": "agent_scan",
        "description": "扫描所有 Agent 的会话",
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "agent_read",
        "description": "读取指定 Agent 的会话并提取记忆",
        "inputSchema": {
            "type": "object",
            "properties": {
                "agent_type": {"type": "string", "description": "Agent 类型 (claude-code, opencode, gemini-cli, codex)"},
                "workspace_id": {"type": "string", "description": "工作空间 ID"},
                "limit": {"type": "integer", "description": "读取会话数量", "default": 10},
            },
            "required": ["agent_type", "workspace_id"],
        },
    },
    {
        "name": "agent_list",
        "description": "列出所有支持的 Agent 类型",
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "global_memory_context",
        "description": "获取全局记忆上下文（用于注入到其他 Agent 对话）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_id": {"type": "string", "description": "工作空间 ID"},
                "agent_type": {"type": "string", "description": "目标 Agent 类型"},
                "query": {"type": "string", "description": "查询关键词", "default": ""},
                "token_budget": {"type": "integer", "description": "Token 预算", "default": 2500},
            },
            "required": ["workspace_id", "agent_type"],
        },
    },
    {
        "name": "global_memory_inject",
        "description": "获取注入提示（将全局记忆添加到用户消息前）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_id": {"type": "string", "description": "工作空间 ID"},
                "agent_type": {"type": "string", "description": "目标 Agent 类型"},
                "user_message": {"type": "string", "description": "用户消息"},
            },
            "required": ["workspace_id", "agent_type", "user_message"],
        },
    },
    {
        "name": "memory_promote",
        "description": "将候选记忆提升为活跃状态",
        "inputSchema": {
            "type": "object",
            "properties": {
                "memory_id": {"type": "string", "description": "记忆 ID"},
            },
            "required": ["memory_id"],
        },
    },
    {
        "name": "memory_demote",
        "description": "将活跃记忆降级为候选状态",
        "inputSchema": {
            "type": "object",
            "properties": {
                "memory_id": {"type": "string", "description": "记忆 ID"},
            },
            "required": ["memory_id"],
        },
    },
    {
        "name": "user_profile",
        "description": "获取用户画像（汇总所有平台）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_id": {"type": "string", "description": "工作空间 ID"},
            },
            "required": ["workspace_id"],
        },
    },
    {
        "name": "user_profile_context",
        "description": "获取包含用户画像的全局上下文",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_id": {"type": "string", "description": "工作空间 ID"},
                "agent_type": {"type": "string", "description": "目标 Agent 类型"},
                "token_budget": {"type": "integer", "description": "Token 预算", "default": 3000},
            },
            "required": ["workspace_id", "agent_type"],
        },
    },
    {
        "name": "user_profile_inject",
        "description": "注入用户画像到用户消息",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_id": {"type": "string", "description": "工作空间 ID"},
                "agent_type": {"type": "string", "description": "目标 Agent 类型"},
                "user_message": {"type": "string", "description": "用户消息"},
            },
            "required": ["workspace_id", "agent_type", "user_message"],
        },
    },
]


@router.get("/tools", response_model=list[dict[str, Any]])
async def list_tools() -> list[dict[str, Any]]:
    """列出所有 MCP 工具。"""
    return MCP_TOOLS


@router.post("/call", response_model=MCPToolResult)
async def call_tool(
    session: SessionDep,
    call: MCPToolCall,
) -> MCPToolResult:
    """调用 MCP 工具。"""
    try:
        if call.name == "memory_search":
            return await _memory_search(session, call.arguments)
        if call.name == "memory_get":
            return await _memory_get(session, call.arguments)
        if call.name == "memory_context":
            return await _memory_context(session, call.arguments)
        if call.name == "memory_remember":
            return await _memory_remember(session, call.arguments)
        if call.name == "memory_update":
            return await _memory_update(session, call.arguments)
        if call.name == "memory_forget":
            return await _memory_forget(session, call.arguments)
        if call.name == "memory_feedback":
            return await _memory_feedback(session, call.arguments)
        if call.name == "memory_history":
            return await _memory_history(session, call.arguments)
        if call.name == "agent_scan":
            return await _agent_scan()
        if call.name == "agent_read":
            return await _agent_read(session, call.arguments)
        if call.name == "agent_list":
            return await _agent_list()
        if call.name == "global_memory_context":
            return await _global_memory_context(session, call.arguments)
        if call.name == "global_memory_inject":
            return await _global_memory_inject(session, call.arguments)
        if call.name == "memory_promote":
            return await _memory_promote(session, call.arguments)
        if call.name == "memory_demote":
            return await _memory_demote(session, call.arguments)
        if call.name == "user_profile":
            return await _user_profile(session, call.arguments)
        if call.name == "user_profile_context":
            return await _user_profile_context(session, call.arguments)
        if call.name == "user_profile_inject":
            return await _user_profile_inject(session, call.arguments)
        return MCPToolResult(
            content=[{"type": "text", "text": f"未知工具: {call.name}"}],
            isError=True,
        )
    except Exception as e:
        return MCPToolResult(
            content=[{"type": "text", "text": f"工具调用失败: {e!s}"}],
            isError=True,
        )


async def _user_profile(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """获取用户画像。"""
    from app.services.user_profile import user_profile_service

    workspace_id = args.get("workspace_id", "")

    profile = await user_profile_service.extract_user_profile(
        session, workspace_id
    )

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": json.dumps(profile, ensure_ascii=False, default=str),
        }]
    )


async def _user_profile_context(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """获取包含用户画像的全局上下文。"""
    from app.services.user_profile import user_profile_service

    workspace_id = args.get("workspace_id", "")
    agent_type = args.get("agent_type", "")
    token_budget = args.get("token_budget", 3000)

    context = await user_profile_service.get_global_context(
        session, workspace_id, agent_type, token_budget
    )

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": context,
        }]
    )


async def _user_profile_inject(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """注入用户画像到用户消息。"""
    from app.services.user_profile import user_profile_service

    workspace_id = args.get("workspace_id", "")
    agent_type = args.get("agent_type", "")
    user_message = args.get("user_message", "")

    injected = await user_profile_service.inject_profile_context(
        session, workspace_id, agent_type, user_message
    )

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": injected,
        }]
    )


async def _memory_search(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """搜索记忆。"""
    from app.api.memories import search_memories

    query = args.get("query", "")
    workspace_id = args.get("workspace_id")
    memory_type = args.get("memory_type")
    limit = args.get("limit", 10)

    # 使用现有的搜索功能
    results = await search_memories(
        session=session,
        query=query,
        workspace_id=workspace_id,
        memory_type=memory_type,
        limit=limit,
    )

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": json.dumps([r.model_dump() for r in results], ensure_ascii=False, default=str),
        }]
    )


async def _memory_get(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """获取记忆详情。"""
    from app.api.memories import get_memory

    memory_id = args.get("memory_id", "")
    result = await get_memory(memory_id=memory_id, session=session)

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": json.dumps(result.model_dump(), ensure_ascii=False, default=str),
        }]
    )


async def _memory_context(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """获取项目上下文。"""
    workspace_id = args.get("workspace_id", "")
    query = args.get("query", "")
    token_budget = args.get("token_budget", 2500)

    context = await context_builder.build_context(
        session=session,
        workspace_id=workspace_id,
        query=query,
        token_budget=token_budget,
    )

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": json.dumps(context, ensure_ascii=False, default=str),
        }]
    )


async def _memory_remember(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """创建新记忆。"""
    from app.api.memories import MemoryCreate, create_memory

    memory_data = MemoryCreate(
        workspace_id=args["workspace_id"],
        memory_type=args["memory_type"],
        subject=args["subject"],
        content=args["content"],
        confidence=args.get("confidence", 0.8),
        importance=args.get("importance", 0.5),
    )

    result = await create_memory(memory_data=memory_data, session=session)

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": json.dumps(result.model_dump(), ensure_ascii=False, default=str),
        }]
    )


async def _memory_update(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """更新记忆。"""
    from app.api.memories import MemoryUpdate, update_memory

    memory_id = args.pop("memory_id")
    update_data = MemoryUpdate(**args)

    result = await update_memory(
        memory_id=memory_id, update=update_data, session=session
    )

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": json.dumps(result.model_dump(), ensure_ascii=False, default=str),
        }]
    )


async def _memory_forget(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """删除记忆。"""
    from app.api.memories import delete_memory

    memory_id = args.get("memory_id", "")
    await delete_memory(memory_id=memory_id, session=session)

    return MCPToolResult(
        content=[{"type": "text", "text": "记忆已删除"}]
    )


async def _memory_feedback(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """提供记忆反馈。"""
    from app.api.memories import activate_memory, reject_memory

    memory_id = args.get("memory_id", "")
    feedback = args.get("feedback", "")

    if feedback == "approve":
        result = await activate_memory(memory_id=memory_id, session=session)
    elif feedback == "reject":
        result = await reject_memory(memory_id=memory_id, session=session)
    else:
        return MCPToolResult(
            content=[{"type": "text", "text": f"不支持的反馈类型: {feedback}"}],
            isError=True,
        )

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": json.dumps(result.model_dump(), ensure_ascii=False, default=str),
        }]
    )


async def _memory_history(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """获取记忆历史。"""
    from sqlalchemy import select

    from app.models import MemoryRevision

    memory_id = args.get("memory_id", "")

    result = await session.execute(
        select(MemoryRevision)
        .where(MemoryRevision.memory_id == memory_id)
        .order_by(MemoryRevision.changed_at.desc())
    )
    revisions = result.scalars().all()

    history = [
        {
            "id": r.id,
            "old_status": r.old_status,
            "new_status": r.new_status,
            "changed_by": r.changed_by,
            "changed_at": r.changed_at.isoformat() if r.changed_at else None,
            "reason": r.reason,
        }
        for r in revisions
    ]

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": json.dumps(history, ensure_ascii=False, default=str),
        }]
    )


async def _agent_scan() -> MCPToolResult:
    """扫描所有 Agent 的会话。"""
    from app.adapters.agent_readers import scan_all_agents

    results = scan_all_agents()
    total_sessions = sum(len(sessions) for sessions in results.values())

    summary = {
        "total_agents": len(results),
        "total_sessions": total_sessions,
        "agents": {agent: len(sessions) for agent, sessions in results.items()},
    }

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": json.dumps(summary, ensure_ascii=False, default=str),
        }]
    )


async def _agent_read(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """读取指定 Agent 的会话并提取记忆。"""
    from app.adapters.agent_readers import get_agent_reader
    from app.services.extraction import MemoryExtractor

    agent_type = args.get("agent_type", "")
    workspace_id = args.get("workspace_id", "")
    limit = args.get("limit", 10)

    reader = get_agent_reader(agent_type)
    if not reader:
        return MCPToolResult(
            content=[{"type": "text", "text": f"不支持的 Agent 类型: {agent_type}"}],
            isError=True,
        )

    # 读取会话
    sessions = reader.read_latest_sessions(limit=limit)
    if not sessions:
        return MCPToolResult(
            content=[{"type": "text", "text": f"未找到 {agent_type} 的会话"}],
        )

    # 提取记忆并保存
    extractor = MemoryExtractor()
    total_memories = 0
    saved_sessions = 0
    saved_events = 0
    now = datetime.now(UTC)

    for session_data in sessions:
        events = session_data.get("events", [])
        if not events:
            continue

        # 保存会话到数据库（检查是否已存在）
        session_id = events[0].get("session_id", str(uuid.uuid4()))

        # 检查会话是否已存在
        from sqlalchemy import select
        existing = await session.execute(
            select(AgentSession).where(AgentSession.id == session_id)
        )
        if existing.scalar_one_or_none():
            continue  # 跳过已存在的会话

        new_session = AgentSession(
            id=session_id,
            workspace_id=workspace_id,
            agent_type=agent_type,
            external_session_id=session_data.get("file", ""),
            started_at=now,
            status="completed",
            event_count=len(events),
            summary=f"从 {agent_type} 读取的会话 ({len(events)} 条消息)",
        )
        session.add(new_session)
        saved_sessions += 1

        # 保存事件到数据库
        for event_data in events:
            # 处理时间字段
            occurred_at = event_data.get("occurred_at", now)
            if isinstance(occurred_at, str):
                try:
                    occurred_at = datetime.fromisoformat(occurred_at.replace("Z", "+00:00"))
                except ValueError:
                    occurred_at = now

            event = AgentEvent(
                id=event_data.get("id", str(uuid.uuid4())),
                session_id=session_id,
                event_type=event_data.get("event_type", "assistant.message"),
                content=event_data.get("content", ""),
                occurred_at=occurred_at,
                idempotency_key=event_data.get("idempotency_key", f"{session_id}:{saved_events}"),
            )
            session.add(event)
            saved_events += 1

        # 提取记忆
        memories = extractor.extract_memories(events, workspace_id)
        for memory_data in memories:
            memory = MemoryItem(
                id=memory_data.get("id", str(uuid.uuid4())),
                workspace_id=workspace_id,
                memory_type=memory_data.get("memory_type", "task_state"),
                subject=memory_data.get("subject", ""),
                content=memory_data.get("content", ""),
                status="candidate",
                confidence=memory_data.get("confidence", 0.8),
                importance=memory_data.get("importance", 0.5),
                valid_from=now,
                created_at=now,
                updated_at=now,
            )
            session.add(memory)
            total_memories += 1

    await session.commit()

    result = {
        "agent_type": agent_type,
        "sessions_found": len(sessions),
        "sessions_saved": saved_sessions,
        "events_saved": saved_events,
        "memories_extracted": total_memories,
    }

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": json.dumps(result, ensure_ascii=False, default=str),
        }]
    )


async def _agent_list() -> MCPToolResult:
    """列出所有支持的 Agent 类型。"""
    from app.adapters.agent_readers import AGENT_READERS

    agents = [
        {
            "agent_type": agent_type,
            "name": agent_type.replace("-", " ").title(),
        }
        for agent_type in AGENT_READERS
    ]

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": json.dumps(agents, ensure_ascii=False, default=str),
        }]
    )


async def _global_memory_context(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """获取全局记忆上下文。"""
    from app.services.global_memory import global_memory_service

    workspace_id = args.get("workspace_id", "")
    agent_type = args.get("agent_type", "")
    query = args.get("query", "")
    token_budget = args.get("token_budget", 2500)

    context = await global_memory_service.get_context_for_agent(
        session=session,
        workspace_id=workspace_id,
        agent_type=agent_type,
        query=query,
        token_budget=token_budget,
    )

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": context,
        }]
    )


async def _global_memory_inject(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """获取注入提示（将全局记忆添加到用户消息前）。"""
    from app.services.global_memory import global_memory_service

    workspace_id = args.get("workspace_id", "")
    agent_type = args.get("agent_type", "")
    user_message = args.get("user_message", "")

    injected = await global_memory_service.get_injection_prompt(
        session=session,
        workspace_id=workspace_id,
        agent_type=agent_type,
        user_message=user_message,
    )

    return MCPToolResult(
        content=[{
            "type": "text",
            "text": injected,
        }]
    )


async def _memory_promote(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """将候选记忆提升为活跃状态。"""
    from app.services.global_memory import global_memory_service

    memory_id = args.get("memory_id", "")

    memory = await global_memory_service.promote_memory(session, memory_id)
    if memory:
        return MCPToolResult(
            content=[{
                "type": "text",
                "text": json.dumps({
                    "id": memory.id,
                    "status": memory.status,
                    "subject": memory.subject,
                }, ensure_ascii=False, default=str),
            }]
        )
    return MCPToolResult(
        content=[{"type": "text", "text": "记忆不存在或状态不正确"}],
        isError=True,
    )


async def _memory_demote(
    session: SessionDep, args: dict[str, Any]
) -> MCPToolResult:
    """将活跃记忆降级为候选状态。"""
    from app.services.global_memory import global_memory_service

    memory_id = args.get("memory_id", "")

    memory = await global_memory_service.demote_memory(session, memory_id)
    if memory:
        return MCPToolResult(
            content=[{
                "type": "text",
                "text": json.dumps({
                    "id": memory.id,
                    "status": memory.status,
                    "subject": memory.subject,
                }, ensure_ascii=False, default=str),
            }]
        )
    return MCPToolResult(
        content=[{"type": "text", "text": "记忆不存在或状态不正确"}],
        isError=True,
    )
