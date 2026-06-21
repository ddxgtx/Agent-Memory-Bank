"""会话监控服务。

监控 AI Agent 的会话文件目录，自动导入新会话。
"""

import asyncio
import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.database import get_session
from app.models import AgentEvent, MemoryItem
from app.services.extraction import MemoryExtractor
from app.services.privacy import PrivacyFilter


class SessionFileHandler:
    """会话文件事件处理器。"""

    def __init__(self, agent_type: str, workspace_id: str) -> None:
        self.agent_type = agent_type
        self.workspace_id = workspace_id
        self.memory_extractor = MemoryExtractor()
        self.privacy_filter = PrivacyFilter()
        self._processing: set[str] = set()

    async def process_file(self, file_path: str) -> None:
        """处理会话文件。"""
        # 避免重复处理
        if file_path in self._processing:
            return
        self._processing.add(file_path)

        try:
            path = Path(file_path)
            if not path.exists():
                return

            # 检测文件格式
            if not self._is_session_file(path):
                return

            # 读取并解析文件
            events = await self._parse_session_file(path)
            if not events:
                return

            # 保存到数据库
            await self._save_events(events)

            # 提取记忆
            memories = self.memory_extractor.extract_memories(
                list(events), self.workspace_id
            )

            # 过滤敏感信息
            memories = [self.privacy_filter.filter_memory(m) for m in memories]

            # 保存记忆
            await self._save_memories(memories)

        except Exception as e:
            print(f"处理会话文件失败 {file_path}: {e}")
        finally:
            self._processing.discard(file_path)

    def _is_session_file(self, path: Path) -> bool:
        """检查是否为会话文件。"""
        suffix = path.suffix.lower()
        name = path.name.lower()

        # Claude Code 会话文件
        if suffix == ".jsonl" and "claude" in name:
            return True
        if suffix == ".json" and "conversation" in name:
            return True

        # OpenCode 会话文件
        if suffix == ".json" and "opencode" in name:
            return True

        # Gemini CLI 会话文件
        if suffix == ".json" and "gemini" in name:
            return True

        # Codex 会话文件
        if suffix == ".json" and "codex" in name:
            return True

        # 通用会话文件
        return suffix in (".json", ".jsonl", ".md") and "session" in name

    async def _parse_session_file(self, path: Path) -> list[dict[str, Any]]:
        """解析会话文件。"""
        events: list[dict[str, Any]] = []
        session_id = str(uuid.uuid4())

        try:
            if path.suffix == ".jsonl":
                events = await self._parse_jsonl(path, session_id)
            elif path.suffix == ".json":
                events = await self._parse_json(path, session_id)
            elif path.suffix == ".md":
                events = await self._parse_markdown(path, session_id)
        except Exception as e:
            print(f"解析会话文件失败 {path}: {e}")

        return events

    async def _parse_jsonl(self, path: Path, session_id: str) -> list[dict[str, Any]]:
        """解析 JSONL 文件。"""
        events: list[dict[str, Any]] = []
        line_number = 0

        with open(path, encoding="utf-8") as f:
            for line in f:
                line_number += 1
                line = line.strip()
                if not line:
                    continue

                try:
                    data = json.loads(line)
                    event = self._convert_to_event(data, session_id, line_number)
                    if event:
                        events.append(event)
                except json.JSONDecodeError:
                    continue

        return events

    async def _parse_json(self, path: Path, session_id: str) -> list[dict[str, Any]]:
        """解析 JSON 文件。"""
        with open(path, encoding="utf-8") as f:
            data = json.load(f)

        events: list[dict[str, Any]] = []
        messages = data.get("messages") or data.get("conversation") or []

        for i, msg in enumerate(messages):
            if isinstance(msg, dict):
                event = self._convert_to_event(msg, session_id, i)
                if event:
                    events.append(event)

        return events

    async def _parse_markdown(self, path: Path, session_id: str) -> list[dict[str, Any]]:
        """解析 Markdown 文件。"""
        events: list[dict[str, Any]] = []
        with open(path, encoding="utf-8") as f:
            content = f.read()

        # 解析对话块
        blocks = self._extract_dialog_blocks(content)
        for i, block in enumerate(blocks):
            events.append({
                "id": str(uuid.uuid4()),
                "session_id": session_id,
                "workspace_id": self.workspace_id,
                "agent_type": self.agent_type,
                "event_type": block["role"],
                "content": block["content"],
                "occurred_at": datetime.now(UTC).isoformat(),
                "idempotency_key": f"{session_id}:{i}",
            })

        return events

    def _extract_dialog_blocks(self, content: str) -> list[dict[str, str]]:
        """从 Markdown 提取对话块。"""
        blocks: list[dict[str, str]] = []
        lines = content.split("\n")
        current_role = "user"
        current_content: list[str] = []

        for line in lines:
            if line.startswith(("## User", "## Human")):
                if current_content:
                    blocks.append({"role": current_role, "content": "\n".join(current_content)})
                current_role = "user"
                current_content = []
            elif line.startswith(("## Assistant", "## AI")):
                if current_content:
                    blocks.append({"role": current_role, "content": "\n".join(current_content)})
                current_role = "assistant"
                current_content = []
            elif line.strip():
                current_content.append(line)

        if current_content:
            blocks.append({"role": current_role, "content": "\n".join(current_content)})

        return blocks

    def _convert_to_event(self, data: dict[str, Any], session_id: str, index: int) -> dict[str, Any] | None:
        """转换为统一事件格式。"""
        # 提取内容
        content = data.get("content") or data.get("text") or data.get("message") or ""
        if isinstance(content, list):
            content = " ".join(str(item.get("text", "")) for item in content if isinstance(item, dict))

        if not content:
            return None

        # 提取角色
        role = data.get("role") or data.get("type") or data.get("sender") or "unknown"

        # 映射事件类型
        event_type = self._map_role_to_event_type(role)

        return {
            "id": str(uuid.uuid4()),
            "session_id": session_id,
            "workspace_id": self.workspace_id,
            "agent_type": self.agent_type,
            "event_type": event_type,
            "content": str(content),
            "occurred_at": datetime.now(UTC).isoformat(),
            "idempotency_key": f"{session_id}:{index}",
            "metadata": data,
        }

    def _map_role_to_event_type(self, role: str) -> str:
        """映射角色到事件类型。"""
        role_lower = str(role).lower()
        if role_lower in ("user", "human"):
            return "user.prompt"
        if role_lower in ("assistant", "ai", "bot"):
            return "assistant.message"
        if role_lower in ("tool", "function"):
            return "tool.completed"
        return "assistant.message"

    async def _save_events(self, events: list[dict[str, Any]]) -> None:
        """保存事件到数据库。"""
        async for session in get_session():
            for event_data in events:
                event = AgentEvent(
                    id=event_data["id"],
                    session_id=event_data["session_id"],
                    event_type=event_data["event_type"],
                    content=event_data["content"],
                    occurred_at=event_data["occurred_at"],
                    idempotency_key=event_data["idempotency_key"],
                )
                session.add(event)
            await session.commit()

    async def _save_memories(self, memories: list[dict[str, Any]]) -> None:
        """保存记忆到数据库。"""
        async for session in get_session():
            for memory_data in memories:
                memory = MemoryItem(
                    id=memory_data["id"],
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
            await session.commit()


class SessionMonitor:
    """会话监控器。"""

    def __init__(self) -> None:
        self.handlers: dict[str, SessionFileHandler] = {}
        self._running = False
        self._task: asyncio.Task[None] | None = None

    async def start_monitoring(
        self,
        agent_type: str,
        watch_path: str,
        workspace_id: str,
        poll_interval: float = 5.0,
    ) -> bool:
        """开始监控目录。"""
        try:
            path = Path(watch_path)
            if not path.exists():
                print(f"监控路径不存在: {watch_path}")
                return False

            # 创建处理器
            handler = SessionFileHandler(agent_type, workspace_id)

            # 保存引用
            key = f"{agent_type}:{workspace_id}"
            self.handlers[key] = handler

            # 启动轮询任务
            self._running = True
            self._task = asyncio.create_task(
                self._poll_directory(path, handler, poll_interval)
            )

            print(f"开始监控 {agent_type} 会话目录: {watch_path}")
            return True

        except Exception as e:
            print(f"启动监控失败: {e}")
            return False

    async def _poll_directory(
        self,
        path: Path,
        handler: SessionFileHandler,
        interval: float,
    ) -> None:
        """轮询目录。"""
        processed_files: set[str] = set()

        while self._running:
            try:
                # 扫描目录
                for file_path in path.rglob("*"):
                    if file_path.is_file():
                        str_path = str(file_path)
                        if str_path not in processed_files:
                            processed_files.add(str_path)
                            await handler.process_file(str_path)

                # 等待下一次轮询
                await asyncio.sleep(interval)

            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"轮询目录失败: {e}")
                await asyncio.sleep(interval)

    def stop_monitoring(self, agent_type: str, workspace_id: str) -> None:
        """停止监控。"""
        key = f"{agent_type}:{workspace_id}"
        if key in self.handlers:
            self._running = False
            if self._task:
                self._task.cancel()
            del self.handlers[key]
            print(f"停止监控 {agent_type}")

    def stop_all(self) -> None:
        """停止所有监控。"""
        self._running = False
        if self._task:
            self._task.cancel()
        self.handlers.clear()
        print("已停止所有监控")

    def get_monitored_paths(self) -> dict[str, str]:
        """获取监控路径。"""
        return dict.fromkeys(self.handlers.keys(), "active")


# 全局会话监控器
session_monitor = SessionMonitor()
