import { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import "./MemoryTree.css";

const API_BASE_URL = "http://127.0.0.1:8000";

/** 记忆节点 */
interface MemoryNode {
  id: string;
  memory_type: string;
  subject: string;
  content: string;
  confidence: number;
  importance: number;
  status: string;
  children: MemoryNode[];
  expanded?: boolean;
}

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

/** 获取记忆列表 */
async function fetchMemories(): Promise<any[]> {
  const response = await fetch(`${API_BASE_URL}/api/memories`);
  if (!response.ok) {
    throw new Error("获取记忆失败");
  }
  return response.json();
}

/** 构建记忆树 */
function buildMemoryTree(memories: any[]): MemoryNode[] {
  // 按类型分组
  const byType: Record<string, any[]> = {};
  memories.forEach((m) => {
    if (!byType[m.memory_type]) {
      byType[m.memory_type] = [];
    }
    byType[m.memory_type].push(m);
  });

  // 构建树结构
  const tree: MemoryNode[] = [];
  Object.entries(byType).forEach(([type, items]) => {
    const typeNode: MemoryNode = {
      id: `type-${type}`,
      memory_type: type,
      subject: MEMORY_TYPE_CONFIG[type]?.label || type,
      content: "",
      confidence: 0,
      importance: 0,
      status: "active",
      children: items.map((item) => ({
        id: item.id,
        memory_type: item.memory_type,
        subject: item.subject,
        content: item.content,
        confidence: item.confidence,
        importance: item.importance,
        status: item.status,
        children: [],
      })),
      expanded: false,
    };
    tree.push(typeNode);
  });

  // 按重要性排序
  tree.sort((a, b) => {
    const aMax = Math.max(...a.children.map((c) => c.importance));
    const bMax = Math.max(...b.children.map((c) => c.importance));
    return bMax - aMax;
  });

  return tree;
}

/** 记忆树形图组件 */
export function MemoryTree() {
  const [tree, setTree] = useState<MemoryNode[]>([]);
  const [selectedNode, setSelectedNode] = useState<MemoryNode | null>(null);
  const [searchQuery, setSearchQuery] = useState("");

  const { data: memories, isLoading } = useQuery({
    queryKey: ["memories"],
    queryFn: fetchMemories,
  });

  useEffect(() => {
    if (memories) {
      setTree(buildMemoryTree(memories));
    }
  }, [memories]);

  const toggleNode = (nodeId: string) => {
    setTree((prev) =>
      prev.map((node) =>
        node.id === nodeId
          ? { ...node, expanded: !node.expanded }
          : node
      )
    );
  };

  const expandAll = () => {
    setTree((prev) => prev.map((node) => ({ ...node, expanded: true })));
  };

  const collapseAll = () => {
    setTree((prev) => prev.map((node) => ({ ...node, expanded: false })));
  };

  const filteredTree = searchQuery
    ? tree
        .map((node) => ({
          ...node,
          children: node.children.filter(
            (child) =>
              child.subject.toLowerCase().includes(searchQuery.toLowerCase()) ||
              child.content.toLowerCase().includes(searchQuery.toLowerCase())
          ),
        }))
        .filter((node) => node.children.length > 0)
    : tree;

  return (
    <div className="memory-tree">
      {/* 工具栏 */}
      <div className="tree-toolbar">
        <input
          type="text"
          placeholder="搜索记忆..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="tree-search"
        />
        <div className="tree-actions">
          <button className="btn btn-sm btn-secondary" onClick={expandAll}>
            展开全部
          </button>
          <button className="btn btn-sm btn-secondary" onClick={collapseAll}>
            折叠全部
          </button>
        </div>
      </div>

      {/* 树形图 */}
      <div className="tree-container">
        {isLoading ? (
          <div className="tree-loading">正在加载记忆树...</div>
        ) : filteredTree.length > 0 ? (
          <div className="tree-nodes">
            {filteredTree.map((node) => (
              <TreeNode
                key={node.id}
                node={node}
                level={0}
                onToggle={toggleNode}
                onSelect={setSelectedNode}
                isSelected={selectedNode?.id === node.id}
              />
            ))}
          </div>
        ) : (
          <div className="tree-empty">
            <span className="empty-icon">🌳</span>
            <p>暂无记忆数据</p>
            <p className="empty-hint">使用 Agent 扫描功能提取记忆</p>
          </div>
        )}
      </div>

      {/* 节点详情 */}
      {selectedNode && selectedNode.content && (
        <div className="node-detail">
          <div className="detail-header">
            <span
              className="detail-type"
              style={{ background: MEMORY_TYPE_CONFIG[selectedNode.memory_type]?.color || "#6b7280" }}
            >
              {MEMORY_TYPE_CONFIG[selectedNode.memory_type]?.icon || "❓"}{" "}
              {MEMORY_TYPE_CONFIG[selectedNode.memory_type]?.label || selectedNode.memory_type}
            </span>
            <button className="btn-close" onClick={() => setSelectedNode(null)}>
              ×
            </button>
          </div>
          <h4 className="detail-subject">{selectedNode.subject}</h4>
          <p className="detail-content">{selectedNode.content}</p>
          <div className="detail-meta">
            <span>置信度: {Math.round(selectedNode.confidence * 100)}%</span>
            <span>重要性: {Math.round(selectedNode.importance * 100)}%</span>
            <span className={`status-badge ${selectedNode.status}`}>
              {selectedNode.status === "active" ? "活跃" : selectedNode.status === "candidate" ? "候选" : selectedNode.status}
            </span>
          </div>
        </div>
      )}
    </div>
  );
}

/** 树节点组件 */
function TreeNode({
  node,
  level,
  onToggle,
  onSelect,
  isSelected,
}: {
  node: MemoryNode;
  level: number;
  onToggle: (id: string) => void;
  onSelect: (node: MemoryNode) => void;
  isSelected: boolean;
}) {
  const config = MEMORY_TYPE_CONFIG[node.memory_type] || {
    label: node.memory_type,
    color: "#6b7280",
    icon: "❓",
  };

  const hasChildren = node.children.length > 0;

  return (
    <div className="tree-node" style={{ marginLeft: `${level * 24}px` }}>
      <div
        className={`node-row ${isSelected ? "selected" : ""} ${hasChildren ? "has-children" : ""}`}
        onClick={() => {
          if (hasChildren) {
            onToggle(node.id);
          }
          onSelect(node);
        }}
      >
        {hasChildren && (
          <span className={`node-toggle ${node.expanded ? "expanded" : ""}`}>
            ▶
          </span>
        )}
        {!hasChildren && <span className="node-spacer" />}

        <span className="node-icon" style={{ color: config.color }}>
          {config.icon}
        </span>

        <span className="node-label">
          {hasChildren ? config.label : node.subject}
        </span>

        {hasChildren && (
          <span className="node-count">{node.children.length}</span>
        )}

        {!hasChildren && (
          <span className={`node-status ${node.status}`}>
            {node.status === "active" ? "●" : node.status === "candidate" ? "○" : "◌"}
          </span>
        )}
      </div>

      {hasChildren && node.expanded && (
        <div className="node-children">
          {node.children.map((child) => (
            <TreeNode
              key={child.id}
              node={child}
              level={level + 1}
              onToggle={onToggle}
              onSelect={onSelect}
              isSelected={false}
            />
          ))}
        </div>
      )}
    </div>
  );
}
