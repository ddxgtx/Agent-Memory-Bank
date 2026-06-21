import { useState } from "react";
import {
  useSessionsQuery,
  useCompleteSessionMutation,
  useDeleteSessionMutation,
  type Session,
} from "../api/sessions";
import { ConversationViewer } from "./ConversationViewer";
import "./SessionHistory.css";

/** Agent 类型配置 */
const AGENT_CONFIG: Record<string, { label: string; color: string; icon: string }> = {
  "claude-code": { label: "Claude Code", color: "#7c3aed", icon: "🤖" },
  opencode: { label: "OpenCode", color: "#059669", icon: "📝" },
  "gemini-cli": { label: "Gemini CLI", color: "#2563eb", icon: "💎" },
  codex: { label: "Codex", color: "#dc2626", icon: "🔮" },
  cursor: { label: "Cursor", color: "#ea580c", icon: "🖱️" },
  "json-import": { label: "JSON 导入", color: "#6b7280", icon: "📄" },
  "jsonl-import": { label: "JSONL 导入", color: "#6b7280", icon: "📄" },
  "markdown-import": { label: "Markdown 导入", color: "#6b7280", icon: "📝" },
};

/** 会话历史组件 */
export function SessionHistory() {
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [agentFilter, setAgentFilter] = useState<string>("");
  const [viewingSession, setViewingSession] = useState<string | null>(null);

  const { data: sessions, isLoading } = useSessionsQuery({
    status: statusFilter || undefined,
    agent_type: agentFilter || undefined,
  });

  const completeMutation = useCompleteSessionMutation();
  const deleteMutation = useDeleteSessionMutation();

  const handleComplete = async (id: string) => {
    await completeMutation.mutateAsync(id);
  };

  const handleDelete = async (id: string) => {
    if (confirm("确定要删除这个会话吗？")) {
      await deleteMutation.mutateAsync(id);
    }
  };

  return (
    <div className="session-history">
      {/* Agent 类型标签 */}
      <div className="agent-tags">
        <button
          className={`agent-tag ${agentFilter === "" ? "active" : ""}`}
          onClick={() => setAgentFilter("")}
        >
          全部
        </button>
        {Object.entries(AGENT_CONFIG).map(([key, config]) => (
          <button
            key={key}
            className={`agent-tag ${agentFilter === key ? "active" : ""}`}
            style={{
              "--tag-color": config.color,
              borderColor: agentFilter === key ? config.color : "transparent",
              background: agentFilter === key ? `${config.color}15` : "transparent",
            } as React.CSSProperties}
            onClick={() => setAgentFilter(key === agentFilter ? "" : key)}
          >
            <span className="tag-icon">{config.icon}</span>
            {config.label}
          </button>
        ))}
      </div>

      {/* 筛选器 */}
      <div className="session-filters">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="filter-select"
        >
          <option value="">所有状态</option>
          <option value="active">活跃</option>
          <option value="completed">已完成</option>
        </select>
        <span className="filter-count">
          共 {sessions?.length || 0} 个会话
        </span>
      </div>

      {/* 会话列表 */}
      <div className="session-content">
        {isLoading ? (
          <div className="session-loading">正在加载会话...</div>
        ) : sessions && sessions.length > 0 ? (
          <div className="session-list">
            {sessions.map((session) => (
              <SessionCard
                key={session.id}
                session={session}
                onView={() => setViewingSession(session.id)}
                onComplete={handleComplete}
                onDelete={handleDelete}
              />
            ))}
          </div>
        ) : (
          <div className="session-empty">
            <span className="empty-icon">📭</span>
            <p>暂无会话记录</p>
            <p className="empty-hint">使用 Agent 扫描功能读取会话</p>
          </div>
        )}
      </div>

      {/* 对话查看器 */}
      {viewingSession && (
        <ConversationViewer
          sessionId={viewingSession}
          onClose={() => setViewingSession(null)}
        />
      )}
    </div>
  );
}

/** 会话卡片组件 */
function SessionCard({
  session,
  onView,
  onComplete,
  onDelete,
}: {
  session: Session;
  onView: () => void;
  onComplete: (id: string) => void;
  onDelete: (id: string) => void;
}) {
  const agentConfig = AGENT_CONFIG[session.agent_type] || {
    label: session.agent_type,
    color: "#6b7280",
    icon: "❓",
  };

  const formatDuration = (start: string, end: string | null) => {
    const startTime = new Date(start);
    const endTime = end ? new Date(end) : new Date();
    const duration = endTime.getTime() - startTime.getTime();
    const minutes = Math.floor(duration / 60000);
    if (minutes < 1) return "刚刚";
    if (minutes < 60) return `${minutes} 分钟`;
    const hours = Math.floor(minutes / 60);
    return `${hours} 小时 ${minutes % 60} 分钟`;
  };

  return (
    <div className="session-card">
      <div className="session-header">
        <div className="session-agent-badge" style={{ background: agentConfig.color }}>
          <span className="agent-icon">{agentConfig.icon}</span>
          <span className="agent-name">{agentConfig.label}</span>
        </div>
        <span
          className="session-status"
          style={{ background: session.status === "active" ? "#10b981" : "#6b7280" }}
        >
          {session.status === "active" ? "活跃" : "已完成"}
        </span>
      </div>

      {session.summary && (
        <p className="session-summary">{session.summary}</p>
      )}

      <div className="session-meta">
        <span className="meta-item">
          <span className="meta-icon">📅</span>
          {new Date(session.started_at).toLocaleString("zh-CN")}
        </span>
        <span className="meta-item">
          <span className="meta-icon">⏱️</span>
          {formatDuration(session.started_at, session.ended_at)}
        </span>
        <span className="meta-item">
          <span className="meta-icon">💬</span>
          {session.event_count} 条消息
        </span>
      </div>

      <div className="session-actions">
        <button
          className="btn btn-sm btn-primary"
          onClick={onView}
        >
          查看对话
        </button>
        {session.status === "active" && (
          <button
            className="btn btn-sm btn-secondary"
            onClick={(e) => {
              e.stopPropagation();
              onComplete(session.id);
            }}
          >
            完成
          </button>
        )}
        <button
          className="btn btn-sm btn-danger"
          onClick={(e) => {
            e.stopPropagation();
            onDelete(session.id);
          }}
        >
          删除
        </button>
      </div>
    </div>
  );
}
