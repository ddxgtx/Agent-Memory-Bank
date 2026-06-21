/** 记忆 API 客户端 */

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

/** 后端 API 基础 URL */
const API_BASE_URL = "http://127.0.0.1:8000";

/** 记忆模型 */
export interface MemoryItem {
  id: string;
  workspace_id: string;
  memory_type: string;
  subject: string;
  content: string;
  status: string;
  confidence: number;
  importance: number;
  valid_from: string;
  valid_until: string | null;
  created_at: string;
  updated_at: string;
  source_count: number;
}

/** 创建记忆请求 */
export interface MemoryCreate {
  workspace_id: string;
  memory_type: string;
  subject: string;
  content: string;
  confidence?: number;
  importance?: number;
}

/** 更新记忆请求 */
export interface MemoryUpdate {
  subject?: string;
  content?: string;
  status?: string;
  confidence?: number;
  importance?: number;
}

/** 获取记忆列表 */
async function fetchMemories(params?: {
  workspace_id?: string;
  memory_type?: string;
  status?: string;
  limit?: number;
  offset?: number;
}): Promise<MemoryItem[]> {
  const searchParams = new URLSearchParams();
  if (params?.workspace_id) searchParams.set("workspace_id", params.workspace_id);
  if (params?.memory_type) searchParams.set("memory_type", params.memory_type);
  if (params?.status) searchParams.set("status", params.status);
  if (params?.limit) searchParams.set("limit", params.limit.toString());
  if (params?.offset) searchParams.set("offset", params.offset.toString());

  const response = await fetch(`${API_BASE_URL}/api/memories?${searchParams}`);
  if (!response.ok) {
    throw new Error(`获取记忆失败: ${response.status}`);
  }
  return response.json();
}

/** 搜索记忆 */
async function searchMemories(params: {
  query: string;
  workspace_id?: string;
  memory_type?: string;
  status?: string;
  limit?: number;
}): Promise<MemoryItem[]> {
  const searchParams = new URLSearchParams();
  searchParams.set("query", params.query);
  if (params.workspace_id) searchParams.set("workspace_id", params.workspace_id);
  if (params.memory_type) searchParams.set("memory_type", params.memory_type);
  if (params.status) searchParams.set("status", params.status);
  if (params.limit) searchParams.set("limit", params.limit.toString());

  const response = await fetch(`${API_BASE_URL}/api/memories/search?${searchParams}`);
  if (!response.ok) {
    throw new Error(`搜索记忆失败: ${response.status}`);
  }
  return response.json();
}

/** 创建记忆 */
async function createMemory(data: MemoryCreate): Promise<MemoryItem> {
  const response = await fetch(`${API_BASE_URL}/api/memories`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!response.ok) {
    throw new Error(`创建记忆失败: ${response.status}`);
  }
  return response.json();
}

/** 更新记忆 */
async function updateMemory(id: string, data: MemoryUpdate): Promise<MemoryItem> {
  const response = await fetch(`${API_BASE_URL}/api/memories/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!response.ok) {
    throw new Error(`更新记忆失败: ${response.status}`);
  }
  return response.json();
}

/** 激活记忆 */
async function activateMemory(id: string): Promise<MemoryItem> {
  const response = await fetch(`${API_BASE_URL}/api/memories/${id}/activate`, {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error(`激活记忆失败: ${response.status}`);
  }
  return response.json();
}

/** 拒绝记忆 */
async function rejectMemory(id: string): Promise<MemoryItem> {
  const response = await fetch(`${API_BASE_URL}/api/memories/${id}/reject`, {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error(`拒绝记忆失败: ${response.status}`);
  }
  return response.json();
}

/** 删除记忆 */
async function deleteMemory(id: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/memories/${id}`, {
    method: "DELETE",
  });
  if (!response.ok) {
    throw new Error(`删除记忆失败: ${response.status}`);
  }
}

/** 获取记忆类型列表 */
async function fetchMemoryTypes(): Promise<string[]> {
  const response = await fetch(`${API_BASE_URL}/api/memories/types`);
  if (!response.ok) {
    throw new Error(`获取记忆类型失败: ${response.status}`);
  }
  return response.json();
}

/** 记忆列表查询 Hook */
export function useMemoriesQuery(params?: {
  workspace_id?: string;
  memory_type?: string;
  status?: string;
}) {
  return useQuery({
    queryKey: ["memories", params],
    queryFn: () => fetchMemories(params),
  });
}

/** 记忆搜索 Hook */
export function useSearchMemoriesQuery(params: {
  query: string;
  workspace_id?: string;
  memory_type?: string;
  status?: string;
}) {
  return useQuery({
    queryKey: ["memories", "search", params],
    queryFn: () => searchMemories(params),
    enabled: params.query.length > 0,
  });
}

/** 记忆类型查询 Hook */
export function useMemoryTypesQuery() {
  return useQuery({
    queryKey: ["memoryTypes"],
    queryFn: fetchMemoryTypes,
  });
}

/** 创建记忆 Hook */
export function useCreateMemoryMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createMemory,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["memories"] });
    },
  });
}

/** 更新记忆 Hook */
export function useUpdateMemoryMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: MemoryUpdate }) =>
      updateMemory(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["memories"] });
    },
  });
}

/** 激活记忆 Hook */
export function useActivateMemoryMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: activateMemory,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["memories"] });
    },
  });
}

/** 拒绝记忆 Hook */
export function useRejectMemoryMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: rejectMemory,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["memories"] });
    },
  });
}

/** 删除记忆 Hook */
export function useDeleteMemoryMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: deleteMemory,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["memories"] });
    },
  });
}
