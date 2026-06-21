# TASKS.md

## 当前目标

完成 Agent-Memory-Bank 的最小可运行闭环：

```text
手动导入测试会话
→ 统一 AgentEvent
→ 生成当前任务状态
→ 保存候选记忆
→ 用户审核
→ MCP 查询项目上下文
→ Claude Code Hook 自动采集
```

---

## 任务执行规则

1. 必须按照 Sprint 顺序执行；
2. 同一时间只能执行一个 Sprint；
3. 当前 Sprint 验收前不得执行下一 Sprint；
4. 每个功能必须具有测试；
5. 不得提前接入全部 Agent；
6. 不得修改与当前任务无关的模块；
7. 完成后必须更新本文件；
8. 测试不通过时不得标记完成。

---

## Sprint 0：基础工程

* [x] 创建项目目录结构
* [x] 使用 `uv` 初始化 FastAPI 后端
* [x] 配置 Pydantic Settings
* [x] 配置 SQLite
* [x] 配置 SQLAlchemy 2
* [x] 配置 Alembic
* [x] 添加 `/health` 接口
* [x] 配置结构化日志
* [x] 配置 Ruff
* [x] 配置 mypy
* [x] 配置 pytest
* [x] 使用 `pnpm` 初始化 React 管理端
* [x] 配置前端 lint
* [x] 配置前端 test
* [x] 配置前端 build
* [x] 编写 README
* [x] 添加 GitHub Actions CI

### Sprint 0 验收

* [x] 后端可以启动
* [x] 前端可以启动
* [x] `/health` 返回成功
* [x] Migration 可以执行
* [x] 后端测试通过
* [x] 前端构建通过
* [ ] CI 通过（需在 GitHub 仓库中验证）

### Sprint 0 遗留问题

* uv 未在系统 PATH 中，后端命令需使用 .venv/Scripts/ 直接路径执行

---

## Sprint 1：核心数据模型

* [ ] 实现 Workspace
* [ ] 实现 Repository
* [ ] 实现 AgentSession
* [ ] 实现 AgentEvent
* [ ] 实现 AgentEvent 幂等键
* [ ] 实现 MemoryItem
* [ ] 实现 MemorySource
* [ ] 实现 MemoryRevision
* [ ] 实现 AuditLog
* [ ] 创建数据库 Migration
* [ ] 添加模型测试
* [ ] 添加关系约束测试
* [ ] 添加 Workspace 隔离测试

### Sprint 1 验收

* [ ] 数据库可以正常创建
* [ ] 模型关系正确
* [ ] 重复幂等键不能重复写入
* [ ] 记忆能够关联来源事件
* [ ] 不同 Workspace 数据相互隔离

---

## Sprint 2：事件导入与标准化

* [ ] 定义 AgentEvent Schema
* [ ] 定义 Adapter 接口
* [ ] 实现 JSON 导入器
* [ ] 实现 JSONL 导入器
* [ ] 实现 Markdown 导入器
* [ ] 实现消息角色转换
* [ ] 实现时间字段转换
* [ ] 实现重复导入防护
* [ ] 实现导入结果报告
* [ ] 添加无效数据测试
* [ ] 添加重复导入测试

### Sprint 2 验收

* [ ] 测试会话可以导入
* [ ] 所有记录转换为统一 AgentEvent
* [ ] 重复导入不产生重复记录
* [ ] 无效记录被跳过并报告

---

## Sprint 3：当前任务识别

* [ ] 实现 Session Summary
* [ ] 提取当前任务
* [ ] 提取已经完成事项
* [ ] 提取正在进行事项
* [ ] 提取尚未完成事项
* [ ] 提取修改文件
* [ ] 提取测试结果
* [ ] 提取阻塞问题
* [ ] 生成 `task_state` 候选记忆
* [ ] 实现任务状态更新
* [ ] 实现旧任务状态替代
* [ ] 添加任务识别测试集

### Sprint 3 验收

系统可以输出：

* [ ] 当前项目
* [ ] 当前任务
* [ ] 已完成
* [ ] 正在进行
* [ ] 尚未完成
* [ ] 相关文件
* [ ] 测试结果
* [ ] 阻塞问题

---

## Sprint 4：长期记忆治理

* [ ] 实现候选记忆创建
* [ ] 实现记忆类型识别
* [ ] 实现来源绑定
* [ ] 实现记忆审核
* [ ] 实现记忆拒绝
* [ ] 实现重复记忆检测
* [ ] 实现记忆合并
* [ ] 实现新记忆替代旧记忆
* [ ] 实现冲突检测
* [ ] 实现记忆修改历史
* [ ] 实现审计日志
* [ ] 添加治理测试

### Sprint 4 验收

* [ ] 自动记忆默认是 candidate
* [ ] 每条记忆可以查看来源
* [ ] 重复事实不会重复激活
* [ ] 新事实可以替代旧事实
* [ ] 冲突进入审核列表

---

## Sprint 5：检索与上下文生成

* [ ] 创建 SQLite FTS5 索引
* [ ] 实现关键词检索
* [ ] 实现 Workspace 过滤
* [ ] 实现 Repository 过滤
* [ ] 实现分支过滤
* [ ] 实现状态过滤
* [ ] 实现排序规则
* [ ] 实现 Context Builder
* [ ] 实现 Token 预算控制
* [ ] 实现上下文预览 API
* [ ] 添加跨项目隔离测试
* [ ] 添加检索评测数据

