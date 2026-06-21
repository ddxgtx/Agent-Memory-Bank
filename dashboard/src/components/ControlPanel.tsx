import { useState } from "react";
import { useSystemStatusQuery, useResetSystemMutation } from "../api/status";
import "./ControlPanel.css";

/** 控制面板组件 */
export function ControlPanel() {
  const { data: status, isLoading } = useSystemStatusQuery();
  const resetMutation = useResetSystemMutation();
  const [showConfirm, setShowConfirm] = useState(false);

  const handleReset = async () => {
    await resetMutation.mutateAsync();
    setShowConfirm(false);
  };

  if (isLoading) {
    return <div className="control-loading">正在加载系统状态...</div>;
  }

  return (
    <div className="control-panel">
      <div className="stats-grid">
        <div className="stat-card">
          <span className="stat-value">{status?.workspace_count || 0}</span>
          <span className="stat-label">工作空间</span>
        </div>
        <div className="stat-card">
          <span className="stat-value">{status?.session_count || 0}</span>
          <span className="stat-label">总会话数</span>
        </div>
        <div className="stat-card">
          <span className="stat-value">{status?.active_sessions || 0}</span>
          <span className="stat-label">活跃会话</span>
        </div>
        <div className="stat-card">
          <span className="stat-value">{status?.memory_count || 0}</span>
          <span className="stat-label">记忆总数</span>
        </div>
        <div className="stat-card">
          <span className="stat-value">{status?.candidate_memories || 0}</span>
          <span className="stat-label">候选记忆</span>
        </div>
        <div className="stat-card">
          <span className="stat-value">{status?.active_memories || 0}</span>
          <span className="stat-label">活跃记忆</span>
        </div>
      </div>

      <div className="system-info-bar">
        <span className="info-item">
          运行时间: {formatUptime(status?.uptime_seconds || 0)}
        </span>
        <span className="info-item">
          系统状态: {status?.status === "running" ? "运行中" : "未知"}
        </span>
      </div>

      <div className="control-actions">
        <button
          className="btn btn-danger"
          onClick={() => setShowConfirm(true)}
          disabled={resetMutation.isPending}
        >
          {resetMutation.isPending ? "重置中..." : "重置系统"}
        </button>
      </div>

      {showConfirm && (
        <div className="confirm-dialog">
          <div className="confirm-content">
            <h3>确认重置</h3>
            <p>此操作将清空所有工作空间、会话和记忆数据。此操作不可撤销。</p>
            <div className="confirm-actions">
              <button className="btn btn-secondary" onClick={() => setShowConfirm(false)}>
                取消
              </button>
              <button className="btn btn-danger" onClick={handleReset}>
                确认重置
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function formatUptime(seconds: number): string {
  if (seconds < 60) return `${Math.floor(seconds)} 秒`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)} 分钟`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)} 小时`;
  return `${Math.floor(seconds / 86400)} 天`;
}
