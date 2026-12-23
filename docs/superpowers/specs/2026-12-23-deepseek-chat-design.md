# DeepSeek 聊天页面 设计文档

日期：2026-12-23
状态：待评审
用途：考试项目（课程/答辩用途，非生产上线）

## 1. 意图与为什么

做一个可登录的 DeepSeek 网页聊天端：用户注册/登录后能创建自己的会话，在会话里与模型进行 SSE 流式对话，回答以 Markdown 流式渲染；可开关「深度思考」与「联网搜索」，可在 `deepseek-flash` 与 `deepseek-v4-pro` 之间手动切换模型；会话列表支持新建、删除、重命名。

做这件事的目的是考试演示：功能要齐、页面要能看、链路要能在答辩时讲清楚。因此重点在**功能完整度与界面完成度**，安全与运维做到体面即可，不追求生产级。

## 2. 目标

- 注册、登录、登出；未登录不能进入聊天页。
- 会话：列表、新建、删除、重命名；每个用户只能看到自己的会话。
- SSE 流式对话：正文与思维链分开推送；Markdown 边收边渲染。
- 开关：深度思考（对应 API 的 thinking 参数）、联网搜索（对应 tools 声明）。
- 模型切换：`deepseek-flash` / `deepseek-v4-pro`，逐条消息记录所用模型。
- 刷新页面后历史消息完整恢复（含思维链、搜索结果与引用）。

## 3. 非目标

- 不做多模态（图片、文件上传、文档解析）。
- 不做邮箱验证、找回密码、第三方登录。
- 不做会话归档/搜索、消息分页、无限滚动（会话数、消息数按考试规模一次性加载）。
- 不做管理后台、用量统计、限流计费。
- 不做生产部署（HTTPS、反向代理、CI/CD）。
- 不在界面上标注「v4 Pro 当前已路由到 Flash」——用户明确不要。

## 4. 反目标（做到也算失败）

- 流式变成「等全文返回再一次性显示」。
- 联网搜索打开时，下一轮请求因历史拼装不完整而 400。
- 用户 A 能看到或操作 用户 B 的会话。
- API Key 出现在前端代码或浏览器请求里。

## 5. 约束与已知事实（来自 DeepSeek 官方文档，2026-12）

- 模型 ID 只有 `deepseek-flash` 与 `deepseek-v4-pro`。自 2026-09-14 起 v4 Pro 请求全部路由至 V4.1 Flash 计费，参数真实但产出相同。
- 深度思考默认开启；`reasoning_effort` 取 `none/low/high/max`。思维链在流式 delta 的 `reasoning_content` 字段，与 `content` 同级。
- 联网搜索 = 请求中声明 `tools: [{"type": "deepseek_web_search"}]`（可选再加 `deepseek_read_url`）。
- **硬约束**：一旦请求携带 `tools`，后续所有请求必须原样回传历史的 `reasoning_content`，否则 400。联网工具还会返回 `server_tool_calls`（含 `signature`）与最后一块的 `annotations`（引用），多轮时必须原样回传。
- 会话标题：请求体**顶层**传 `"title": {"enabled": true}`，流式最后一块的 `delta` 里返回 `title`（非流式在 `message.title`）。本次采用，见 6.4。
- 后端**直接用 httpx 发原始 JSON**，不用 OpenAI SDK —— DeepSeek 的扩展字段（`thinking`、`title`、`server_tool_calls`）在 SDK 下要绕 `extra_body`，裸 JSON 反而不踩坑。
- 联网工具是**服务端工具**：历史里只需把 assistant 消息连同 `server_tool_calls` 原样回传，**不需要**构造 `tool` 角色消息、也不需要客户端执行搜索。

## 6. 方案

### 6.1 候选方案与取舍

- **A. 前端直连 DeepSeek**：浏览器持 Key 直接调上游，后端只做账号与存库。
  - 优点：实现最少。
  - 缺点：Key 暴露、CORS、历史回传与落库链路拧巴。答辩时是减分项。**排除。**
- **B. 后端流式中转（采用）**：前端调自家 `POST /api/chat/stream`，FastAPI 持服务端 Key 请求上游，边收边转发 SSE，同时累积正文/思维链/搜索记录并落库。
  - 优点：Key 不出后端；历史拼装、字段回传、级联删除全在服务端掌控；断流也可保存半截回答；前端只消费项目自定义的事件类型，比裸接上游流简单。
  - 缺点：后端代码量更大——正是考试里可讲清楚的部分。
- **C. 后端中转但等全文再返回**：没有流式效果，与需求冲突。**排除。**

### 6.2 总体架构

