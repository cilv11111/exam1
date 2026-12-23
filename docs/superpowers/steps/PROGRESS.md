# 进度表

> 状态：`待确认`（已完成待你确认）/ `已确认合并` / `未开始`

## 后端

| Task | 分支 | 独立验证 | 状态 |
|---|---|---|---|
| 1 骨架/配置/模型 | `feature/backend-task-1` | 1 passed | 已确认合并 |
| 2 密码哈希与 JWT | `feature/backend-task-2` | 2 passed | 已确认合并 |
| 3 认证路由 | `feature/backend-task-3` | dev 验证 8 passed | 已确认合并 |
| 4 会话 CRUD | `feature/backend-task-4` | dev 验证 12 passed | 已确认合并 |
| 5 历史拼装 | `feature/backend-task-5` | dev 验证 17 passed | 已确认合并 |
| 6 上游流翻译 | `feature/backend-task-6` | dev 验证 20 passed | 已确认合并 |
| 7 聊天流路由 | `feature/backend-task-7` | dev 验证 24 passed | 已确认合并 |

分支血缘：`task-3` ← `task-4` ← `task-5` ← `task-6` ← `task-7`（逐级叠加，每个都在上一级基础上独立跑通）

## 前端

| Task | 分支 | 验证 | 状态 |
|---|---|---|---|
| 1 脚手架/Tailwind/代理/类型 | `feature/frontend-task-1` | `pnpm build` 0.8s | 已确认合并 |
| 2 鉴权/登录页/路由守卫 | `feature/frontend-task-2` | `pnpm build` 0.86s | 已确认合并 |
| 3 SSE 解析/会话 API/聊天 store | `feature/frontend-task-3` | `pnpm build` 0.79s | 已确认合并 |
| 4 侧栏/消息渲染/输入区/聊天页 | `feature/frontend-task-4` | dev 验证 `pnpm build` 2.64s | 已确认合并 |

**dev 分支整体验证**：前端 `pnpm build` 成功 + 后端 `24 passed`

## 已完成能力

- 注册 / 登录 / 登出，JWT，bcrypt
- 会话列表 / 新建 / 重命名 / 删除，跨用户 404 隔离
- SSE 流式对话（真实上游验证过逐字输出）
- Markdown 流式渲染（GFM + Prism 代码高亮 + 表格 + 外链）
- 思维链面板（流式展开、完成折叠）
- 联网搜索开关（`deepseek_web_search` 工具）+ 引用来源列表
- 深度思考开关（`thinking.enabled` + `reasoning_effort=high`）
- 模型切换 Flash / V4 Pro
- 刷新恢复历史（思维链、引用、模型、开关状态）

## 未完成

| 项 | 说明 |
|---|---|
| Deploy Task 9 | `backend/Dockerfile`、`frontend/Dockerfile`、`nginx.conf`（需 `proxy_buffering off`）、三服务 compose |
| Backend Task 8 | 冒烟已验证（真实 SSE 逐字输出），`backend/README.md` 未写 |
| 前端单测 | SSE 解析器与节流无自动化测试 |
| 清理 | `backend1/`、`frontend1/` 重复副本待删 |

## 环境注意

- 端口：本后端跑 **8010**（8000 被其他项目占用）；前端 dev **5173**；MySQL **3306**（容器 `deepseek_chat_mysql`）
- `cryptography` 是 MySQL 8 认证必需依赖，未写进 `requirements.txt`
- `pool_pre_ping` 与 aiomysql 不兼容，已移除

## 阶段门

1. 每个 task 你确认后 → `git merge --no-ff` 合入 dev
2. 全部完成 → push dev → 向 main 开 PR
