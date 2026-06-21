"""事件和适配器接口定义。"""

from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class EventType(str, Enum):
    """统一事件类型。"""
    SESSION_STARTED = "session.started"
    SESSION_ENDED = "session.ended"
    SESSION_COMPACTED = "session.compacted"

    USER_PROMPT = "user.prompt"
    ASSISTANT_MESSAGE = "assistant.message"

    TOOL_STARTED = "tool.started"
    TOOL_COMPLETED = "tool.completed"
    TOOL_FAILED = "tool.failed"

    FILE_READ = "file.read"
    FILE_CREATED = "file.created"
    FILE_MODIFIED = "file.modified"
    FILE_DELETED = "file.deleted"

    COMMAND_EXECUTED = "command.executed"
    COMMAND_FAILED = "command.failed"

    TEST_STARTED = "test.started"
    TEST_PASSED = "test.passed"
    TEST_FAILED = "test.failed"

    GIT_COMMIT = "git.commit"

    TASK_STARTED = "task.started"
    TASK_UPDATED = "task.updated"
    TASK_COMPLETED = "task.completed"

    AGENT_ERROR = "agent.error"
    AGENT_WAITING = "agent.waiting"


class AgentEventData(BaseModel):
    """Agent 事件数据模型。"""
    id: str = Field(default="", description="事件唯一 ID")
    session_id: str = Field(default="", description="会话 ID")
    workspace_id: str = Field(default="", description="工作空间 ID")
    agent_type: str = Field(description="Agent 类型")
    event_type: EventType = Field(description="事件类型")
    content: str = Field(default="", description="事件内容")
    tool_name: str = Field(default="", description="工具名称")
    command: str = Field(default="", description="命令内容")
    file_paths: list[str] = Field(default_factory=list, description="相关文件路径")
    metadata: dict[str, Any] = Field(default_factory=dict, description="扩展元数据")
    occurred_at: datetime = Field(
        default_factory=datetime.utcnow, description="事件发生时间"
    )
    idempotency_key: str = Field(default="", description="幂等键")
    original_source: str = Field(default="", description="原始来源标识")


class ImportResult(BaseModel):
    """导入结果。"""
    total_records: int = 0
    imported_events: int = 0
    skipped_records: int = 0
    errors: list[str] = Field(default_factory=list)
    session_id: str = ""


class AgentAdapter(ABC):
    """Agent 适配器抽象基类。"""

    @property
    @abstractmethod
    def agent_type(self) -> str:
        """Agent 类型标识。"""
        ...

    @abstractmethod
    async def import_file(
        self,
        file_path: str,
        workspace_id: str,
    ) -> ImportResult:
        """导入单个文件。"""
        ...

    @abstractmethod
    async def import_directory(
        self,
        dir_path: str,
        workspace_id: str,
    ) -> ImportResult:
        """导入目录中的所有文件。"""
        ...

    @abstractmethod
    def detect_format(self, file_path: str) -> bool:
        """检测文件格式是否支持。"""
        ...
