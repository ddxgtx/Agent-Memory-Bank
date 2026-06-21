"""Agent 会话读取器。

提供统一接口读取不同 AI Agent 的会话数据。
"""

import json
import uuid
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class AgentSessionReader(ABC):
    """Agent 会话读取器基类。"""

    @property
    @abstractmethod
    def agent_type(self) -> str:
        """Agent 类型标识。"""
        ...

    @property
    @abstractmethod
    def session_dirs(self) -> list[str]:
        """会话文件目录列表。"""
        ...

    @property
    @abstractmethod
    def file_patterns(self) -> list[str]:
        """文件匹配模式。"""
        ...

    @abstractmethod
    def parse_session_file(self, file_path: str) -> list[dict[str, Any]]:
        """解析会话文件。"""
        ...

    def find_session_files(self) -> list[Path]:
        """查找所有会话文件。"""
        files: list[Path] = []
        for dir_path in self.session_dirs:
            path = Path(dir_path).expanduser()
            if path.exists():
                for pattern in self.file_patterns:
                    files.extend(path.glob(pattern))
        return sorted(files, key=lambda f: f.stat().st_mtime, reverse=True)

    def read_latest_sessions(self, limit: int = 10) -> list[dict[str, Any]]:
        """读取最新会话。"""
        sessions = []
        files = self.find_session_files()

        for file_path in files[:limit]:
            try:
                events = self.parse_session_file(str(file_path))
                if events:
                    sessions.append({
                        "file": str(file_path),
                        "events": events,
                        "count": len(events),
                    })
            except Exception as e:
                print(f"读取会话文件失败 {file_path}: {e}")

        return sessions


class ClaudeCodeReader(AgentSessionReader):
    """Claude Code 会话读取器。

    Claude Code JSONL 格式:
    {"type":"user","message":{"role":"user","content":"..."},...}
    {"type":"assistant","message":{"role":"assistant","content":"..."},...}
    """

    @property
    def agent_type(self) -> str:
        return "claude-code"

    @property
    def session_dirs(self) -> list[str]:
        return [
            "~/.claude/projects",
        ]

    @property
    def file_patterns(self) -> list[str]:
        return ["**/*.jsonl"]

    def parse_session_file(self, file_path: str) -> list[dict[str, Any]]:
        """解析 Claude Code JSONL 会话文件。"""
        path = Path(file_path)
        events: list[dict[str, Any]] = []
        session_id = path.stem  # 使用文件名作为 session_id

        with open(path, encoding="utf-8") as f:
            for i, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    event = self._convert_claude_event(data, session_id, i)
                    if event:
                        events.append(event)
                except json.JSONDecodeError:
                    continue

        return events

    def _convert_claude_event(self, data: dict[str, Any], session_id: str, index: int) -> dict[str, Any] | None:
        """转换 Claude Code 事件格式。"""
        event_type_str = data.get("type", "")

        # 跳过非对话事件
        if event_type_str == "queue-operation":
            return None

        # 从 message 字段提取内容
        message = data.get("message", {})
        content = ""
        role = event_type_str

        if isinstance(message, dict):
            content = message.get("content", "")
            role = message.get("role", event_type_str)
        elif isinstance(message, str):
            content = message

        # 处理 content 为列表的情况
        if isinstance(content, list):
            parts = []
            for item in content:
                if isinstance(item, dict):
                    parts.append(item.get("text", ""))
                elif isinstance(item, str):
                    parts.append(item)
            content = " ".join(parts)

        if not content:
            return None

        # 解析时间戳
        timestamp = data.get("timestamp", "")
        if timestamp:
            try:
                occurred_at = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            except ValueError:
                occurred_at = datetime.now(UTC)
        else:
            occurred_at = datetime.now(UTC)

        return {
            "id": str(uuid.uuid4()),
            "session_id": session_id,
            "agent_type": self.agent_type,
            "event_type": self._map_claude_type(role),
            "content": str(content),
            "occurred_at": occurred_at.isoformat(),
            "idempotency_key": f"{session_id}:{index}",
            "file_path": data.get("cwd", ""),
        }

    def _map_claude_type(self, role: str) -> str:
        """映射 Claude 事件类型。"""
        role_lower = str(role).lower()
        if role_lower in ("user", "human"):
            return "user.prompt"
        if role_lower in ("assistant", "ai"):
            return "assistant.message"
        if role_lower == "tool_use":
            return "tool.started"
        if role_lower == "tool_result":
            return "tool.completed"
        return "assistant.message"


class OpenCodeReader(AgentSessionReader):
    """OpenCode 会话读取器。

    注意: OpenCode 目前没有本地会话文件存储。
    此读取器为未来扩展预留。
    """

    @property
    def agent_type(self) -> str:
        return "opencode"

    @property
    def session_dirs(self) -> list[str]:
        return []

    @property
    def file_patterns(self) -> list[str]:
        return ["**/*.json", "**/*.jsonl"]

    def parse_session_file(self, file_path: str) -> list[dict[str, Any]]:
        """解析 OpenCode 会话文件。"""
        path = Path(file_path)
        events: list[dict[str, Any]] = []
        session_id = path.stem

        with open(path, encoding="utf-8") as f:
            data = json.load(f)

        messages = data.get("messages") or data.get("turns") or []
        for i, msg in enumerate(messages):
            if isinstance(msg, dict):
                content = msg.get("content") or msg.get("text") or ""
                role = msg.get("role") or msg.get("sender") or "unknown"

                if content:
                    events.append({
                        "id": str(uuid.uuid4()),
                        "session_id": session_id,
                        "agent_type": self.agent_type,
                        "event_type": self._map_type(role),
                        "content": str(content),
                        "occurred_at": datetime.now(UTC).isoformat(),
                        "idempotency_key": f"{session_id}:{i}",
                    })

        return events

    def _map_type(self, role: str) -> str:
        role_lower = str(role).lower()
        if role_lower in ("user", "human"):
            return "user.prompt"
        if role_lower in ("assistant", "ai"):
            return "assistant.message"
        return "assistant.message"


