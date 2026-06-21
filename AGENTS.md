# AGENTS.md

## 1. 项目名称

Agent-Memory-Bank

中文名称：跨 AI 编程助手长期记忆系统。

---

## 2. 项目目标

Agent-Memory-Bank 是一个独立运行的本地长期记忆服务。

系统通过 Hook、Plugin、MCP、本地会话文件解析和手动导入等方式，采集不同 AI 编程助手的对话与开发事件，从中提取：

* 用户当前正在进行的任务；
* 已完成和待完成的工作；
* 项目技术栈；
* 架构决策；
* 编码规范；
* 文件修改记录；
* 测试结果；
* 已解决问题；
* 失败方案；
* 环境和部署约束。

这些信息经过过滤、压缩、去重、审核和版本管理后，保存为项目长期记忆。

当用户切换到另一个 AI 编程助手时，新的 Agent 可以通过 MCP 或启动上下文获取相关记忆，从而知道：

* 用户当前在哪个项目工作；
* 正在完成什么任务；
* 上一个 Agent 做了什么；
* 哪些内容已经完成；
* 哪些内容仍未完成；
* 当前必须遵守哪些项目约束。

---

## 3. 系统工作原理

Agent-Memory-Bank 不会修改 Claude、Codex 或其他模型内部的记忆。

正确工作方式是：

```text
Agent A 产生开发对话和操作事件
        ↓
Adapter 采集并转换为统一事件
        ↓
Agent-Memory-Bank 提取长期记忆
        ↓
记忆保存在本地数据库
        ↓
Agent B 通过 MCP 或上下文文件获取相关记忆
        ↓
Agent B 继续之前的工作
```

多个 Agent 共享的是 Agent-Memory-Bank 中保存的外部记忆，而不是模型厂商内部的私人记忆。

---

## 4. 重要能力边界

系统不能使用一种方法读取所有 AI 编程助手。

不同 Agent 必须使用不同 Adapter 接入：

| Agent       | 主要接入方式              |
| ----------- | ------------------- |
| Claude Code | Hook、Transcript、MCP |
| OpenCode    | Plugin、事件监听、MCP     |
| Gemini CLI  | 本地会话导入、MCP          |
| Codex       | MCP、本地会话导入、启动上下文    |
| Cursor      | MCP、规则文件、可用的本地会话导入  |
| Antigravity | MCP、SDK 或公开接口       |
| OpenClaw    | Memory Provider、MCP |
| Hermes      | Memory Provider、MCP |

如果某个 Agent 没有公开 Hook、插件、会话文件或导出接口，则不能承诺自动读取其全部历史。

系统必须采用可扩展 Adapter 架构，不得宣称无需适配即可读取任意 Agent。

---

## 5. 第一版核心闭环

第一版必须优先实现以下闭环：

```text
Claude Code 会话
        ↓
Claude Code Hook 实时采集
        ↓
统一 AgentEvent
        ↓
生成会话摘要和候选记忆
        ↓
用户审核并激活记忆
        ↓
保存到 SQLite
        ↓
MCP memory_context 检索项目状态
        ↓
另一个支持 MCP 的 Agent 获取上下文
```

第一版验收示例：

1. 用户在 Claude Code 中开发登录模块；
2. Claude Code 修改文件并运行测试；
3. 会话结束后，系统生成以下记忆：

```text
当前项目：安全管理系统
当前任务：开发登录模块
已经完成：验证码、登录接口、Redis 会话
正在进行：Token 续期
尚未完成：单端登录、修改密码后强制下线
重要约束：Redis 主要用于验证码和会话
相关文件：AuthService.java、RedisConfig.java
```

4. 用户打开另一个支持 MCP 的 Agent；
5. 新 Agent 调用 `memory_context`；
6. 新 Agent能够知道用户正在做什么并继续任务。

---

## 6. MVP 支持范围

第一版原生支持：

* Claude Code 实时事件采集；
* 通用 MCP Server；
* JSON、JSONL、Markdown 历史记录导入；
* SQLite 本地存储；
* SQLite FTS5 全文检索；
* 候选记忆提取；
* 用户审核；
* 项目上下文生成；
* 隐私路径排除；
* 敏感信息过滤；
* 基础记忆管理界面。

