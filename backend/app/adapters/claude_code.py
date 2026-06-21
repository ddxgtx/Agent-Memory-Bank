"""Claude Code 适配器。

通过 Claude Code Hook 采集会话事件。
"""

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

from app.schemas.events import AgentAdapter, AgentEventData, EventType, ImportResult


class ClaudeCodeAdapter(AgentAdapter):
    """Claude Code 适配器。

    支持：
    - Claude Code Hook 事件采集
    - Transcript 文件导入
    - 实时事件监听
    """

    @property
    def agent_type(self) -> str:
        return "claude-code"

    def detect_format(self, file_path: str) -> bool:
        """检测是否为 Claude Code 格式。"""
        try:
            path = Path(file_path)
            if path.suffix.lower() == ".jsonl":
                # 检查是否为 Claude transcript 格式
                with open(path, encoding="utf-8") as f:
                    first_line = f.readline().strip()
                    if first_line:
                        data = json.loads(first_line)
                        # Claude transcript 包含 type 和 timestamp 字段
                        return "type" in data and "timestamp" in data
            elif path.suffix.lower() == ".json":
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                    # Claude 导出格式
                    return "messages" in data or "conversation" in data
            return False
        except (json.JSONDecodeError, OSError):
            return False

    async def import_file(
        self,
        file_path: str,
        workspace_id: str,
    ) -> ImportResult:
        """导入 Claude Code 会话文件。"""
        path = Path(file_path)
        if not path.exists():
            return ImportResult(errors=[f"文件不存在: {file_path}"])

        try:
            if path.suffix.lower() == ".jsonl":
                return await self._import_transcript(path, workspace_id)
            if path.suffix.lower() == ".json":
                return await self._import_json(path, workspace_id)
            return ImportResult(errors=[f"不支持的文件格式: {path.suffix}"])
        except Exception as e:
            return ImportResult(errors=[f"导入失败: {e!s}"])

    async def import_directory(
        self,
        dir_path: str,
        workspace_id: str,
    ) -> ImportResult:
        """导入目录中的所有 Claude Code 文件。"""
        path = Path(dir_path)
        if not path.is_dir():
            return ImportResult(errors=[f"目录不存在: {dir_path}"])

        total_imported = 0
        total_errors = []
        session_id = ""

        # 查找 Claude transcript 文件
        for file_path in path.glob("**/*"):
            if file_path.is_file() and self.detect_format(str(file_path)):
                result = await self.import_file(str(file_path), workspace_id)
                total_imported += result.imported_events
                total_errors.extend(result.errors)
                if result.session_id:
                    session_id = result.session_id

        return ImportResult(
            imported_events=total_imported,
            errors=total_errors,
            session_id=session_id,
        )

    async def _import_transcript(
        self, path: Path, workspace_id: str
    ) -> ImportResult:
        """导入 Claude transcript JSONL 文件。"""
        events = []
        errors = []
        session_id = str(uuid.uuid4())
        line_number = 0

        with open(path, encoding="utf-8") as f:
            for line in f:
                line_number += 1
                line = line.strip()
                if not line:
                    continue

                try:
                    data = json.loads(line)
                    event = self._parse_transcript_line(
                        data, session_id, workspace_id, line_number
                    )
                    if event:
                        events.append(event)
                except json.JSONDecodeError as e:
                    errors.append(f"第 {line_number} 行解析错误: {e}")

        return ImportResult(
            total_records=line_number,
            imported_events=len(events),
            skipped_records=line_number - len(events),
            errors=errors,
            session_id=session_id,
        )

    async def _import_json(
        self, path: Path, workspace_id: str
    ) -> ImportResult:
        """导入 Claude JSON 文件。"""
        with open(path, encoding="utf-8") as f:
            data = json.load(f)

        events = []
        session_id = str(uuid.uuid4())

        # 解析消息数组
        messages = data.get("messages") or data.get("conversation") or []
        for i, msg in enumerate(messages):
            if not isinstance(msg, dict):
                continue

            role = msg.get("role", "")
            content = msg.get("content", "")

            if isinstance(content, list):
                content = " ".join(
                    item.get("text", "") for item in content if isinstance(item, dict)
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

        return ImportResult(
            total_records=len(messages),
            imported_events=len(events),
            session_id=session_id,
        )

    def _parse_transcript_line(
        self,
        data: dict[str, object],
        session_id: str,
        workspace_id: str,
        line_number: int,
    ) -> AgentEventData | None:
        """解析 Claude transcript 行。"""
        event_type_str = data.get("type", "")
        timestamp = data.get("timestamp", "")

        # 映射事件类型
        event_type = self._map_claude_event_type(str(event_type_str), dict(data))

        # 提取内容
        content = self._extract_content(data)
        if not content:
            return None

        # 解析时间戳
        if isinstance(timestamp, str):
            try:
                occurred_at = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            except ValueError:
                occurred_at = datetime.now(UTC)
        else:
            occurred_at = datetime.now(UTC)

        return AgentEventData(
            id=str(uuid.uuid4()),
            session_id=session_id,
            workspace_id=workspace_id,
            agent_type=self.agent_type,
            event_type=event_type,
            content=content,
            tool_name=str(data.get("tool", "")),
            command=str(data.get("command", "")),
            file_paths=[str(p) for p in (data.get("file_paths") or []) if isinstance(p, str)],  # type: ignore[attr-defined]
            occurred_at=occurred_at,
            idempotency_key=f"{session_id}:{line_number}",
            metadata=dict(data),
        )

    def _map_claude_event_type(
        self, event_type: str, data: dict[str, object]
    ) -> EventType:
        """映射 Claude 事件类型。"""
        type_map = {
            "user": EventType.USER_PROMPT,
            "assistant": EventType.ASSISTANT_MESSAGE,
            "tool_use": EventType.TOOL_STARTED,
            "tool_result": EventType.TOOL_COMPLETED,
            "file_read": EventType.FILE_READ,
            "file_write": EventType.FILE_CREATED,
            "command": EventType.COMMAND_EXECUTED,
            "error": EventType.AGENT_ERROR,
        }
        return type_map.get(event_type, EventType.ASSISTANT_MESSAGE)

    def _extract_content(self, data: dict[str, object]) -> str:
        """提取事件内容。"""
        # 尝试不同的字段
        content = (
            data.get("content")
            or data.get("text")
            or data.get("message")
            or data.get("value")
            or ""
        )

        if isinstance(content, list):
            content = " ".join(
                item.get("text", "") for item in content if isinstance(item, dict)
            )

        return str(content).strip()

    def _map_role_to_event_type(self, role: str) -> EventType:
        """映射消息角色到事件类型。"""
        role_lower = role.lower()
        if role_lower in ("user", "human"):
            return EventType.USER_PROMPT
        if role_lower in ("assistant", "ai"):
            return EventType.ASSISTANT_MESSAGE
        return EventType.ASSISTANT_MESSAGE
