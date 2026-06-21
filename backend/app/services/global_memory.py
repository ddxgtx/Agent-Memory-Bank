"""全局记忆服务。

提取和管理跨 Agent 共享的全局记忆。
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import MemoryItem


class GlobalMemoryService:
    """全局记忆服务。"""

    # 记忆类型优先级（用于注入排序）
    TYPE_PRIORITY = {
        "architecture_decision": 1,
        "coding_convention": 2,
        "bug_solution": 3,
        "task_state": 4,
        "environment_constraint": 5,
        "project_fact": 6,
        "failed_attempt": 7,
        "user_preference": 8,
        "workflow": 9,
        "dependency": 10,
        "security_rule": 11,
        "repository_knowledge": 12,
    }

    async def extract_global_memories(
        self,
        session: AsyncSession,
        workspace_id: str,
    ) -> list[dict[str, Any]]:
        """提取全局记忆（跨 Agent 共享）。"""
        # 获取所有活跃记忆
        result = await session.execute(
            select(MemoryItem).where(
                MemoryItem.workspace_id == workspace_id,
                MemoryItem.status == "active",
            ).order_by(
                MemoryItem.importance.desc(),
                MemoryItem.confidence.desc(),
            )
        )
        memories = result.scalars().all()

        return [
            {
                "id": m.id,
                "memory_type": m.memory_type,
                "subject": m.subject,
                "content": m.content,
                "confidence": m.confidence,
                "importance": m.importance,
                "source_count": len(m.sources) if m.sources else 0,
            }
            for m in memories
        ]

    async def get_context_for_agent(
        self,
        session: AsyncSession,
        workspace_id: str,
        agent_type: str,
        query: str = "",
        token_budget: int = 2500,
    ) -> str:
        """为指定 Agent 构建上下文（用于注入对话）。"""
        # 获取全局记忆
        memories = await self._get_relevant_memories(
            session, workspace_id, query, token_budget
        )

        # 构建上下文文本
        context_parts = [
            "=== 项目记忆上下文 ===",
            "",
            "以下是从多个 AI 助手对话中提取的项目知识：",
            "",
        ]

        # 按类型分组
        by_type: dict[str, list[dict[str, Any]]] = {}
        for memory in memories:
            mem_type = memory["memory_type"]
            if mem_type not in by_type:
                by_type[mem_type] = []
            by_type[mem_type].append(memory)

        # 按优先级输出
        for mem_type in sorted(by_type.keys(), key=lambda x: self.TYPE_PRIORITY.get(x, 99)):
            type_memories = by_type[mem_type]
            type_label = self._get_type_label(mem_type)
            context_parts.append(f"## {type_label}")
            context_parts.append("")

            for memory in type_memories[:3]:  # 每种类型最多 3 条
                context_parts.append(f"- {memory['subject']}")
                if memory["content"] != memory["subject"]:
                    # 截断过长内容
                    content = memory["content"][:200]
                    if len(memory["content"]) > 200:
                        content += "..."
                    context_parts.append(f"  {content}")
                context_parts.append("")

        context_parts.extend([
            "========================",
            "",
            f"（来自 {agent_type} 的项目记忆，共 {len(memories)} 条）",
        ])

        return "\n".join(context_parts)

    async def get_injection_prompt(
        self,
        session: AsyncSession,
        workspace_id: str,
        agent_type: str,
        user_message: str,
    ) -> str:
        """获取注入提示（用于在用户消息前添加上下文）。"""
        context = await self.get_context_for_agent(
            session, workspace_id, agent_type, user_message
        )

        if not context or "共 0 条" in context:
            return user_message

        return f"{context}\n\n---\n\n用户消息：\n{user_message}"

    async def _get_relevant_memories(
        self,
        session: AsyncSession,
        workspace_id: str,
        query: str,
        token_budget: int,
    ) -> list[dict[str, Any]]:
        """获取相关记忆。"""
        # 构建查询
        stmt = select(MemoryItem).where(
            MemoryItem.workspace_id == workspace_id,
            MemoryItem.status == "active",
        )

        # 如果有查询条件，添加文本匹配
        if query:
            from sqlalchemy import or_
            stmt = stmt.where(
                or_(
                    MemoryItem.subject.ilike(f"%{query}%"),
                    MemoryItem.content.ilike(f"%{query}%"),
                )
            )

        # 按重要性排序
        stmt = stmt.order_by(
            MemoryItem.importance.desc(),
            MemoryItem.confidence.desc(),
        )

        result = await session.execute(stmt)
        memories = result.scalars().all()

        # 按 Token 预算截断
        current_tokens = 0
        selected = []
        for memory in memories:
            # 简单估算：1 个中文字符 ≈ 2 个 Token
            memory_tokens = len(memory.content) * 2
            if current_tokens + memory_tokens <= token_budget:
                selected.append({
                    "id": memory.id,
                    "memory_type": memory.memory_type,
                    "subject": memory.subject,
                    "content": memory.content,
                    "confidence": memory.confidence,
                    "importance": memory.importance,
                    "source_count": 0,
                })
                current_tokens += memory_tokens

        return selected

    def _get_type_label(self, memory_type: str) -> str:
        """获取记忆类型标签。"""
        labels = {
            "project_fact": "项目事实",
            "architecture_decision": "架构决策",
            "coding_convention": "编码规范",
            "task_state": "任务状态",
            "bug_solution": "问题解决",
            "failed_attempt": "失败尝试",
            "environment_constraint": "环境约束",
            "user_preference": "用户偏好",
            "workflow": "工作流",
            "dependency": "依赖",
            "security_rule": "安全规则",
            "repository_knowledge": "仓库知识",
        }
        return labels.get(memory_type, memory_type)

    async def promote_memory(
        self,
        session: AsyncSession,
        memory_id: str,
    ) -> MemoryItem | None:
        """将候选记忆提升为活跃记忆。"""
        result = await session.execute(
            select(MemoryItem).where(MemoryItem.id == memory_id)
        )
        memory = result.scalar_one_or_none()
        if memory and memory.status == "candidate":
            memory.status = "active"
            memory.updated_at = datetime.now(UTC)
            await session.commit()
            return memory
        return None

    async def demote_memory(
        self,
        session: AsyncSession,
        memory_id: str,
    ) -> MemoryItem | None:
        """将活跃记忆降级为候选。"""
        result = await session.execute(
            select(MemoryItem).where(MemoryItem.id == memory_id)
        )
        memory = result.scalar_one_or_none()
        if memory and memory.status == "active":
            memory.status = "candidate"
            memory.updated_at = datetime.now(UTC)
            await session.commit()
            return memory
        return None


# 全局实例
global_memory_service = GlobalMemoryService()