第一版通过 MCP 向以下客户端提供共享记忆：

* Claude Code；
* Codex；
* OpenCode；
* Gemini CLI；
* 其他支持 MCP 的客户端。

通过 MCP 接入不代表已经能够自动读取该客户端的完整历史记录。

---

## 7. 第一版不实现的内容

MVP 阶段禁止实现：

* 同时原生适配全部 Agent；
* 多 Agent 桌面调度；
* 虚拟终端；
* 完整代码编辑器；
* Git Worktree 管理；
* 自动合并代码；
* 团队多人协作；
* 云端同步；
* 复杂知识图谱；
* 自主规划和自主编码 Agent；
* 无审核自动激活所有记忆。

上述内容属于后续版本或 Agent-Workspace 项目。

---

## 8. 技术栈

### 后端

* Python 3.12
* FastAPI
* Pydantic
* SQLAlchemy 2
* Alembic
* SQLite
* SQLite FTS5
* pytest
* Ruff
* mypy

### 管理界面

* React
* TypeScript
* Vite
* TanStack Query
* Vitest

### Agent 接入

* Model Context Protocol
* Claude Code Hooks
* Agent Adapter
* JSON、JSONL、Markdown 导入

### 包管理

* Python 使用 `uv`
* 前端使用 `pnpm`

MVP 阶段不引入：

* Redis；
* Celery；
* PostgreSQL；
* 独立向量数据库；
* 微服务架构。

---

## 9. 项目目录结构

```text
agent-memory-bank/
├── backend/
│   ├── app/
│   │   ├── api/                 # REST API
│   │   ├── adapters/            # Agent Adapter 接口
│   │   ├── context/             # 上下文生成
│   │   ├── core/                # 配置、日志和异常
│   │   ├── events/              # 统一事件处理
│   │   ├── extraction/          # 摘要和记忆提取
│   │   ├── governance/          # 去重、更新和冲突治理
│   │   ├── importers/           # 历史记录导入
│   │   ├── mcp/                 # MCP Server
│   │   ├── models/              # SQLAlchemy 模型
│   │   ├── privacy/             # 隐私过滤
│   │   ├── retrieval/           # 记忆检索
│   │   ├── schemas/             # Pydantic Schema
│   │   ├── services/            # 业务服务
│   │   ├── storage/             # 数据访问
│   │   └── main.py
│   ├── migrations/
│   ├── tests/
│   └── pyproject.toml
├── adapters/
│   ├── claude-code/
│   │   ├── hooks/
│   │   └── installer/
│   ├── opencode/
│   ├── gemini-cli/
│   ├── codex/
│   ├── cursor/
│   └── shared/
├── dashboard/
├── cli/
├── benchmark/
├── docs/
│   ├── adapters/
│   ├── architecture/
│   ├── privacy/
│   └── api/
├── AGENTS.md
├── IMPLEMENTATION_PLAN.md
├── TASKS.md
├── .env.example
└── README.md
```

没有明确必要时，不得增加新的顶层目录。

---

## 10. 核心数据模型

### Workspace

表示一个项目工作空间。

主要字段：

* `id`
* `name`
* `root_path`
* `created_at`
* `updated_at`

### Repository

表示工作空间中的 Git 仓库。

主要字段：

* `id`
* `workspace_id`
* `name`
* `root_path`
* `remote_url`
* `current_branch`

### AgentSession

表示一次 Agent 会话。

主要字段：

* `id`
* `workspace_id`
* `repository_id`
* `agent_type`
* `external_session_id`
* `started_at`
* `ended_at`
* `summary`
* `status`

### AgentEvent

表示标准化后的开发事件。

主要字段：

* `id`
* `session_id`
* `event_type`
* `content`
* `tool_name`
* `command`
* `file_paths`
* `metadata`
* `occurred_at`
* `idempotency_key`

### MemoryItem

表示一条长期记忆。

主要字段：

