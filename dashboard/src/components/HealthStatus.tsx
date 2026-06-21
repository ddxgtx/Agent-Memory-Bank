import { useHealthQuery } from "../api/health";
import "./HealthStatus.css";

/** 显示后端健康状态的组件 */
export function HealthStatus() {
  const { data, isLoading, error, refetch, isFetching } = useHealthQuery();

  if (isLoading) {
    return (
      <div className="health-card health-loading">
        <div className="health-spinner" />
        <span>正在检查后端状态...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="health-card health-error">
        <div className="health-icon">✕</div>
        <div className="health-info">
          <span className="health-label">后端连接失败</span>
          <span className="health-detail">{error.message}</span>
        </div>
        <button
          className="health-retry"
          onClick={() => refetch()}
          disabled={isFetching}
        >
          {isFetching ? "重试中..." : "重试"}
        </button>
      </div>
    );
  }

  return (
    <div className="health-card health-success">
      <div className="health-icon">✓</div>
      <div className="health-info">
        <span className="health-label">后端运行正常</span>
        <span className="health-detail">
          状态: {data?.status} · 版本: {data?.version}
        </span>
      </div>
    </div>
  );
}
