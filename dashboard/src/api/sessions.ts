/** 会话 API 客户端 */

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

/** 后端 API 基础 URL */
const API_BASE_URL = "http://127.0.0.1:8000";

/** 会话模型 */
export interface Session {
  id: string;
  workspace_id: string;
  agent_type: string;
  external_session_id: string;
  started_at: string;
  ended_at: string | null;
  summary: string;
  status: string;
  event_count: number;
}

/** 创建会话请求 */
export interface SessionCreate {
  workspace_id: string;
  agent_type: string;
  external_session_id?: string;
}

/** 更新会话请求 */
export interface SessionUpdate {
  summary?: string;
  status?: string;
}

/** 获取会话列表 */
async function fetchSessions(params?: {
  workspace_id?: string;
  agent_type?: string;
  status?: string;
  limit?: number;
}): Promise<Session[]> {
  const searchParams = new URLSearchParams();
  if (params?.workspace_id) searchParams.set("workspace_id", params.workspace_id);
  if (params?.agent_type) searchParams.set("agent_type", params.agent_type);
  if (params?.status) searchParams.set("status", params.status);
  if (params?.limit) searchParams.set("limit", params.limit.toString());

  const response = await fetch(`${API_BASE_URL}/api/sessions?${searchParams}`);
  if (!response.ok) {
    throw new Error(`获取会话失败: ${response.status}`);
  }
  return response.json();
}

/** 创建会话 */
async function createSession(data: SessionCreate): Promise<Session> {
  const response = await fetch(`${API_BASE_URL}/api/sessions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!response.ok) {
    throw new Error(`创建会话失败: ${response.status}`);
  }
  return response.json();
}

/** 完成会话 */
async function completeSession(id: string): Promise<Session> {
  const response = await fetch(`${API_BASE_URL}/api/sessions/${id}/complete`, {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error(`完成会话失败: ${response.status}`);
  }
  return response.json();
}

/** 删除会话 */
async function deleteSession(id: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/sessions/${id}`, {
    method: "DELETE",
  });
  if (!response.ok) {
    throw new Error(`删除会话失败: ${response.status}`);
  }
}

/** 会话列表查询 Hook */
export function useSessionsQuery(params?: {
  workspace_id?: string;
  agent_type?: string;
  status?: string;
}) {
  return useQuery({
    queryKey: ["sessions", params],
    queryFn: () => fetchSessions(params),
  });
}

/** 创建会话 Hook */
export function useCreateSessionMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createSession,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["sessions"] });
    },
  });
}

/** 完成会话 Hook */
export function useCompleteSessionMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: completeSession,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["sessions"] });
    },
  });
}

/** 删除会话 Hook */
export function useDeleteSessionMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: deleteSession,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["sessions"] });
    },
  });
}
