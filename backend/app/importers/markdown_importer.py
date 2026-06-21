"""Markdown 会话导入器。"""

import re
import uuid
from datetime import UTC, datetime
from pathlib import Path

from app.schemas.events import AgentAdapter, AgentEventData, EventType, ImportResult


class MarkdownImporter(AgentAdapter):
    """Markdown 会话文件导入器。

    支持多种 Markdown 对话格式：
    - Claude/ChatGPT 导出格式
    - 通用 Markdown 对话格式
    - 带角色标记的格式
    """

    # 匹配角色标记的正则表达式
    ROLE_PATTERNS = [
        re.compile(r"^#+\s*(User|Human|Assistant|AI|Bot|System)\s*[:：]", re.IGNORECASE),
        re.compile(r"^\*\*(User|Human|Assistant|AI|Bot|System)\*\*\s*[:：]", re.IGNORECASE),
        re.compile(r"^>\s*(User|Human|Assistant|AI|Bot|System)\s*[:：]", re.IGNORECASE),
        re.compile(r"^\[(User|Human|Assistant|AI|Bot|System)\]\s*", re.IGNORECASE),
    ]

    @property
    def agent_type(self) -> str:
        return "markdown-import"

    def detect_format(self, file_path: str) -> bool:
        """检测是否为支持的 Markdown 格式。"""
        try:
            path = Path(file_path)
            if path.suffix.lower() not in (".md", ".markdown", ".txt"):
                return False
            with open(path, encoding="utf-8") as f:
                content = f.read(1000)  # 只读取前 1000 字符
            # 检查是否包含对话标记
            return any(pattern.search(content) for pattern in self.ROLE_PATTERNS)
        except OSError:
            return False

    async def import_file(
        self,
        file_path: str,
        workspace_id: str,
    ) -> ImportResult:
        """导入 Markdown 会话文件。"""
        path = Path(file_path)
        if not path.exists():
            return ImportResult(errors=[f"文件不存在: {file_path}"])

        try:
            with open(path, encoding="utf-8") as f:
                content = f.read()
        except OSError as e:
            return ImportResult(errors=[f"读取文件错误: {e}"])

        events = []
        session_id = str(uuid.uuid4())

        # 解析对话块
        blocks = self._parse_conversation_blocks(content)

        for i, block in enumerate(blocks):
            if not block["content"].strip():
                continue

            event_type = self._map_role_to_event_type(block["role"])
            events.append(AgentEventData(
                id=str(uuid.uuid4()),
                session_id=session_id,
                workspace_id=workspace_id,
                agent_type=self.agent_type,
                event_type=event_type,
                content=block["content"].strip(),
                occurred_at=datetime.now(UTC),
                idempotency_key=f"{session_id}:{i}",
                metadata={"role": block["role"], "index": i},
            ))

        return ImportResult(
            total_records=len(blocks),
            imported_events=len(events),
            session_id=session_id,
        )

    async def import_directory(
        self,
        dir_path: str,
        workspace_id: str,
    ) -> ImportResult:
        """导入目录中的所有 Markdown 文件。"""
        path = Path(dir_path)
        if not path.is_dir():
            return ImportResult(errors=[f"目录不存在: {dir_path}"])

        total_imported = 0
        total_errors = []
        session_id = ""

        for md_file in path.glob("**/*"):
            if md_file.is_file() and self.detect_format(str(md_file)):
                result = await self.import_file(str(md_file), workspace_id)
                total_imported += result.imported_events
                total_errors.extend(result.errors)
                if result.session_id:
                    session_id = result.session_id

        return ImportResult(
            imported_events=total_imported,
            errors=total_errors,
            session_id=session_id,
        )

    def _parse_conversation_blocks(self, content: str) -> list[dict[str, str]]:
        """解析对话块。"""
        blocks: list[dict[str, str]] = []
        current_role = "unknown"
        current_content: list[str] = []

        for line in content.split("\n"):
            # 检查是否是新的角色标记
            role_match = None
            for pattern in self.ROLE_PATTERNS:
                match = pattern.match(line)
                if match:
                    role_match = match
                    break

            if role_match:
                # 保存之前的内容
                if current_content:
                    blocks.append({
                        "role": current_role,
                        "content": "\n".join(current_content),
                    })

                # 开始新的角色
                current_role = role_match.group(1)
                # 提取标记后的内容
                remaining = line[role_match.end():].strip()
                if remaining:
                    current_content.append(remaining)
            else:
                current_content.append(line)

        # 保存最后的内容
        if current_content:
            blocks.append({
                "role": current_role,
                "content": "\n".join(current_content),
            })

        return blocks

    def _map_role_to_event_type(self, role: str) -> EventType:
        """将消息角色映射到事件类型。"""
        role_lower = role.lower()
        if role_lower in ("user", "human"):
            return EventType.USER_PROMPT
        if role_lower in ("assistant", "ai", "bot"):
            return EventType.ASSISTANT_MESSAGE
        return EventType.ASSISTANT_MESSAGE
