import { useState } from "react";
import {
  useMemoriesQuery,
  useSearchMemoriesQuery,
  useActivateMemoryMutation,
  useRejectMemoryMutation,
  useDeleteMemoryMutation,
  type MemoryItem,
} from "../api/memories";
import "./MemoryBrowser.css";

/** 记忆类型配置 */
const MEMORY_TYPE_CONFIG: Record<string, { label: string; color: string; icon: string }> = {
  project_fact: { label: "项目事实", color: "#2563eb", icon: "📋" },
  architecture_decision: { label: "架构决策", color: "#7c3aed", icon: "🏗️" },
  coding_convention: { label: "编码规范", color: "#059669", icon: "📏" },
  task_state: { label: "任务状态", color: "#ea580c", icon: "📌" },
  bug_solution: { label: "问题解决", color: "#dc2626", icon: "🐛" },
  failed_attempt: { label: "失败尝试", color: "#6b7280", icon: "❌" },
  environment_constraint: { label: "环境约束", color: "#0891b2", icon: "🔧" },
  user_preference: { label: "用户偏好", color: "#d946ef", icon: "⚙️" },
  workflow: { label: "工作流", color: "#16a34a", icon: "🔄" },
  dependency: { label: "依赖", color: "#ca8a04", icon: "📦" },
  security_rule: { label: "安全规则", color: "#e11d48", icon: "🔒" },
  repository_knowledge: { label: "仓库知识", color: "#0d9488", icon: "📚" },
};

/** 状态配置 */
const STATUS_CONFIG: Record<string, { label: string; color: string }> = {
  candidate: { label: "候选", color: "#f59e0b" },
  active: { label: "活跃", color: "#10b981" },
  rejected: { label: "已拒绝", color: "#ef4444" },
  superseded: { label: "已替代", color: "#6b7280" },
  conflicted: { label: "冲突", color: "#8b5cf6" },
};

/** 记忆浏览器组件 */
export function MemoryBrowser() {
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [typeFilter, setTypeFilter] = useState<string>("");
  const [selectedMemory, setSelectedMemory] = useState<MemoryItem | null>(null);

  const { data: memories, isLoading } = useMemoriesQuery({
    status: statusFilter || undefined,
    memory_type: typeFilter || undefined,
  });

  const { data: searchResults } = useSearchMemoriesQuery({
    query: searchQuery,
    status: statusFilter || undefined,
    memory_type: typeFilter || undefined,
  });

  const activateMutation = useActivateMemoryMutation();
  const rejectMutation = useRejectMemoryMutation();
  const deleteMutation = useDeleteMemoryMutation();

  const displayMemories = searchQuery ? searchResults : memories;

  const handleActivate = async (id: string) => {
    await activateMutation.mutateAsync(id);
  };

  const handleReject = async (id: string) => {
    await rejectMutation.mutateAsync(id);
  };

  const handleDelete = async (id: string) => {
    if (confirm("确定要删除这条记忆吗？")) {
      await deleteMutation.mutateAsync(id);
      if (selectedMemory?.id === id) {
        setSelectedMemory(null);
      }
    }
  };

  return (
    <div className="memory-browser">
      {/* 记忆类型标签 */}
      <div className="memory-type-tags">
        <button
          className={`type-tag ${typeFilter === "" ? "active" : ""}`}
          onClick={() => setTypeFilter("")}
        >
          全部
        </button>
        {Object.entries(MEMORY_TYPE_CONFIG).map(([key, config]) => (
          <button
            key={key}
            className={`type-tag ${typeFilter === key ? "active" : ""}`}
            style={{
              "--tag-color": config.color,
              borderColor: typeFilter === key ? config.color : "transparent",
              background: typeFilter === key ? `${config.color}15` : "transparent",
            } as React.CSSProperties}
            onClick={() => setTypeFilter(key === typeFilter ? "" : key)}
          >
            <span className="tag-icon">{config.icon}</span>
            {config.label}
          </button>
        ))}
      </div>

      {/* 搜索和筛选 */}
      <div className="memory-filters">
        <input
          type="text"
          placeholder="搜索记忆..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="search-input"
        />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="filter-select"
        >
          <option value="">所有状态</option>
          {Object.entries(STATUS_CONFIG).map(([key, config]) => (
            <option key={key} value={key}>{config.label}</option>
          ))}
        </select>
        <span className="filter-count">
          共 {displayMemories?.length || 0} 条记忆
        </span>
      </div>

      {/* 记忆列表 */}
      <div className="memory-content">
        {isLoading ? (
          <div className="memory-loading">正在加载记忆...</div>
        ) : displayMemories && displayMemories.length > 0 ? (
          <div className="memory-list">
            {displayMemories.map((memory) => (
              <MemoryCard
                key={memory.id}
                memory={memory}
                isSelected={selectedMemory?.id === memory.id}
                onSelect={() => setSelectedMemory(memory)}
                onActivate={handleActivate}
                onReject={handleReject}
                onDelete={handleDelete}
              />
            ))}
          </div>
        ) : (
          <div className="memory-empty">
            <span className="empty-icon">🧠</span>
            <p>{searchQuery ? "没有找到匹配的记忆" : "暂无记忆数据"}</p>
            <p className="empty-hint">使用 Agent 扫描功能提取记忆</p>
          </div>
        )}
      </div>

      {/* 记忆详情面板 */}
      {selectedMemory && (
        <MemoryDetail
          memory={selectedMemory}
          onClose={() => setSelectedMemory(null)}
          onActivate={handleActivate}
          onReject={handleReject}
        />
      )}
    </div>
  );
}

