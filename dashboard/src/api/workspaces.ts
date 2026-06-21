/** 工作空间 API 客户端 */

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

/** 后端 API 基础 URL */
const API_BASE_URL = "http://127.0.0.1:8000";

/** 工作空间模型 */
export interface Workspace {
  id: string;
  name: string;
  root_path: string;
  description: string;
  created_at: string;
  updated_at: string;
}

/** 创建工作空间请求 */
export interface WorkspaceCreate {
  name: string;
  root_path: string;
  description?: string;
}

/** 更新工作空间请求 */
export interface WorkspaceUpdate {
  name?: string;
  description?: string;
}

/** 获取工作空间列表 */
async function fetchWorkspaces(): Promise<Workspace[]> {
  const response = await fetch(`${API_BASE_URL}/api/workspaces`);
  if (!response.ok) {
    throw new Error(`获取工作空间失败: ${response.status}`);
  }
  return response.json();
}

/** 创建工作空间 */
async function createWorkspace(data: WorkspaceCreate): Promise<Workspace> {
  const response = await fetch(`${API_BASE_URL}/api/workspaces`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!response.ok) {
    throw new Error(`创建工作空间失败: ${response.status}`);
  }
  return response.json();
}

/** 更新工作空间 */
async function updateWorkspace(id: string, data: WorkspaceUpdate): Promise<Workspace> {
  const response = await fetch(`${API_BASE_URL}/api/workspaces/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!response.ok) {
    throw new Error(`更新工作空间失败: ${response.status}`);
  }
  return response.json();
}

/** 删除工作空间 */
async function deleteWorkspace(id: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/workspaces/${id}`, {
    method: "DELETE",
  });
  if (!response.ok) {
    throw new Error(`删除工作空间失败: ${response.status}`);
  }
}

/** 工作空间列表查询 Hook */
export function useWorkspacesQuery() {
  return useQuery({
    queryKey: ["workspaces"],
    queryFn: fetchWorkspaces,
  });
}

/** 创建工作空间 Hook */
export function useCreateWorkspaceMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createWorkspace,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["workspaces"] });
    },
  });
}

/** 更新工作空间 Hook */
export function useUpdateWorkspaceMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: WorkspaceUpdate }) =>
      updateWorkspace(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["workspaces"] });
    },
  });
}

/** 删除工作空间 Hook */
export function useDeleteWorkspaceMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: deleteWorkspace,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["workspaces"] });
    },
  });
}
