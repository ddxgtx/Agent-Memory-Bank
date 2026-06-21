"""记忆治理服务。

处理记忆的去重、合并、冲突检测和来源追踪。
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog, MemoryItem, MemoryRevision, MemorySource


class MemoryGovernance:
    """记忆治理服务。"""

    async def create_memory_with_source(
        self,
        session: AsyncSession,
        memory_data: dict[str, Any],
        source_data: dict[str, Any] | None = None,
    ) -> MemoryItem:
        """创建记忆并关联来源。"""
        # 创建记忆
        memory = MemoryItem(
            id=str(uuid.uuid4()),
            workspace_id=memory_data["workspace_id"],
            memory_type=memory_data["memory_type"],
            subject=memory_data["subject"],
            content=memory_data["content"],
            status="candidate",
            confidence=memory_data.get("confidence", 0.8),
            importance=memory_data.get("importance", 0.5),
            valid_from=datetime.now(UTC),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        session.add(memory)

        # 关联来源
        if source_data:
            source = MemorySource(
                id=str(uuid.uuid4()),
                memory_id=memory.id,
                event_id=source_data.get("event_id"),
                session_id=source_data.get("session_id"),
                agent_type=source_data.get("agent_type", ""),
                source_excerpt=source_data.get("source_excerpt", ""),
                file_path=source_data.get("file_path", ""),
                commit_hash=source_data.get("commit_hash", ""),
                created_at=datetime.now(UTC),
            )
            session.add(source)

        # 记录审计日志
        audit = AuditLog(
            id=str(uuid.uuid4()),
            action="create",
            entity_type="memory",
            entity_id=memory.id,
            actor="system",
            details_json=str(memory_data),
            created_at=datetime.now(UTC),
        )
        session.add(audit)

        await session.commit()
        await session.refresh(memory)

        return memory

    async def check_duplicate(
        self,
        session: AsyncSession,
        workspace_id: str,
        content: str,
    ) -> MemoryItem | None:
        """检查是否存在重复记忆。"""
        # 简单的文本匹配去重
        result = await session.execute(
            select(MemoryItem).where(
                and_(
                    MemoryItem.workspace_id == workspace_id,
                    MemoryItem.content.ilike(f"%{content[:100]}%"),
                    MemoryItem.status.in_(["candidate", "active"]),
                )
            )
        )
        return result.scalar_one_or_none()

    async def update_memory_status(
        self,
        session: AsyncSession,
        memory_id: str,
        new_status: str,
        actor: str = "user",
    ) -> MemoryItem:
        """更新记忆状态并记录修订历史。"""
        result = await session.execute(
            select(MemoryItem).where(MemoryItem.id == memory_id)
        )
        memory = result.scalar_one_or_none()
        if not memory:
            raise ValueError(f"记忆不存在: {memory_id}")

        old_status = memory.status
        memory.status = new_status
        memory.updated_at = datetime.now(UTC)

        # 记录修订历史
        revision = MemoryRevision(
            id=str(uuid.uuid4()),
            memory_id=memory_id,
            old_content=memory.content,
            new_content=memory.content,
            old_status=old_status,
            new_status=new_status,
            changed_by=actor,
            changed_at=datetime.now(UTC),
            reason=f"状态从 {old_status} 变更为 {new_status}",
        )
        session.add(revision)

        # 记录审计日志
        audit = AuditLog(
            id=str(uuid.uuid4()),
            action="update_status",
            entity_type="memory",
            entity_id=memory_id,
            actor=actor,
            details_json=f'{{"old_status": "{old_status}", "new_status": "{new_status}"}}',
            created_at=datetime.now(UTC),
        )
        session.add(audit)

        await session.commit()
        await session.refresh(memory)

        return memory

    async def merge_memories(
        self,
        session: AsyncSession,
        memory_ids: list[str],
        merged_content: str,
        actor: str = "system",
    ) -> MemoryItem:
        """合并多个记忆。"""
        if len(memory_ids) < 2:
            raise ValueError("至少需要两个记忆才能合并")

        # 获取所有记忆
        memories = []
        for memory_id in memory_ids:
            result = await session.execute(
                select(MemoryItem).where(MemoryItem.id == memory_id)
            )
            memory = result.scalar_one_or_none()
            if memory:
                memories.append(memory)

        if len(memories) < 2:
            raise ValueError("找不到足够的记忆进行合并")

        # 使用第一个记忆作为基础
        base_memory = memories[0]
        base_memory.content = merged_content
        base_memory.updated_at = datetime.now(UTC)

        # 将其他记忆标记为已替代
        for memory in memories[1:]:
            memory.status = "superseded"
            memory.updated_at = datetime.now(UTC)

            # 记录修订历史
            revision = MemoryRevision(
                id=str(uuid.uuid4()),
                memory_id=memory.id,
                old_content=memory.content,
                new_content=merged_content,
                old_status=memory.status,
                new_status="superseded",
                changed_by=actor,
                changed_at=datetime.now(UTC),
                reason=f"合并到记忆 {base_memory.id}",
            )
            session.add(revision)

        # 记录审计日志
        audit = AuditLog(
            id=str(uuid.uuid4()),
            action="merge",
            entity_type="memory",
            entity_id=base_memory.id,
            actor=actor,
            details_json=f'{{"merged_ids": {memory_ids}}}',
            created_at=datetime.now(UTC),
        )
        session.add(audit)

        await session.commit()
        await session.refresh(base_memory)

        return base_memory

    async def detect_conflicts(
        self,
        session: AsyncSession,
        workspace_id: str,
    ) -> list[dict[str, Any]]:
        """检测冲突的记忆。"""
        # 获取同一工作空间的活跃记忆
        result = await session.execute(
            select(MemoryItem).where(
                and_(
                    MemoryItem.workspace_id == workspace_id,
                    MemoryItem.status == "active",
                )
            )
        )
        memories = result.scalars().all()

        conflicts = []
        for i, mem1 in enumerate(memories):
            for mem2 in memories[i + 1:]:
                # 检查是否冲突（同一类型但内容不同）
                if (mem1.memory_type == mem2.memory_type and
                    self._is_conflicting(mem1.content, mem2.content)):
                    conflicts.append({
                        "memory1_id": mem1.id,
                        "memory2_id": mem2.id,
                        "memory_type": mem1.memory_type,
                        "reason": "同类型记忆内容冲突",
                    })

        return conflicts

    def _is_conflicting(self, content1: str, content2: str) -> bool:
        """判断两个内容是否冲突。"""
        # 简单实现：检查是否包含相反的关键词
        negation_pairs = [
            ("使用", "不使用"),
            ("启用", "禁用"),
            ("开启", "关闭"),
            ("应该", "不应该"),
            ("必须", "不必"),
        ]

        for pos, neg in negation_pairs:
            if (pos in content1 and neg in content2) or \
               (neg in content1 and pos in content2):
                return True

        return False