/** 记忆卡片组件 */
function MemoryCard({
  memory,
  isSelected,
  onSelect,
  onActivate,
  onReject,
  onDelete,
}: {
  memory: MemoryItem;
  isSelected: boolean;
  onSelect: () => void;
  onActivate: (id: string) => void;
  onReject: (id: string) => void;
  onDelete: (id: string) => void;
}) {
  const typeConfig = MEMORY_TYPE_CONFIG[memory.memory_type] || {
    label: memory.memory_type,
    color: "#6b7280",
    icon: "❓",
  };

  const statusConfig = STATUS_CONFIG[memory.status] || {
    label: memory.status,
    color: "#6b7280",
  };

  return (
    <div
      className={`memory-card ${memory.status} ${isSelected ? "selected" : ""}`}
      onClick={onSelect}
    >
      <div className="memory-header">
        <div className="memory-type-badge" style={{ background: typeConfig.color }}>
          <span className="type-icon">{typeConfig.icon}</span>
          <span className="type-name">{typeConfig.label}</span>
        </div>
        <span
          className="memory-status"
          style={{ background: statusConfig.color }}
        >
          {statusConfig.label}
        </span>
      </div>

      <h3 className="memory-subject">{memory.subject}</h3>
      <p className="memory-content">{memory.content}</p>

      <div className="memory-meta">
        <span className="meta-item">
          <span className="meta-icon">🎯</span>
          置信度: {Math.round(memory.confidence * 100)}%
        </span>
        <span className="meta-item">
          <span className="meta-icon">⭐</span>
          重要性: {Math.round(memory.importance * 100)}%
        </span>
        <span className="meta-item">
          <span className="meta-icon">📅</span>
          {new Date(memory.created_at).toLocaleString("zh-CN")}
        </span>
      </div>

      <div className="memory-actions">
        {memory.status === "candidate" && (
          <>
            <button
              className="btn btn-sm btn-primary"
              onClick={(e) => {
                e.stopPropagation();
                onActivate(memory.id);
              }}
            >
              激活
            </button>
            <button
              className="btn btn-sm btn-secondary"
              onClick={(e) => {
                e.stopPropagation();
                onReject(memory.id);
              }}
            >
              拒绝
            </button>
          </>
        )}
        <button
          className="btn btn-sm btn-danger"
          onClick={(e) => {
            e.stopPropagation();
            onDelete(memory.id);
          }}
        >
          删除
        </button>
      </div>
    </div>
  );
}

