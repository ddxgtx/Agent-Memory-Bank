import { useHealthQuery } from "../api/health";
import "./ConnectionStatus.css";

type StatusType = "connected" | "disconnected" | "connecting";

/** 连接状态指示器组件 */
export function ConnectionStatus() {
  const { data, isLoading, error } = useHealthQuery();

  const getStatus = (): StatusType => {
    if (isLoading) return "connecting";
    if (error) return "disconnected";
    return "connected";
  };

  const status = getStatus();

  const statusConfig = {
    connected: {
      label: "已连接",
      description: "后端服务运行正常",
      icon: "●",
    },
    disconnected: {
      label: "未连接",
      description: "无法连接到后端服务",
      icon: "○",
    },
    connecting: {
      label: "连接中",
      description: "正在检查后端状态...",
      icon: "◌",
    },
  };

  const config = statusConfig[status];

  return (
    <div className={`connection-status status-${status}`}>
      <div className="status-indicator">
        <span className="status-icon">{config.icon}</span>
        <span className="status-label">{config.label}</span>
      </div>
      <p className="status-description">{config.description}</p>
      {data && (
        <div className="status-details">
          <span>版本: {data.version}</span>
        </div>
      )}
    </div>
  );
}
