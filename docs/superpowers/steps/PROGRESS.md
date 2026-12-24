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
- **容器化部署**：三服务 compose（nginx + FastAPI + MySQL），`proxy_buffering off` 保证 SSE 逐字输出

## 修复记录（`feature/fix-stream-state`，已合并）

| 问题 | 根因 | 修法 |
|---|---|---|
| 会话只能进行一次对话（第二次 409） | 客户端断开时落库被打断，留下 `streaming` 僵尸记录把会话永久锁死 | 会话锁改为进程内存标记 `_active_streams`；残留记录在请求时自动收敛为 `aborted` |
| 切换页面聊天记录丢失 | 流中断后 `finally` 的落库 await 被取消 | 落库用 `asyncio.shield` 保护；前端切会话时清理 `streaming`/`searching` 并 abort 旧流 |
| 联网搜索日期不对 | 模型不知道"今天"是哪天 | 每次请求注入 `[当前日期：YYYY年M月D日]` 前导信息 |

## 未完成

| 项 | 说明 |
|---|---|
| Backend Task 8 | 冒烟已验证（真实 SSE 逐字输出），`backend/README.md` 未写 |
| 前端单测 | SSE 解析器与节流无自动化测试 |
| ~~Deploy Task 9~~ | ✅ 已完成并合并 |
| ~~清理 backend1/frontend1~~ | ✅ 已删除 |

## 环境注意

- **容器化**：`docker compose up -d` → `http://127.0.0.1:8080`（`DEEPSEEK_API_KEY` 由宿主环境变量注入）
- **开发模式**：后端 **8010**（8000 被其他项目占用）；前端 dev **5173**；MySQL **3306**
- `cryptography` 是 MySQL 8 认证必需依赖，Dockerfile 中已显式安装
- `pool_pre_ping` 与 aiomysql 不兼容，已移除
- 镜像构建需先手动 `docker pull` 基础镜像（Docker Hub 网络不稳定）

## 阶段门

1. 每个 task 你确认后 → `git merge --no-ff` 合入 dev
2. 全部完成 → push dev → 向 main 开 PR
