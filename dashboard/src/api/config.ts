/** 配置 API 客户端 */

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

/** 后端 API 基础 URL */
const API_BASE_URL = "http://127.0.0.1:8000";

/** 配置响应 */
export interface ConfigResponse {
  app_name: string;
  version: string;
  debug: boolean;
  log_level: string;
  database_url: string;
  cors_origins: string[];
}

/** 配置更新请求 */
export interface ConfigUpdate {
  debug?: boolean;
  log_level?: string;
  cors_origins?: string[];
}

/** 获取配置 */
async function fetchConfig(): Promise<ConfigResponse> {
  const response = await fetch(`${API_BASE_URL}/api/config`);
  if (!response.ok) {
    throw new Error(`获取配置失败: ${response.status}`);
  }
  return response.json();
}

/** 更新配置 */
async function updateConfig(update: ConfigUpdate): Promise<ConfigResponse> {
  const response = await fetch(`${API_BASE_URL}/api/config`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(update),
  });
  if (!response.ok) {
    throw new Error(`更新配置失败: ${response.status}`);
  }
  return response.json();
}

/** 配置查询 Hook */
export function useConfigQuery() {
  return useQuery({
    queryKey: ["config"],
    queryFn: fetchConfig,
  });
}

/** 配置更新 Hook */
export function useConfigMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: updateConfig,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["config"] });
    },
  });
}