### Sprint 5 验收

* [ ] 默认不返回其他项目记忆
* [ ] 可以查询当前任务
* [ ] 可以查询架构决策
* [ ] 可以查询失败方案
* [ ] 上下文不超过 Token 预算
* [ ] 无效状态记忆不会被返回

---

## Sprint 6：MCP Server

* [ ] 实现 MCP Server
* [ ] 实现 `memory_search`
* [ ] 实现 `memory_get`
* [ ] 实现 `memory_context`
* [ ] 实现 `memory_remember`
* [ ] 实现 `memory_update`
* [ ] 实现 `memory_forget`
* [ ] 实现 `memory_feedback`
* [ ] 实现 `memory_history`
* [ ] 添加参数验证
* [ ] 添加权限和项目隔离测试
* [ ] 使用 MCP Inspector 验证

### Sprint 6 验收

另一个 MCP 客户端可以获得：

* [ ] 当前项目
* [ ] 当前任务
* [ ] 已完成事项
* [ ] 正在进行事项
* [ ] 待完成事项
* [ ] 项目约束
* [ ] 相关历史记忆

---

## Sprint 7：Claude Code Adapter

* [ ] 编写 Hook 安装器
* [ ] 采集 `session.started`
* [ ] 采集 `user.prompt`
* [ ] 采集工具执行事件
* [ ] 采集文件修改事件
* [ ] 采集命令结果
* [ ] 采集 `session.ended`
* [ ] 实现事件本地缓存
* [ ] 实现失败重试
* [ ] 实现幂等写入
* [ ] 实现 SessionStart 上下文
* [ ] 实现 SessionEnd 记忆提取
* [ ] 实现 Memory Bank 不可用时降级
* [ ] 添加端到端测试

### Sprint 7 验收

* [ ] Claude Code 会话可以自动采集
* [ ] 会话结束后生成任务状态
* [ ] 会话结束后生成候选记忆
* [ ] 新会话可以获得历史上下文
* [ ] Memory Bank 故障不影响 Claude Code
* [ ] 敏感内容不会进入数据库

---

## Sprint 8：管理界面

* [ ] 实现 Workspace 列表
* [ ] 实现项目概览
* [ ] 实现当前任务面板
* [ ] 实现会话列表
* [ ] 实现记忆流
* [ ] 实现候选记忆审核
* [ ] 实现记忆详情
* [ ] 实现冲突处理
* [ ] 实现历史版本
* [ ] 实现隐私设置
* [ ] 实现审计日志
* [ ] 添加前端测试

---

## Sprint 9：其他 Agent 接入

### OpenCode

* [ ] 调研官方插件能力
* [ ] 实现事件采集
* [ ] 实现上下文使用
* [ ] 添加契约测试

### Codex

* [ ] 实现 MCP 使用
* [ ] 调研本地会话格式
* [ ] 实现历史增量导入
* [ ] 添加契约测试

### Gemini CLI

* [ ] 实现 MCP 使用
* [ ] 调研本地会话格式
* [ ] 实现历史导入
* [ ] 添加契约测试

### Cursor

* [ ] 实现 MCP 使用
* [ ] 实现规则文件上下文
* [ ] 调研可用历史导入方式
* [ ] 添加契约测试

其他 Agent 在上述功能稳定后再添加。

---

# 第一次交给开发 Agent 的指令

请先阅读：

* `AGENTS.md`
* `IMPLEMENTATION_PLAN.md`
* `TASKS.md`

本次只执行 `Sprint 0：基础工程`。

要求：

1. 使用 Python 3.12；
2. 使用 `uv` 管理后端依赖；
3. 使用 FastAPI；
4. 使用 SQLAlchemy 2 和 SQLite；
5. 完成 Alembic 初始化；
6. 添加 `/health` 接口；
7. 配置 Ruff、mypy 和 pytest；
8. 使用 `pnpm` 初始化 React、TypeScript 和 Vite；
9. 配置前端 lint、test 和 build；
10. 添加 README 和基础 GitHub Actions；
11. 不得实现数据库业务模型；
12. 不得实现记忆提取；
13. 不得实现 MCP；
14. 不得实现 Claude Code Hook；
15. 不得引入 Redis、Celery、PostgreSQL 或向量数据库；
16. 完成后运行所有可执行检查；
17. 根据真实完成情况更新 `TASKS.md`。

完成后报告：

* 创建和修改的文件；
* 最终目录结构；
* 安装的依赖；
* 执行过的命令；
* 测试结果；
* 构建结果；
* 未解决问题；
* 下一步建议。

---

# 第二次交给开发 Agent 的指令

仅在 Sprint 0 全部验收通过后执行。

请执行 `Sprint 1：核心数据模型`。

要求：

1. 实现 Workspace；
2. 实现 Repository；
3. 实现 AgentSession；
4. 实现 AgentEvent；
5. 实现 MemoryItem；
6. 实现 MemorySource；
7. 实现 MemoryRevision；
8. 实现 AuditLog；
9. 为 AgentEvent 增加唯一幂等键；
10. 使用 Alembic 创建 Migration；
11. 添加模型和关系测试；
12. 添加 Workspace 隔离测试；
13. 不得实现记忆提取、MCP 或 Agent Adapter；
14. 更新 `TASKS.md`；
15. 运行后端全部检查。

完成后报告数据库表、字段、关系、Migration 和测试结果。
