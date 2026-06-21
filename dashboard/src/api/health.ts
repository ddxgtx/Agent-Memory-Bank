import { useQuery } from "@tanstack/react-query";

/** 后端健康检查响应结构 */
export interface HealthResponse {
  status: string;
  version: string;
}

/** 后端 API 基础 URL */
const API_BASE_URL = "http://127.0.0.1:8000";

/** 获取后端健康状态 */
async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE_URL}/api/health`);
  if (!response.ok) {
    throw new Error(`Health check failed: ${response.status}`);
  }
  return response.json();
}

/** 健康检查 Query Hook */
export function useHealthQuery() {
  return useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    retry: 2,
    refetchInterval: 30_000, // 每 30 秒刷新
  });
}
