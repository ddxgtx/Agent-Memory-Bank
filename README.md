# Agent Memory Bank

跨 AI 编程助手长期记忆系统

## 项目简介

Agent Memory Bank 是一个本地优先的长期记忆服务，用于在不同 AI 编程助手之间共享项目上下文和开发知识。

系统通过采集 Claude Code、Codex、Gemini CLI、OpenCode、Cursor 等编程助手的会话和开发事件，提取用户当前任务、项目事实、架构决策、编码规范、问题经验和任务状态，并通过 MCP 提供给其他 Agent，使不同 Agent 能够共享项目长期记忆。

## 核心功能

### 🤖 多 Agent 支持

- **Claude Code** - 读取 `~/.claude/projects/*.jsonl` 会话文件
- **Codex** - 读取 `~/.codex/sessions/**/*.jsonl` 会话文件
- **Gemini CLI** - 读取 `~/.gemini/tmp/*/chats/*.json` 会话文件
- **OpenCode** - 预留支持

### 🧠 记忆管理

- 自动从对话中提取记忆
- 支持 12 种记忆类型（架构决策、编码规范、任务状态等）
- 记忆置信度和重要性评分
- 候选记忆审核流程

### 🌳 记忆树形图

- 按类型分组显示记忆
- 可展开/折叠查看子记忆
- 支持搜索筛选

### 👤 用户画像

- 汇总所有平台的用户画像
- 7 个维度分析（编码风格、偏好、专业领域等）
- 全局上下文注入

### 💬 对话查看

- 查看完整对话内容
- 支持代码块渲染
- 用户/助手消息区分

### 🔗 MCP 协议

- 17 个 MCP 工具
- 支持记忆搜索、创建、更新、删除
- 全局记忆上下文注入
- 用户画像注入

## 技术栈

### 后端

- Python 3.12+
- FastAPI
- SQLAlchemy 2 (async)
- SQLite + aiosqlite
- Alembic
- Pydantic Settings
- structlog
- pytest
- Ruff
- mypy

### 前端

- React 18
- TypeScript
- Vite
- TanStack Query
- ESLint
- Vitest

### 桌面应用

- Tauri (Rust)
- 跨平台支持 (Windows/macOS/Linux)

### 包管理

- 后端: uv
- 前端: pnpm

## 目录结构

```
Agent-Memory-Bank/
├── backend/
│   ├── app/
│   │   ├── api/           # REST API
│   │   ├── adapters/      # Agent 适配器
│   │   ├── core/          # 配置、日志、异常
│   │   ├── importers/     # 文件导入器
│   │   ├── mcp/           # MCP Server
│   │   ├── models/        # SQLAlchemy 模型
│   │   ├── schemas/       # Pydantic Schema
│   │   ├── services/      # 业务服务
│   │   └── main.py        # 应用入口
│   ├── migrations/        # Alembic 迁移
│   ├── tests/             # 测试
│   └── pyproject.toml
├── dashboard/
│   ├── src/
│   │   ├── api/           # API 客户端
│   │   ├── components/    # React 组件
│   │   └── lib/           # 工具函数
│   ├── src-tauri/         # Tauri 配置
│   └── package.json
├── .github/
│   └── workflows/         # GitHub Actions
├── AGENTS.md              # 项目指导文档
├── IMPLEMENTATION_PLAN.md # 实施计划
├── TASKS.md               # 任务清单
├── .env.example           # 环境变量模板
├── .gitignore
└── README.md
```

## 环境要求

- Python 3.12+
- Node.js 20+
- pnpm 9+
- uv (Python 包管理)
- Rust (用于 Tauri 桌面应用)

### 安装 uv

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 安装 Rust

```bash
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

## 快速开始

### 后端

```bash
cd backend

# 安装依赖
uv sync

# 配置环境变量
cp ../.env.example .env
# 编辑 .env 填写配置

# 数据库迁移
uv run alembic upgrade head

# 启动开发服务器
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 前端

```bash
cd dashboard

# 安装依赖
pnpm install

# 启动开发服务器
pnpm dev
```

### 桌面应用

```bash
cd dashboard

# 开发模式
pnpm tauri dev

# 构建安装包
pnpm tauri build
```

## 数据库迁移

```bash
cd backend

# 生成迁移
uv run alembic revision --autogenerate -m "描述"

# 执行迁移
uv run alembic upgrade head

# 回滚迁移
uv run alembic downgrade -1
```

## 测试与代码检查

### 后端

```bash
cd backend

# 代码检查
uv run ruff check .

# 类型检查
uv run mypy app

# 运行测试
uv run pytest
```

### 前端

```bash
cd dashboard

# 代码检查
pnpm lint

# 运行测试
pnpm test

# 构建
pnpm build
```

## MCP 工具

| 工具 | 功能 |
|------|------|
| `memory_search` | 搜索记忆 |
| `memory_get` | 获取记忆详情 |
| `memory_context` | 获取项目上下文 |
| `memory_remember` | 创建新记忆 |
| `memory_update` | 更新记忆 |
| `memory_forget` | 删除记忆 |
| `memory_feedback` | 提供记忆反馈 |
| `memory_history` | 获取记忆历史 |
| `agent_scan` | 扫描所有 Agent 会话 |
| `agent_read` | 读取指定 Agent 会话 |
| `agent_list` | 列出支持的 Agent |
| `global_memory_context` | 获取全局记忆上下文 |
| `global_memory_inject` | 注入全局记忆到消息 |
| `memory_promote` | 提升候选记忆为活跃 |
| `memory_demote` | 降级活跃记忆为候选 |
| `user_profile` | 获取用户画像 |
| `user_profile_context` | 获取用户画像上下文 |
| `user_profile_inject` | 注入用户画像到消息 |

## 记忆类型

| 类型 | 说明 |
|------|------|
| `project_fact` | 项目技术栈、目录和模块事实 |
| `architecture_decision` | 架构与技术选型决定 |
| `coding_convention` | 编码、测试和提交规范 |
| `task_state` | 当前任务、进度和待办 |
| `bug_solution` | 已验证的问题解决方案 |
| `failed_attempt` | 已尝试但失败的方案 |
| `environment_constraint` | 系统、环境和版本限制 |
| `user_preference` | 用户长期开发偏好 |
| `workflow` | 可复用开发流程 |
| `dependency` | 依赖版本和兼容信息 |
| `security_rule` | 安全和权限要求 |
| `repository_knowledge` | 文件、模块和代码关系 |

## CI

项目使用 GitHub Actions 进行持续集成，每次推送和 PR 都会自动运行后端和前端的完整检查流程。

## 许可证

MIT License
