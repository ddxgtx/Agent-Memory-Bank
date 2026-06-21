"""JSONL 会话导入器。"""

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

from app.schemas.events import AgentAdapter, AgentEventData, EventType, ImportResult


class JsonlImporter(AgentAdapter):
    """JSONL (JSON Lines) 会话文件导入器。

    每行一个 JSON 对象，支持：
    - OpenAI JSONL 格式
    - 自定义 JSONL 格式
    - 日志格式
    """

    @property
    def agent_type(self) -> str:
        return "jsonl-import"

    def detect_format(self, file_path: str) -> bool:
        """检测是否为 JSONL 格式。"""
        try:
            path = Path(file_path)
            if path.suffix.lower() not in (".jsonl", ".jsonlines", ".ndjson"):
                return False
            with open(path, encoding="utf-8") as f:
                first_line = f.readline().strip()
                if not first_line:
                    return False
                json.loads(first_line)
                return True
        except (json.JSONDecodeError, OSError):
            return False

    async def import_file(
        self,
        file_path: str,
        workspace_id: str,
    ) -> ImportResult:
        """导入 JSONL 会话文件。"""
        path = Path(file_path)
        if not path.exists():
            return ImportResult(errors=[f"文件不存在: {file_path}"])

        events = []
        errors = []
        session_id = str(uuid.uuid4())
        line_number = 0

        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    line_number += 1
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        data = json.loads(line)
                        event = self._parse_line(data, session_id, workspace_id, line_number)
                        if event:
                            events.append(event)
                    except json.JSONDecodeError as e:
                        errors.append(f"第 {line_number} 行 JSON 解析错误: {e}")
        except OSError as e:
            return ImportResult(errors=[f"读取文件错误: {e}"])

        return ImportResult(
            total_records=line_number,
            imported_events=len(events),
            skipped_records=line_number - len(events),
            errors=errors,
            session_id=session_id,
        )

    async def import_directory(
        self,
        dir_path: str,
        workspace_id: str,
    ) -> ImportResult:
        """导入目录中的所有 JSONL 文件。"""
        path = Path(dir_path)
        if not path.is_dir():
            return ImportResult(errors=[f"目录不存在: {dir_path}"])

        total_imported = 0
        total_errors = []
        session_id = ""

        for jsonl_file in path.glob("**/*"):
            if jsonl_file.is_file() and self.detect_format(str(jsonl_file)):
                result = await self.import_file(str(jsonl_file), workspace_id)
                total_imported += result.imported_events
                total_errors.extend(result.errors)
                if result.session_id:
                    session_id = result.session_id

        return ImportResult(
            imported_events=total_imported,
            errors=total_errors,
            session_id=session_id,
        )

    def _parse_line(
        self,
        data: dict[str, object],
        session_id: str,
        workspace_id: str,
        line_number: int,
    ) -> AgentEventData | None:
        """解析单行 JSON 数据。"""
        if not isinstance(data, dict):
            return None

        # 尝试提取消息内容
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

        if not content:
            return None

        # 提取角色
        role = str(data.get("role") or data.get("type") or data.get("sender") or "unknown")

        # 映射事件类型
        event_type = self._map_role_to_event_type(role)

        # 提取时间戳
        timestamp = data.get("timestamp") or data.get("created_at") or data.get("time")
        if isinstance(timestamp, (int, float)):
            occurred_at = datetime.fromtimestamp(timestamp, tz=UTC)
        elif isinstance(timestamp, str):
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
            content=str(content),
            occurred_at=occurred_at,
            idempotency_key=f"{session_id}:{line_number}",
            metadata={"role": role, "line": line_number},
        )

    def _map_role_to_event_type(self, role: str) -> EventType:
        """将消息角色映射到事件类型。"""
        role_lower = role.lower()
        if role_lower in ("user", "human"):
            return EventType.USER_PROMPT
        if role_lower in ("assistant", "ai", "bot"):
            return EventType.ASSISTANT_MESSAGE
        return EventType.ASSISTANT_MESSAGE