* `id`
* `workspace_id`
* `repository_id`
* `memory_type`
* `subject`
* `content`
* `status`
* `confidence`
* `importance`
* `valid_from`
* `valid_until`
* `created_at`
* `updated_at`

### MemorySource

记录记忆的来源。

主要字段：

* `memory_id`
* `event_id`
* `session_id`
* `agent_type`
* `source_excerpt`
* `file_path`
* `commit_hash`

### MemoryRevision

记录记忆历史版本。

### AuditLog

记录审核、修改、删除和冲突处理操作。

---

## 11. 用户当前任务记忆

系统必须将“用户正在做什么”作为独立重点能力实现。

使用 `task_state` 类型记忆保存：

```json
{
  "memory_type": "task_state",
  "content": "用户正在开发 Agent-Memory-Bank 的核心数据模型。",
  "current_stage": "Sprint 1",
  "completed": [
    "FastAPI 基础工程",
    "SQLite 配置",
    "健康检查接口"
  ],
  "in_progress": [
    "AgentEvent 模型",
    "MemoryItem 模型"
  ],
  "pending": [
    "MemorySource 模型",
    "数据库 Migration",
    "模型单元测试"
  ],
  "related_files": [
    "backend/app/models/agent_event.py",
    "backend/app/models/memory_item.py"
  ]
}
```

同一项目中新的 `task_state` 应更新或替代旧状态，不得无限生成重复记录。

---

## 12. 记忆类型

第一版使用以下类型：

```text
project_fact
architecture_decision
coding_convention
task_state
bug_solution
failed_attempt
environment_constraint
user_preference
workflow
dependency
security_rule
repository_knowledge
```

各类型含义：

| 类型                       | 说明            |
| ------------------------ | ------------- |
| `project_fact`           | 项目技术栈、目录和模块事实 |
| `architecture_decision`  | 架构与技术选型决定     |
| `coding_convention`      | 编码、测试和提交规范    |
| `task_state`             | 当前任务、进度和待办    |
| `bug_solution`           | 已验证的问题解决方案    |
| `failed_attempt`         | 已尝试但失败的方案     |
| `environment_constraint` | 系统、环境和版本限制    |
| `user_preference`        | 用户长期开发偏好      |
| `workflow`               | 可复用开发流程       |
| `dependency`             | 依赖版本和兼容信息     |
| `security_rule`          | 安全和权限要求       |
| `repository_knowledge`   | 文件、模块和代码关系    |

---

## 13. 记忆状态

```text
candidate
active
superseded
conflicted
stale
rejected
retracted
deleted
```

规则：

1. 自动提取的记忆默认是 `candidate`；
2. 用户审核后才能变为 `active`；
3. 已验证工具结果可根据配置自动激活；
4. 新任务状态应替代旧任务状态；
5. 旧记忆不直接删除，应标记为 `superseded`；
6. 互相矛盾的记忆标记为 `conflicted`；
7. `deleted`、`rejected` 和 `retracted` 不参与检索；
8. Agent 的未经验证推测不得自动成为有效记忆。

---

## 14. 统一事件类型

所有 Adapter 必须输出统一 AgentEvent。

```text
session.started
session.ended
session.compacted

user.prompt
assistant.message

tool.started
tool.completed
tool.failed

file.read
file.created
file.modified
file.deleted

command.executed
command.failed

test.started
test.passed
test.failed

git.commit

task.started
task.updated
task.completed

agent.error
agent.waiting
```

每个事件必须具有：

* 唯一 ID；
* Agent 类型；
* 会话 ID；
* Workspace ID；
* Repository ID；
* 事件类型；
* 时间；
* 幂等键；
* 原始来源标识；
* 相关文件；
* 扩展元数据。

重复提交同一事件时，不得生成重复记录。

---

## 15. 记忆提取规则

系统不得把所有聊天内容都变成长期记忆。

优先提取：

* 用户明确做出的决定；
* 当前任务和进度；
* 已验证的项目事实；
* 工具执行结果；
* 测试结果；
* Git Commit；
* 文件修改结论；
* 编码约束；
* 问题解决方案；
* 失败方案及失败原因。

不得保存为长期记忆：

