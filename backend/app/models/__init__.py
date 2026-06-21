"""数据库模型定义。"""

from datetime import datetime

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """SQLAlchemy 基类。"""


class Workspace(Base):
    """工作空间模型。"""
    __tablename__ = "workspaces"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    root_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # 关系
    sessions: Mapped[list["AgentSession"]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan"
    )
    memories: Mapped[list["MemoryItem"]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan"
    )


class AgentSession(Base):
    """Agent 会话模型。"""
    __tablename__ = "agent_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE")
    )
    agent_type: Mapped[str] = mapped_column(String(50), nullable=False)
    external_session_id: Mapped[str] = mapped_column(String(255), default="")
    started_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(
        String(20), default="active"
    )  # active, completed
    event_count: Mapped[int] = mapped_column(Integer, default=0)

    # 关系
    workspace: Mapped["Workspace"] = relationship(back_populates="sessions")
    events: Mapped[list["AgentEvent"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class AgentEvent(Base):
    """Agent 事件模型。"""
    __tablename__ = "agent_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("agent_sessions.id", ondelete="CASCADE")
    )
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    content: Mapped[str] = mapped_column(Text, default="")
    tool_name: Mapped[str] = mapped_column(String(100), default="")
    command: Mapped[str] = mapped_column(Text, default="")
    file_paths: Mapped[str] = mapped_column(Text, default="[]")  # JSON array
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")  # JSON object
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )

    # 关系
    session: Mapped["AgentSession"] = relationship(back_populates="events")


class MemoryItem(Base):
    """记忆项模型。"""
    __tablename__ = "memory_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE")
    )
    memory_type: Mapped[str] = mapped_column(String(50), nullable=False)
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default="candidate"
    )  # candidate, active, rejected, superseded, conflicted
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    importance: Mapped[float] = mapped_column(Float, default=0.5)
    valid_from: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    valid_until: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # 关系
    workspace: Mapped["Workspace"] = relationship(back_populates="memories")
    sources: Mapped[list["MemorySource"]] = relationship(
        back_populates="memory", cascade="all, delete-orphan"
    )
    revisions: Mapped[list["MemoryRevision"]] = relationship(
        back_populates="memory", cascade="all, delete-orphan"
    )


class MemorySource(Base):
    """记忆来源模型。"""
    __tablename__ = "memory_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    memory_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("memory_items.id", ondelete="CASCADE")
    )
    event_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("agent_events.id", ondelete="SET NULL"),
        nullable=True,
    )
    session_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("agent_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    agent_type: Mapped[str] = mapped_column(String(50), default="")
    source_excerpt: Mapped[str] = mapped_column(Text, default="")
    file_path: Mapped[str] = mapped_column(String(1024), default="")
    commit_hash: Mapped[str] = mapped_column(String(40), default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

    # 关系
    memory: Mapped["MemoryItem"] = relationship(back_populates="sources")


class MemoryRevision(Base):
    """记忆修订历史模型。"""
    __tablename__ = "memory_revisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    memory_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("memory_items.id", ondelete="CASCADE")
    )
    old_content: Mapped[str] = mapped_column(Text, default="")
    new_content: Mapped[str] = mapped_column(Text, default="")
    old_status: Mapped[str] = mapped_column(String(20), default="")
    new_status: Mapped[str] = mapped_column(String(20), default="")
    changed_by: Mapped[str] = mapped_column(String(100), default="system")
    changed_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    reason: Mapped[str] = mapped_column(Text, default="")

    # 关系
    memory: Mapped["MemoryItem"] = relationship(back_populates="revisions")


class AuditLog(Base):
    """审计日志模型。"""
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(36), nullable=False)
    actor: Mapped[str] = mapped_column(String(100), default="system")
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