class GeminiCLIReader(AgentSessionReader):
    """Gemini CLI 会话读取器。"""

    @property
    def agent_type(self) -> str:
        return "gemini-cli"

    @property
    def session_dirs(self) -> list[str]:
        return [
            "~/.gemini/tmp",
        ]

    @property
    def file_patterns(self) -> list[str]:
        return ["**/chats/*.json"]

    def parse_session_file(self, file_path: str) -> list[dict[str, Any]]:
        """解析 Gemini CLI 会话文件。"""
        path = Path(file_path)
        events: list[dict[str, Any]] = []
        session_id = path.stem

        with open(path, encoding="utf-8") as f:
            data = json.load(f)

        messages = data.get("messages") or data.get("conversation") or []
        for i, msg in enumerate(messages):
            if isinstance(msg, dict):
                content = msg.get("content") or msg.get("text") or ""
                role = msg.get("role") or "unknown"

                if content:
                    events.append({
                        "id": str(uuid.uuid4()),
                        "session_id": session_id,
                        "agent_type": self.agent_type,
                        "event_type": self._map_type(role),
                        "content": str(content),
                        "occurred_at": datetime.now(UTC).isoformat(),
                        "idempotency_key": f"{session_id}:{i}",
                    })

        return events

    def _map_type(self, role: str) -> str:
        role_lower = str(role).lower()
        if role_lower in ("user", "human"):
            return "user.prompt"
        if role_lower in ("model", "assistant"):
            return "assistant.message"
        return "assistant.message"


class CodexReader(AgentSessionReader):
    """Codex 会话读取器。

    Codex JSONL 格式:
    {"type":"session_meta","payload":{...}}
    {"type":"response_item","payload":{"type":"message","role":"user","content":[{"type":"input_text","text":"..."}]}}
    """

    @property
    def agent_type(self) -> str:
        return "codex"

    @property
    def session_dirs(self) -> list[str]:
        return [
            "~/.codex/sessions",
        ]

    @property
    def file_patterns(self) -> list[str]:
        return ["**/rollout-*.jsonl"]

    def parse_session_file(self, file_path: str) -> list[dict[str, Any]]:
        """解析 Codex JSONL 会话文件。"""
        path = Path(file_path)
        events: list[dict[str, Any]] = []
        session_id = path.stem.replace("rollout-", "")

        with open(path, encoding="utf-8") as f:
            for i, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    event = self._convert_codex_event(data, session_id, i)
                    if event:
                        events.append(event)
                except json.JSONDecodeError:
                    continue

        return events

    def _convert_codex_event(self, data: dict[str, Any], session_id: str, index: int) -> dict[str, Any] | None:
        """转换 Codex 事件格式。"""
        event_type = data.get("type", "")

        # 跳过非对话事件
        if event_type == "session_meta":
            return None

        payload = data.get("payload", {})
        content = ""
        role = "unknown"

        if event_type == "response_item":
            msg_type = payload.get("type", "")
            if msg_type == "message":
                role = payload.get("role", "unknown")
                content_list = payload.get("content", [])
                parts = []
                for item in content_list:
                    if (isinstance(item, dict) and item.get("type") == "input_text") or (isinstance(item, dict) and item.get("type") == "output_text"):
                        parts.append(item.get("text", ""))
                content = " ".join(parts)
        elif event_type in ("user", "assistant"):
            content = payload.get("content", "")
            role = event_type

        if not content:
            return None

        timestamp = data.get("timestamp", "")
        if timestamp:
            try:
                occurred_at = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            except ValueError:
                occurred_at = datetime.now(UTC)
        else:
            occurred_at = datetime.now(UTC)

        return {
            "id": str(uuid.uuid4()),
            "session_id": session_id,
            "agent_type": self.agent_type,
            "event_type": self._map_type(role),
            "content": str(content),
            "occurred_at": occurred_at.isoformat(),
            "idempotency_key": f"{session_id}:{index}",
        }

    def _map_type(self, role: str) -> str:
        role_lower = str(role).lower()
        if role_lower in ("user", "human"):
            return "user.prompt"
        if role_lower in ("assistant", "ai"):
            return "assistant.message"
        return "assistant.message"


# Agent 读取器注册表
AGENT_READERS: dict[str, type[AgentSessionReader]] = {
    "claude-code": ClaudeCodeReader,
    "opencode": OpenCodeReader,
    "gemini-cli": GeminiCLIReader,
    "codex": CodexReader,
}


def get_agent_reader(agent_type: str) -> AgentSessionReader | None:
    """获取 Agent 读取器实例。"""
    reader_class = AGENT_READERS.get(agent_type)
    if reader_class:
        return reader_class()
    return None


def get_all_readers() -> list[AgentSessionReader]:
    """获取所有 Agent 读取器。"""
    return [reader_class() for reader_class in AGENT_READERS.values()]


def scan_all_agents() -> dict[str, list[dict[str, Any]]]:
    """扫描所有 Agent 的会话。"""
    results = {}
    for reader in get_all_readers():
        sessions = reader.read_latest_sessions(limit=5)
        if sessions:
            results[reader.agent_type] = sessions
    return results