```
React (Vite)  ──HTTP/SSE──▶  FastAPI  ──HTTPS 流式──▶  api.deepseek.com
     │                          │
     └── MySQL（经后端）◀────────┘
```

前端开发期通过 Vite 代理把 `/api` 转到 `http://localhost:8000`，绕开 CORS。

### 6.3 目录结构

```
project/
├── backend/
│   ├── app/
│   │   ├── main.py            # 应用装配、CORS、路由挂载、启动建表
│   │   ├── config.py          # 环境变量（pydantic-settings）
│   │   ├── db.py              # async engine / session
│   │   ├── models.py          # SQLAlchemy ORM
│   │   ├── schemas.py         # Pydantic 请求/响应
│   │   ├── security.py        # bcrypt 哈希、JWT 签发与校验
│   │   ├── deps.py            # get_db、get_current_user
│   │   ├── routers/
│   │   │   ├── auth.py
│   │   │   ├── conversations.py
│   │   │   └── chat.py
│   │   └── services/deepseek.py   # 上游流解析 + 事件翻译
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/               # fetch 封装、SSE 解析器
│   │   ├── stores/            # zustand：auth / conversations
│   │   ├── pages/             # LoginPage / ChatPage
│   │   ├── components/        # 侧栏、消息气泡、输入框、Markdown 渲染
│   │   └── ...
│   ├── package.json
│   └── vite.config.ts         # /api 代理
├── docker-compose.yml         # MySQL 8
└── docs/superpowers/specs/    # 本文档
```

### 6.4 技术选型

- 前端：React 19 + Vite + TypeScript；Tailwind CSS 做样式；react-router 管理 `/login`、`/` 两条路由；zustand 管理登录态会话态；`react-markdown` + `remark-gfm` + 代码高亮插件做渲染。
- SSE 客户端：**不用 `EventSource`**（它只支持 GET，无法带 POST body 与 Authorization 头），用 `fetch` + `ReadableStream` 手写解析 `event:` / `data:` 行协议，支持 AbortController 停止生成。
- 后端：FastAPI + SQLAlchemy 2.0 (async) + aiomysql + Pydantic v2；`httpx.AsyncClient` 流式请求上游；`StreamingResponse`（`text/event-stream`）。
- 密码：passlib[bcrypt]；令牌：PyJWT。
- 建表：启动时 `create_all`（考试规模，不引入 Alembic）。
- MySQL：docker-compose 起 mysql:8，库名 `deepseek_chat`，连接信息在 `backend/.env`。
- 自动命名：首次对话请求带顶层 `"title": {"enabled": true}`，把最后一块 `delta.title` 存为会话标题；失败则取用户首条消息前 20 字兜底；手动重命名永远可覆盖（重命名后不再自动改名）。

## 7. 数据模型

```sql
users(
  id BIGINT PK,
  username VARCHAR(32) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  created_at DATETIME
)

conversations(
  id BIGINT PK,
  user_id BIGINT NOT NULL FK -> users.id ON DELETE CASCADE,
  title VARCHAR(100) NOT NULL DEFAULT '新对话',
  created_at DATETIME,
  updated_at DATETIME          -- 每条新消息时刷新，用于排序
)

messages(
  id BIGINT PK,
  conversation_id BIGINT NOT NULL FK -> conversations.id ON DELETE CASCADE,
  role ENUM('user','assistant'),
  content LONGTEXT,
  reasoning_content LONGTEXT NULL,   -- 助手：思维链
  server_tool_calls JSON NULL,       -- 助手：联网工具调用，必须原样回传
  citations JSON NULL,               -- 助手：annotations 引用列表
  model VARCHAR(32) NULL,            -- 用户消息：本条所用模型 / 助手：产出模型
  thinking BOOLEAN,                  -- 用户消息：是否开深度思考
  web_search BOOLEAN,                -- 用户消息：是否开联网
  status ENUM('streaming','completed','aborted','failed'),
  created_at DATETIME
)
```

要点：

- 开关与模型记在**用户消息**上，会话重放时能看到每条提问当时的设置。
- `reasoning_content`、`server_tool_calls`、`citations` 必须落库，否则联网多轮会 400 或丢引用。

## 8. 接口