/** 记忆详情组件 */
function MemoryDetail({
  memory,
  onClose,
  onActivate,
  onReject,
}: {
  memory: MemoryItem;
  onClose: () => void;
  onActivate: (id: string) => void;
  onReject: (id: string) => void;
}) {
  const typeConfig = MEMORY_TYPE_CONFIG[memory.memory_type] || {
    label: memory.memory_type,
    color: "#6b7280",
    icon: "❓",
  };

  const statusConfig = STATUS_CONFIG[memory.status] || {
    label: memory.status,
    color: "#6b7280",
  };

  return (
    <div className="memory-detail-overlay" onClick={onClose}>
      <div className="memory-detail" onClick={(e) => e.stopPropagation()}>
        <div className="detail-header">
          <h3 className="detail-title">
            <span className="detail-icon" style={{ background: typeConfig.color }}>
              {typeConfig.icon}
            </span>
            记忆详情
          </h3>
          <button className="btn-close" onClick={onClose}>×</button>
        </div>

        <div className="detail-content">
          <div className="detail-section">
            <h4>基本信息</h4>
            <div className="detail-grid">
              <div className="detail-item">
                <span className="detail-label">记忆 ID</span>
                <span className="detail-value mono">{memory.id}</span>
              </div>
              <div className="detail-item">
                <span className="detail-label">记忆类型</span>
                <span className="detail-value">
                  <span className="type-badge" style={{ background: typeConfig.color }}>
                    {typeConfig.icon} {typeConfig.label}
                  </span>
                </span>
              </div>
              <div className="detail-item">
                <span className="detail-label">状态</span>
                <span className="detail-value">
                  <span className="status-badge" style={{ background: statusConfig.color }}>
                    {statusConfig.label}
                  </span>
                </span>
              </div>
              <div className="detail-item">
                <span className="detail-label">工作空间 ID</span>
                <span className="detail-value mono">{memory.workspace_id}</span>
              </div>
            </div>
          </div>

          <div className="detail-section">
            <h4>主题</h4>
            <p className="detail-subject">{memory.subject}</p>
          </div>

          <div className="detail-section">
            <h4>内容</h4>
            <p className="detail-full-content">{memory.content}</p>
          </div>

          <div className="detail-section">
            <h4>评分</h4>
            <div className="detail-grid">
              <div className="detail-item">
                <span className="detail-label">置信度</span>
                <div className="progress-bar">
                  <div
                    className="progress-fill"
                    style={{ width: `${memory.confidence * 100}%`, background: "#3b82f6" }}
                  />
                  <span className="progress-text">{Math.round(memory.confidence * 100)}%</span>
                </div>
              </div>
              <div className="detail-item">
                <span className="detail-label">重要性</span>
                <div className="progress-bar">
                  <div
                    className="progress-fill"
                    style={{ width: `${memory.importance * 100}%`, background: "#10b981" }}
                  />
                  <span className="progress-text">{Math.round(memory.importance * 100)}%</span>
                </div>
              </div>
            </div>
          </div>

          <div className="detail-section">
            <h4>时间信息</h4>
            <div className="detail-grid">
              <div className="detail-item">
                <span className="detail-label">创建时间</span>
                <span className="detail-value">
                  {new Date(memory.created_at).toLocaleString("zh-CN")}
                </span>
              </div>
              <div className="detail-item">
                <span className="detail-label">更新时间</span>
                <span className="detail-value">
                  {new Date(memory.updated_at).toLocaleString("zh-CN")}
                </span>
              </div>
              <div className="detail-item">
                <span className="detail-label">有效期开始</span>
                <span className="detail-value">
                  {new Date(memory.valid_from).toLocaleString("zh-CN")}
                </span>
              </div>
              {memory.valid_until && (
                <div className="detail-item">
                  <span className="detail-label">有效期结束</span>
                  <span className="detail-value">
                    {new Date(memory.valid_until).toLocaleString("zh-CN")}
                  </span>
                </div>
              )}
            </div>
          </div>

          {memory.status === "candidate" && (
            <div className="detail-actions">
              <button
                className="btn btn-primary"
                onClick={() => {
                  onActivate(memory.id);
                  onClose();
                }}
              >
                激活记忆
              </button>
              <button
                className="btn btn-danger"
                onClick={() => {
                  onReject(memory.id);
                  onClose();
                }}
              >
                拒绝记忆
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