* 普通寒暄；
* 重复确认；
* 大段无价值日志；
* 未验证的模型推测；
* 完整密钥和密码；
* 与项目无关的临时内容；
* 大段重复代码；
* 已存在且完全相同的内容。

可信度优先级：

```text
代码和测试结果
> 工具执行结果
> Git Commit
> 用户明确决定
> 用户描述的项目事实
> Agent 对代码的总结
> Agent 建议
> Agent 推测
```

---

## 16. 记忆检索规则

检索流程：

```text
当前用户提示
+ Workspace
+ Repository
+ 当前分支
+ 当前任务
+ 当前文件
        ↓
项目范围过滤
        ↓
SQLite FTS5 召回
        ↓
可选语义检索
        ↓
相关性重排序
        ↓
状态和可信度过滤
        ↓
Token 预算压缩
        ↓
生成 Agent 上下文
```

检索优先级：

1. 当前项目；
2. 当前任务；
3. 当前分支；
4. 用户明确约束；
5. 已验证架构决策；
6. 当前文件相关记忆；
7. 失败方案；
8. 最近任务状态；
9. 用户一般偏好。

默认禁止跨项目返回记忆。

---

## 17. MCP 工具

第一版实现：

```text
memory_search
memory_get
memory_context
memory_remember
memory_update
memory_forget
memory_feedback
memory_history
```

其中 `memory_context` 必须能够返回：

```text
项目名称
当前开发阶段
当前任务
已经完成
正在进行
尚未完成
重要架构决策
项目约束
相关问题和失败方案
相关文件
```

MCP 工具必须使用严格的数据结构和参数校验。

---

## 18. 隐私规则

默认排除：

```text
.env
.env.*
*.pem
*.key
*.p12
*.pfx
credentials.*
secrets.*
.git/
node_modules/
dist/
build/
target/
```

检测并脱敏：

* API Key；
* Access Token；
* 密码；
* Cookie；
* JWT；
* 私钥；
* 数据库连接字符串；
* 云服务凭证；
* 疑似密钥的高熵字符串。

敏感内容不得进入：

* MemoryItem；
* FTS5；
* 上下文注入文件；
* 日志；
* 错误响应。

---

## 19. 编码规则

1. 先完成最小闭环；
2. 每次只执行一个 Sprint；
3. Adapter 与 Memory Core 必须解耦；
4. 客户端私有格式只能存在于对应 Adapter；
5. 所有数据库变更必须使用 Alembic；
6. 所有事件写入必须支持幂等；
7. 所有公共 Python 函数必须使用类型标注；
8. 禁止静默吞掉异常；
9. 内部时间统一使用 UTC；
10. 禁止记录完整环境变量；
11. 禁止修改无关代码；
12. 禁止提前实现未来功能；
13. 禁止为了适配某个 Agent 修改核心领域模型；
14. Memory Bank 服务异常时不得阻止原 Agent 正常运行；
15. 重要决策必须写入文档或审计记录。

---

## 20. 测试要求

后端完成任务前运行：

```bash
uv run ruff check .
uv run mypy app
uv run pytest
```

前端完成任务前运行：

```bash
pnpm lint
pnpm test
pnpm build
```

必须测试：

* 重复事件写入；
* Workspace 隔离；
* 任务状态更新；
* 记忆来源追踪；
* 记忆审核；
* 去重；
* 新旧记忆替代；
* 冲突识别；
* FTS5 检索；
* Token 预算；
* 敏感信息过滤；
* MCP 参数验证；
* Memory Bank 不可用时 Adapter 降级。

---

## 21. Agent 执行流程

编码前：

1. 阅读 `AGENTS.md`；
2. 阅读 `IMPLEMENTATION_PLAN.md`；
3. 阅读 `TASKS.md`；
4. 检查现有代码；
5. 只选择当前 Sprint 的任务；
6. 不得提前实施后续阶段。

编码后必须报告：

* 新增和修改文件；
* 实现内容；
* 数据库变化；
* 执行命令；
* 测试结果；
* 构建结果；
* 未解决问题；
* `TASKS.md` 更新情况；
* 推荐的下一项任务。
