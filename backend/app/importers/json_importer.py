"""JSON 会话导入器。"""

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

from app.schemas.events import AgentAdapter, AgentEventData, EventType, ImportResult


class JsonImporter(AgentAdapter):
    """JSON 会话文件导入器。

    支持多种 JSON 格式：
    - OpenAI 格式 (messages 数组)
    - Claude 格式 (conversation 数组)
    - 通用格式 (包含 role/content 的数组)
    """

    @property
    def agent_type(self) -> str:
        return "json-import"

    def detect_format(self, file_path: str) -> bool:
        """检测是否为支持的 JSON 格式。"""
        try:
            path = Path(file_path)
            if path.suffix.lower() != ".json":
                return False
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            return isinstance(data, (list, dict))
        except (json.JSONDecodeError, OSError):
            return False

    async def import_file(
        self,
        file_path: str,
        workspace_id: str,
    ) -> ImportResult:
        """导入 JSON 会话文件。"""
        path = Path(file_path)
        if not path.exists():
            return ImportResult(errors=[f"文件不存在: {file_path}"])

        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            return ImportResult(errors=[f"JSON 解析错误: {e}"])

        events = []
        session_id = str(uuid.uuid4())

        # 检测格式并解析
        if isinstance(data, list):
            events = self._parse_message_array(data, session_id, workspace_id)
        elif isinstance(data, dict):
            events = self._parse_conversation_object(data, session_id, workspace_id)

        return ImportResult(
            total_records=len(events),
            imported_events=len(events),
            session_id=session_id,
        )

    async def import_directory(
        self,
        dir_path: str,
        workspace_id: str,
    ) -> ImportResult:
        """导入目录中的所有 JSON 文件。"""
        path = Path(dir_path)
        if not path.is_dir():
            return ImportResult(errors=[f"目录不存在: {dir_path}"])

        total_imported = 0
        total_errors = []
        session_id = ""

        for json_file in path.glob("**/*.json"):
            if self.detect_format(str(json_file)):
                result = await self.import_file(str(json_file), workspace_id)
                total_imported += result.imported_events
                total_errors.extend(result.errors)
                if result.session_id:
                    session_id = result.session_id

        return ImportResult(
            imported_events=total_imported,
            errors=total_errors,
            session_id=session_id,
        )

    def _parse_message_array(
        self,
        messages: list[dict[str, object]],
        session_id: str,
        workspace_id: str,
    ) -> list[AgentEventData]:
        """解析消息数组。"""
        events = []
        for i, msg in enumerate(messages):
            if not isinstance(msg, dict):
                continue

            role = str(msg.get("role", ""))
            content = msg.get("content", "")

            if isinstance(content, list):
                # 处理多模态内容
                content = " ".join(
                    str(item.get("text", "")) for item in content if isinstance(item, dict)
                )

            if not content:
                continue

            event_type = self._map_role_to_event_type(role)
            events.append(AgentEventData(
                id=str(uuid.uuid4()),
                session_id=session_id,
                workspace_id=workspace_id,
                agent_type=self.agent_type,
                event_type=event_type,
                content=str(content),
                occurred_at=datetime.now(UTC),
                idempotency_key=f"{session_id}:{i}",
                metadata={"role": role, "index": i},
            ))

        return events

    def _parse_conversation_object(
        self,
        data: dict[str, object],
        session_id: str,
        workspace_id: str,
    ) -> list[AgentEventData]:
        """解析对话对象。"""
        # 尝试不同的字段名
        messages = (
            data.get("messages")
            or data.get("conversation")
            or data.get("turns")
            or data.get("history")
            or []
        )

        if isinstance(messages, list):
            return self._parse_message_array(messages, session_id, workspace_id)

        return []

    def _map_role_to_event_type(self, role: str) -> EventType:
        """将消息角色映射到事件类型。"""
        role_lower = role.lower()
        if role_lower in ("user", "human"):
            return EventType.USER_PROMPT
        if role_lower in ("assistant", "ai", "bot") or role_lower == "system":
            return EventType.ASSISTANT_MESSAGE
        return EventType.ASSISTANT_MESSAGE
