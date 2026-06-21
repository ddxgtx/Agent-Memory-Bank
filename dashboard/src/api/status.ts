/** 状态 API 客户端 */

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

/** 后端 API 基础 URL */
const API_BASE_URL = "http://127.0.0.1:8000";

/** 系统状态模型 */
export interface SystemStatus {
  status: string;
  uptime_seconds: number;
  memory_count: number;
  session_count: number;
  workspace_count: number;
  active_sessions: number;
  candidate_memories: number;
  active_memories: number;
  last_activity: string | null;
}

/** Agent 状态模型 */
export interface AgentStatus {
  agent_type: string;
  status: string;
  last_seen: string | null;
  session_count: number;
}

/** 获取系统状态 */
async function fetchSystemStatus(): Promise<SystemStatus> {
  const response = await fetch(`${API_BASE_URL}/api/status`);
  if (!response.ok) {
    throw new Error(`获取系统状态失败: ${response.status}`);
  }
  return response.json();
}

/** 获取 Agent 状态 */
async function fetchAgentStatus(): Promise<AgentStatus[]> {
  const response = await fetch(`${API_BASE_URL}/api/status/agents`);
  if (!response.ok) {
    throw new Error(`获取 Agent 状态失败: ${response.status}`);
  }
  return response.json();
}

/** 重置系统 */
async function resetSystem(): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/status/reset`, {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error(`重置系统失败: ${response.status}`);
  }
}

/** 系统状态查询 Hook */
export function useSystemStatusQuery() {
  return useQuery({
    queryKey: ["systemStatus"],
    queryFn: fetchSystemStatus,
    refetchInterval: 5000, // 每 5 秒刷新
  });
}

/** Agent 状态查询 Hook */
export function useAgentStatusQuery() {
  return useQuery({
    queryKey: ["agentStatus"],
    queryFn: fetchAgentStatus,
    refetchInterval: 10000, // 每 10 秒刷新
  });
}

/** 系统重置 Hook */
export function useResetSystemMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: resetSystem,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["systemStatus"] });
      queryClient.invalidateQueries({ queryKey: ["agentStatus"] });
      queryClient.invalidateQueries({ queryKey: ["memories"] });
      queryClient.invalidateQueries({ queryKey: ["sessions"] });
      queryClient.invalidateQueries({ queryKey: ["workspaces"] });
    },
  });
}