鉴权：`Authorization: Bearer <JWT>`，除注册/登录外全部需要。

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/auth/register` | 用户名+密码注册，直接返回 token |
| POST | `/api/auth/login` | 登录返回 token |
| GET | `/api/auth/me` | 当前用户 |
| GET | `/api/conversations` | 我的会话列表，按 `updated_at` 倒序 |
| POST | `/api/conversations` | 新建空会话（标题「新对话」） |
| PATCH | `/api/conversations/{id}` | 重命名（`{title}`，长度 1–100） |
| DELETE | `/api/conversations/{id}` | 删除（级联删消息） |
| GET | `/api/conversations/{id}/messages` | 全量消息（含思维链、引用） |
| POST | `/api/chat/stream` | 流式对话，SSE 返回 |

所有带 `{id}` 的接口在查询时都按 `user_id = 当前用户` 过滤，命中不到即 404（不区分「不存在」与「不是你的」）。

### 8.1 聊天请求

```json
{
  "conversation_id": 12,
  "content": "用一句话总结 https://example.com/ 的内容",
  "model": "deepseek-flash",
  "thinking": true,
  "web_search": true
}
```

服务端：校验会话归属 → 写入用户消息（status=completed）→ 拼装历史 → 创建助手消息（status=streaming）→ 流式调上游 → 逐块转发并累积 → 结束落库。

### 8.1.1 开关到上游参数的映射（定死，不可自由发挥）

| 前端布尔 | 上游请求字段 |
|---|---|
| `thinking: true` | `"thinking": {"type": "enabled"}`, `"reasoning_effort": "high"` |
| `thinking: false` | `"thinking": {"type": "disabled"}`，不传 `reasoning_effort` |
| `web_search: true` | `"tools": [{"type": "deepseek_web_search"}]` |
| `web_search: false` | 不传 `tools` |
| 首轮对话（会话标题为「新对话」且无历史） | 额外加 `"title": {"enabled": true}` |

注：`thinking` 对象优先于 `reasoning_effort`，两者同时传时以 `thinking` 为准。

### 8.1.2 停止生成的协议

- 前端用 `fetch` + `AbortController`，点「停止」即 `abort()`，浏览器断开连接。
- 后端在流式生成器中捕获 `asyncio.CancelledError`（Starlette 在客户端断开时取消生成器），同时关闭上游 httpx 流。
- 落库：把已累积的 `content` / `reasoning_content` 写入，状态置 `aborted`；不发送 `done` 事件（连接已断）。
- 不做独立的停止接口 —— 一条连接一条流，断开即停止。

### 8.2 SSE 事件（项目自定义，前端只认这些）

```
event: reasoning   data: {"delta": "我们先分析……"}
event: content     data: {"delta": "答案是……"}
event: search      data: {"status": "searching"} | {"status": "done", "count": 3}
event: citations   data: [{"title": "...", "url": "..."}]
event: title       data: {"title": "example.com 简介"}
event: done        data: {"message_id": 42, "usage": {...}}
event: error       data: {"message": "上游 429：请求过于频繁"}
```

- `reasoning` / `content` 分别对应上游 delta 的两个字段。
- `search` 事件由 `server_tool_calls` 流内变化推断，用于前端展示「正在搜索…」。
- `citations` 与 `title` 来自最后一块。
- 出错误用 `error` 事件后关闭流，助手消息置 `failed`，前端显示可重试。

### 8.3 历史拼装规则

- 按会话消息顺序拼 `messages` 数组，格式：`{"role": "user"|"assistant", "content": "..."}`。
- 助手消息若存在 `reasoning_content` 则带上；若存在 `server_tool_calls` 则原样带上（含 `kind`、`signature`）。**不补 `tool` 角色消息**。
- **是否声明 tools**：本次请求 `web_search=true`，或历史中任意一条助手消息带 `server_tool_calls`，则声明同样的 `tools`；否则不声明。
- **reasoning_content 回传**：只要本次请求声明了 `tools`，所有历史助手消息的 `reasoning_content` 都必须回传；未声明 `tools` 时回传也会被忽略，但为简单起见统一回传。
- 失败/中断的助手消息（`status` 为 `failed`/`aborted` 且内容为空）不拼进历史。

## 9. 前端页面

```
┌──────────────┬───────────────────────────────────┐
│ [+ 新对话]    │                 [flash ▾]  [用户名 ▾]│
│ 会话 A        │  你：…                            │
│ 会话 B ✎ 🗑   │  ▸ 思考过程（灰色、可折叠、流式）   │
│ 会话 C        │  DeepSeek：正文 Markdown 流式渲染  │
│              │  📎 引用：1. 标题 — 域名           │
│              │  [🌐 联网] [🧠 深度思考]  输入框 ➤  │
└──────────────┴───────────────────────────────────┘
```

- `/login`：登录/注册二合一，切换 tab；错误提示就地在表单下显示。
- `/`：聊天主界面；无 token 重定向到 `/login`。
- 会话侧栏：hover 出现重命名（就地变输入框，回车/失焦保存）与删除（二次确认）。
- 消息区：用户气泡右对齐，助手左对齐；思维链在正文上方一个默认折叠的面板，流式时自动展开、收到结束后折叠。
- 输入框：Enter 发送、Shift+Enter 换行；生成中发送按钮变为「停止」，其余禁用。
- 模型切换：下拉，选择记在 localStorage，下一条消息生效，已生成消息不受影响。
- Markdown：GFM 表格/列表/删除线 + 代码块高亮；流式期间**每 50ms 节流一次重渲染**，避免每 token 重排卡顿。
- 空状态：新会话显示欢迎语与示例问题。

## 10. 错误与边界

- 上游 401/403：前端提示「服务端密钥配置有误」，不暴露 Key。
- 上游 429/超时：`error` 事件，消息状态 `failed`，显示重试按钮。
- 用户点「停止」或关闭页面：中断上游读，已收到的部分落库，状态 `aborted`。
- 同一会话生成中再发请求：后端 409，前端发送按钮本来已禁用。
- 会话标题为空（只有空格）：后端拒绝，400。
- 用户名重复：409；密码少于 6 位：400。

## 11. 配置

`backend/.env`（提供 `.env.example`）：

```
DEEPSEEK_API_KEY=sk-...
DEEPSEEK_BASE_URL=https://api.deepseek.com
DATABASE_URL=mysql+aiomysql://chatuser:chatpass@127.0.0.1:3306/deepseek_chat
JWT_SECRET=change-me
JWT_EXPIRES_MINUTES=10080
```

`docker-compose.yml` 只起 MySQL，暴露 3306，数据卷持久化。前端 `.env` 无需配置（走代理）。

## 12. 验证方式

- 后端：pytest + httpx ASGI 传输，覆盖注册/登录、会话 CRUD、跨用户隔离（A 读 B 的会话得 404）、历史拼装函数单测；聊天流用伪上游（本地假 SSE）跑一条端到端，断言事件顺序与落库字段。
- 前端：不写自动化测试；交付一份手测清单（登录、新建、重命名、删除、流式、停止、开关、切模型、刷新恢复）。
- 验收：执行手测清单全绿，pytest 全绿。

## 13. 留给实现者自己定的

- 具体 Tailwind 主题色与字体（建议深色默认 + 亮色可切，与 DeepSeek 网页端气质靠近，但不要抄品牌标识）。
- 组件拆分粒度与文件名。
- 引用列表的展开样式（行内角标 vs 底部列表，建议底部列表）。
- bcrypt 轮数、JWT 过期时长等默认值的微调。
- 代码高亮的主题与具体插件版本。

## 14. 待确认（由设计通过后进入计划阶段）

- 无。方案与接口已定；实现顺序与任务拆分进入 writing-plans。

## 15. 容器化部署

开发完成后用 Docker 交付，三个服务在一个 compose 网络里。

```
┌─────────────────────────────────────────────────────┐
│  docker compose（自定义网络，服务名即主机名）           │
│                                                     │
│  frontend (nginx:alpine)  :8080→80                  │
│    └ 托管 Vite 构建产物 dist/                         │
│    └ /api/* 反向代理到 backend:8000                  │
│                                                     │
│  backend  (python:3.13-slim)  :8000（仅内网）         │
│    └ uvicorn app.main:app                            │
│    └ DATABASE_URL 指向 mysql:3306                     │
│                                                     │
│  mysql    (mysql:8.4)  :3306（仅内网，不映射宿主）      │
│    └ 命名卷 mysql_data 持久化                          │
└─────────────────────────────────────────────────────┘
```

要点：

- **SSE 必须关缓冲**：nginx 的 `/api` location 需 `proxy_buffering off;`、`proxy_read_timeout 300s;`、`proxy_http_version 1.1;`、`Connection` 头清空。否则流式被攒块，前端看起来是"一次性输出"。
- 前端镜像两阶段：`node:24-alpine` 构建 `dist/`，拷进 `nginx:alpine`，运行期不含 node。
- 后端镜像不带测试依赖；`.env` 不烘进镜像，由 compose 的 `env_file` / `environment` 注入。`DEEPSEEK_API_KEY` 通过宿主环境或 `.env` 传，**不进镜像层**。
- 启动顺序用 `depends_on` + mysql 的 `healthcheck`；后端另在启动脚本里等 MySQL 可连（重试若干次）再 `create_all`。
- 宿主只暴露 `frontend` 的端口（默认 8080）；backend 与 mysql 不映射到宿主，减少暴露面。
- `docker-compose.override.yml` 不引入：开发期仍是「本机 uvicorn + pnpm dev」，compose 只用于部署演示。
