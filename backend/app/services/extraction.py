"""记忆提取服务。

从会话事件中提取长期记忆。
"""

import re
import uuid
from datetime import UTC, datetime
from typing import Any

from app.schemas.events import EventType


class MemoryExtractor:
    """记忆提取器。

    从会话事件中提取关键信息，生成候选记忆。
    """

    # 关键词模式
    PATTERNS = {
        "architecture_decision": [
            r"(?:决定|选择|使用|采用|decided?|chose|using)\s+(.+?)(?:\s+作为|\s+for|\s+as)",
            r"(?:架构|architecture|技术栈|tech stack)[:：]\s*(.+)",
        ],
        "coding_convention": [
            r"(?:规范|convention|规则|rule|标准|standard)[:：]\s*(.+)",
            r"(?:必须|应该|should|must|不要|don't)\s+(.+)",
        ],
        "bug_solution": [
            r"(?:问题|bug|错误|error|修复|fix|解决|solve)[:：]\s*(.+)",
            r"(?:原因是|原因是|because|due to)\s+(.+)",
        ],
        "failed_attempt": [
            r"(?:失败|failed|不行|doesn't work|无法)\s+(.+)",
            r"(?:尝试|tried)\s+(.+?)(?:\s+但|\s+but|\s+失败)",
        ],
        "task_state": [
            r"(?:任务|task|目标|goal|计划|plan)[:：]\s*(.+)",
            r"(?:完成|完成|done|finished|completed)\s+(.+)",
            r"(?:进行中|in progress|working on)\s+(.+)",
        ],
        "environment_constraint": [
            r"(?:环境|environment|版本|version|依赖|dependency)[:：]\s*(.+)",
            r"(?:需要|requires|依赖|depends on)\s+(.+)",
        ],
    }

    def extract_memories(
        self,
        events: list[dict[str, Any]],
        workspace_id: str,
    ) -> list[dict[str, Any]]:
        """从事件列表中提取记忆。"""
        memories = []

        # 合并所有用户和助手消息
        conversation_text = self._build_conversation_text(events)

        # 提取各类记忆
        for memory_type, patterns in self.PATTERNS.items():
            extracted = self._extract_by_type(
                conversation_text, memory_type, patterns
            )
            memories.extend(extracted)

        # 去重和评分
        memories = self._deduplicate(memories)
        memories = self._score_memories(memories)

        # 添加元数据
        for memory in memories:
            memory["id"] = str(uuid.uuid4())
            memory["workspace_id"] = workspace_id
            memory["status"] = "candidate"
            memory["valid_from"] = datetime.now(UTC).isoformat()
            memory["created_at"] = datetime.now(UTC).isoformat()
            memory["updated_at"] = datetime.now(UTC).isoformat()

        return memories

    def _build_conversation_text(self, events: list[dict[str, Any]]) -> str:
        """构建对话文本。"""
        lines = []
        for event in events:
            event_type = event.get("event_type", "")
            content = event.get("content", "")

            if not content:
                continue

            if event_type == EventType.USER_PROMPT:
                lines.append(f"用户: {content}")
            elif event_type == EventType.ASSISTANT_MESSAGE:
                lines.append(f"助手: {content}")

        return "\n".join(lines)

    def _extract_by_type(
        self,
        text: str,
        memory_type: str,
        patterns: list[str],
    ) -> list[dict[str, Any]]:
        """按类型提取记忆。"""
        results = []

        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                content = match.group(1).strip()
                if len(content) > 10:  # 过滤太短的匹配
                    results.append({
                        "memory_type": memory_type,
                        "subject": self._generate_subject(memory_type, content),
                        "content": content,
                        "confidence": 0.7,
                        "importance": self._calculate_importance(memory_type),
                    })

        return results

    def _generate_subject(self, memory_type: str, content: str) -> str:
        """生成记忆主题。"""
        # 截取前 50 个字符作为主题
        subject = content[:50].strip()
        if len(content) > 50:
            subject += "..."

        type_prefixes = {
            "architecture_decision": "架构决策",
            "coding_convention": "编码规范",
            "bug_solution": "问题解决",
            "failed_attempt": "失败尝试",
            "task_state": "任务状态",
            "environment_constraint": "环境约束",
        }

        prefix = type_prefixes.get(memory_type, "记忆")
        return f"{prefix}: {subject}"

    def _calculate_importance(self, memory_type: str) -> float:
        """计算重要性分数。"""
        importance_map = {
            "architecture_decision": 0.9,
            "coding_convention": 0.7,
            "bug_solution": 0.8,
            "failed_attempt": 0.6,
            "task_state": 0.8,
            "environment_constraint": 0.7,
        }
        return importance_map.get(memory_type, 0.5)

    def _deduplicate(
        self, memories: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """去重。"""
        seen = set()
        unique = []

        for memory in memories:
            # 使用内容的前 100 个字符作为去重键
            key = memory["content"][:100].lower()
            if key not in seen:
                seen.add(key)
                unique.append(memory)

        return unique

    def _score_memories(
        self, memories: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """评分和排序。"""
        for memory in memories:
            # 基础分数
            score = memory.get("confidence", 0.5) * memory.get("importance", 0.5)

            # 内容长度加分
            content_len = len(memory.get("content", ""))
            if content_len > 100:
                score += 0.1
            if content_len > 200:
                score += 0.1

            memory["confidence"] = min(score, 1.0)

        # 按分数排序
        memories.sort(key=lambda m: m.get("confidence", 0), reverse=True)

        return memories


class SessionSummarizer:
    """会话摘要生成器。"""

    def generate_summary(self, events: list[dict[str, Any]]) -> str:
        """生成会话摘要。"""
        if not events:
            return "空会话"

        # 统计信息
        user_messages = sum(
            1 for e in events
            if e.get("event_type") == EventType.USER_PROMPT
        )
        assistant_messages = sum(
            1 for e in events
            if e.get("event_type") == EventType.ASSISTANT_MESSAGE
        )
        tool_calls = sum(
            1 for e in events
            if e.get("event_type", "").startswith("tool.")
        )

        # 提取主要话题
        topics = self._extract_topics(events)
        topic_str = "、".join(topics[:3]) if topics else "未知话题"

        return (
            f"会话包含 {user_messages} 条用户消息、"
            f"{assistant_messages} 条助手回复、"
            f"{tool_calls} 次工具调用。"
            f"主要话题: {topic_str}"
        )

    def _extract_topics(self, events: list[dict[str, Any]]) -> list[str]:
        """提取主要话题。"""
        # 简单实现：提取用户消息中的关键词
        topics = []
        for event in events:
            if event.get("event_type") == EventType.USER_PROMPT:
                content = event.get("content", "")
                # 提取可能的话题
                words = content.split()[:5]
                if words:
                    topics.append(" ".join(words))

        # 去重并返回前几个
        return list(dict.fromkeys(topics))[:5]
