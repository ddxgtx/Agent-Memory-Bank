"""上下文构建服务。

从记忆中构建上下文，供 Agent 使用。
"""

from typing import Any

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import MemoryItem, Workspace


class ContextBuilder:
    """上下文构建器。"""

    # 默认 Token 预算
    DEFAULT_TOKEN_BUDGET = 2500

    # 记忆类型优先级
    TYPE_PRIORITY = {
        "task_state": 1,
        "architecture_decision": 2,
        "coding_convention": 3,
        "bug_solution": 4,
        "failed_attempt": 5,
        "environment_constraint": 6,
        "project_fact": 7,
        "user_preference": 8,
        "workflow": 9,
        "dependency": 10,
        "security_rule": 11,
        "repository_knowledge": 12,
    }

    async def build_context(
        self,
        session: AsyncSession,
        workspace_id: str,
        query: str = "",
        token_budget: int | None = None,
    ) -> dict[str, Any]:
        """构建上下文。"""
        budget = token_budget or self.DEFAULT_TOKEN_BUDGET

        # 获取工作空间信息
        workspace = await self._get_workspace(session, workspace_id)

        # 获取当前任务状态
        task_state = await self._get_task_state(session, workspace_id)

        # 获取相关记忆
        memories = await self._get_relevant_memories(
            session, workspace_id, query, budget
        )

        # 构建上下文
        context = {
            "项目名称": workspace.name if workspace else "未知项目",
            "当前开发阶段": task_state.get("current_stage", "未知") if task_state else "未知",
            "当前任务": task_state.get("subject", "") if task_state else "",
            "已经完成": task_state.get("completed", []) if task_state else [],
            "正在进行": task_state.get("in_progress", []) if task_state else [],
            "尚未完成": task_state.get("pending", []) if task_state else [],
            "重要架构决策": self._filter_memories_by_type(memories, "architecture_decision"),
            "项目约束": self._filter_memories_by_type(memories, "environment_constraint"),
            "相关问题和失败方案": self._filter_memories_by_type(memories, "bug_solution") +
                              self._filter_memories_by_type(memories, "failed_attempt"),
            "相关文件": self._extract_related_files(memories),
            "记忆摘要": self._generate_summary(memories),
        }

        return context

    async def _get_workspace(
        self, session: AsyncSession, workspace_id: str
    ) -> Workspace | None:
        """获取工作空间。"""
        result = await session.execute(
            select(Workspace).where(Workspace.id == workspace_id)
        )
        return result.scalar_one_or_none()

    async def _get_task_state(
        self, session: AsyncSession, workspace_id: str
    ) -> dict[str, Any] | None:
        """获取当前任务状态。"""
        result = await session.execute(
            select(MemoryItem).where(
                and_(
                    MemoryItem.workspace_id == workspace_id,
                    MemoryItem.memory_type == "task_state",
                    MemoryItem.status == "active",
                )
            ).order_by(MemoryItem.updated_at.desc()).limit(1)
        )
        memory = result.scalar_one_or_none()
        if memory:
            return {
                "subject": memory.subject,
                "content": memory.content,
                "current_stage": "进行中",
                "completed": [],
                "in_progress": [memory.subject],
                "pending": [],
            }
        return None

    async def _get_relevant_memories(
        self,
        session: AsyncSession,
        workspace_id: str,
        query: str,
        token_budget: int,
    ) -> list[MemoryItem]:
        """获取相关记忆。"""
        # 构建查询
        stmt = select(MemoryItem).where(
            and_(
                MemoryItem.workspace_id == workspace_id,
                MemoryItem.status == "active",
            )
        )

        # 如果有查询条件，添加文本匹配
        if query:
            stmt = stmt.where(
                or_(
                    MemoryItem.subject.ilike(f"%{query}%"),
                    MemoryItem.content.ilike(f"%{query}%"),
                )
            )

        # 按重要性排序
        stmt = stmt.order_by(
            MemoryItem.importance.desc(),
            MemoryItem.updated_at.desc(),
        )

        result = await session.execute(stmt)
        memories = result.scalars().all()

        # 按 Token 预算截断
        return self._truncate_by_budget(list(memories), token_budget)

    def _truncate_by_budget(
        self, memories: list[MemoryItem], budget: int
    ) -> list[MemoryItem]:
        """按 Token 预算截断记忆列表。"""
        result = []
        current_tokens = 0

        for memory in memories:
            # 简单估算：1 个中文字符 ≈ 2 个 Token
            memory_tokens = len(memory.content) * 2
            if current_tokens + memory_tokens <= budget:
                result.append(memory)
                current_tokens += memory_tokens
            else:
                break

        return result

    def _filter_memories_by_type(
        self, memories: list[MemoryItem], memory_type: str
    ) -> list[dict[str, str]]:
        """按类型过滤记忆。"""
        return [
            {"subject": m.subject, "content": m.content}
            for m in memories
            if m.memory_type == memory_type
        ]

    def _extract_related_files(self, memories: list[MemoryItem]) -> list[str]:
        """提取相关文件。"""
        files = set()
        for memory in memories:
            # 从内容中提取文件路径
            content = memory.content
            # 简单的文件路径提取
            import re
            file_patterns = re.findall(r"[\w/\\.-]+\.\w+", content)
            files.update(file_patterns)
        return list(files)[:10]

    def _generate_summary(self, memories: list[MemoryItem]) -> str:
        """生成记忆摘要。"""
        if not memories:
            return "暂无相关记忆"

        # 统计各类型记忆数量
        type_counts: dict[str, int] = {}
        for memory in memories:
            type_name = memory.memory_type
            type_counts[type_name] = type_counts.get(type_name, 0) + 1

        summary_parts = []
        for type_name, count in sorted(
            type_counts.items(), key=lambda x: x[1], reverse=True
        )[:5]:
            summary_parts.append(f"{type_name}: {count} 条")

        return f"共 {len(memories)} 条记忆，包含 " + "、".join(summary_parts)

    async def build_session_start_context(
        self,
        session: AsyncSession,
        workspace_id: str,
        agent_type: str,
    ) -> str:
        """构建会话开始时注入的上下文。"""
        context = await self.build_context(session, workspace_id)

        # 格式化为文本
        lines = [
            "=== 项目记忆上下文 ===",
            "",
            f"项目名称: {context['项目名称']}",
            f"当前开发阶段: {context['当前开发阶段']}",
            "",
        ]

        if context["当前任务"]:
            lines.append(f"当前任务: {context['当前任务']}")
            lines.append("")

        if context["重要架构决策"]:
            lines.append("重要架构决策:")
            for decision in context["重要架构决策"][:3]:
                lines.append(f"  - {decision['subject']}")
            lines.append("")

        if context["项目约束"]:
            lines.append("项目约束:")
            for constraint in context["项目约束"][:3]:
                lines.append(f"  - {constraint['subject']}")
            lines.append("")

        if context["相关问题和失败方案"]:
            lines.append("相关问题和失败方案:")
            for issue in context["相关问题和失败方案"][:3]:
                lines.append(f"  - {issue['subject']}")
            lines.append("")

        lines.append("========================")

        return "\n".join(lines)
