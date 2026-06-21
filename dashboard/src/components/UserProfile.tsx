import { useQuery } from "@tanstack/react-query";
import "./UserProfile.css";

const API_BASE_URL = "http://127.0.0.1:8000";

/** 用户画像数据 */
interface UserProfile {
  workspace_id: string;
  total_sessions: number;
  total_memories: number;
  agents_used: string[];
  dimensions: Record<string, {
    label: string;
    count: number;
    items: Array<{
      subject: string;
      content: string;
      confidence: number;
    }>;
  }>;
  summary: string;
}

/** Agent 配置 */
const AGENT_CONFIG: Record<string, { label: string; color: string; icon: string }> = {
  "claude-code": { label: "Claude Code", color: "#7c3aed", icon: "🤖" },
  opencode: { label: "OpenCode", color: "#059669", icon: "📝" },
  "gemini-cli": { label: "Gemini CLI", color: "#2563eb", icon: "💎" },
  codex: { label: "Codex", color: "#dc2626", icon: "🔮" },
  cursor: { label: "Cursor", color: "#ea580c", icon: "🖱️" },
};

/** 维度配置 */
const DIMENSION_CONFIG: Record<string, { icon: string; color: string }> = {
  coding_style: { icon: "🎨", color: "#8b5cf6" },
  preferences: { icon: "⚙️", color: "#3b82f6" },
  expertise: { icon: "🎓", color: "#10b981" },
  workflow: { icon: "🔄", color: "#f59e0b" },
  tools: { icon: "🔧", color: "#6366f1" },
  conventions: { icon: "📏", color: "#ec4899" },
  communication: { icon: "💬", color: "#14b8a6" },
};

/** 获取用户画像 */
async function fetchUserProfile(): Promise<UserProfile> {
  const response = await fetch(`${API_BASE_URL}/api/profile/default`);
  if (!response.ok) {
    throw new Error("获取用户画像失败");
  }
  return response.json();
}

/** 用户画像组件 */
export function UserProfile() {
  const { data: profile, isLoading, error } = useQuery({
    queryKey: ["userProfile"],
    queryFn: fetchUserProfile,
    refetchInterval: 30000, // 30 秒刷新
  });

  if (isLoading) {
    return (
      <div className="profile-loading">
        <span className="loading-icon">⏳</span>
        <p>正在加载用户画像...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="profile-error">
        <span className="error-icon">⚠️</span>
        <p>加载失败: {(error as Error).message}</p>
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="profile-empty">
        <span className="empty-icon">👤</span>
        <p>暂无用户画像数据</p>
        <p className="empty-hint">请先读取 Agent 会话并提升记忆</p>
      </div>
    );
  }

  return (
    <div className="user-profile">
      {/* 画像概览 */}
      <div className="profile-overview">
        <div className="profile-header">
          <div className="profile-avatar">
            <span className="avatar-icon">👤</span>
          </div>
          <div className="profile-info">
            <h3 className="profile-name">用户画像</h3>
            <p className="profile-summary">{profile.summary}</p>
          </div>
        </div>

        <div className="profile-stats">
          <div className="stat-item">
            <span className="stat-value">{profile.total_sessions}</span>
            <span className="stat-label">总会话</span>
          </div>
          <div className="stat-item">
            <span className="stat-value">{profile.total_memories}</span>
            <span className="stat-label">总记忆</span>
          </div>
          <div className="stat-item">
            <span className="stat-value">{profile.agents_used.length}</span>
            <span className="stat-label">Agent 数</span>
          </div>
        </div>
      </div>

      {/* 使用的 Agent */}
      <div className="profile-section">
        <h4 className="section-title">
          <span className="section-icon">🤖</span>
          使用的 Agent
        </h4>
        <div className="agents-list">
          {profile.agents_used.map((agent) => {
            const config = AGENT_CONFIG[agent] || { label: agent, color: "#6b7280", icon: "❓" };
            return (
              <div
                key={agent}
                className="agent-badge"
                style={{ background: config.color }}
              >
                <span className="agent-icon">{config.icon}</span>
                <span className="agent-name">{config.label}</span>
              </div>
            );
          })}
        </div>
      </div>

      {/* 画像维度 */}
      <div className="profile-section">
        <h4 className="section-title">
          <span className="section-icon">📊</span>
          画像维度
        </h4>
        <div className="dimensions-grid">
          {Object.entries(profile.dimensions).map(([key, dim]) => {
            const config = DIMENSION_CONFIG[key] || { icon: "📌", color: "#6b7280" };
            return (
              <div key={key} className="dimension-card">
                <div className="dimension-header">
                  <span className="dimension-icon" style={{ color: config.color }}>
                    {config.icon}
                  </span>
                  <span className="dimension-label">{dim.label}</span>
                  <span className="dimension-count">{dim.count}</span>
                </div>
                <div className="dimension-items">
                  {dim.items.map((item, index) => (
                    <div key={index} className="dimension-item">
                      <span className="item-subject">{item.subject}</span>
                      <span className="item-confidence">
                        {Math.round(item.confidence * 100)}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
