# DeepSeek 聊天页面 · 前端实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 用 React 构建登录页与聊天页：会话侧栏、流式 Markdown 渲染、深度思考/联网开关、模型切换，消费后端 `docs/superpowers/plans/2026-12-23-deepseek-chat-backend.md` 定义的接口。

**Architecture:** Vite + React 19 + TypeScript 单页应用，两条路由 `/login` 与 `/`。全局状态用 zustand 两个 store（`auth`、`chat`）。流式对话不用 `EventSource`，改用 `fetch` + `ReadableStream` 手写 SSE 行解析，支持 `AbortController` 停止。开发期通过 Vite 代理把 `/api` 转发到 `http://127.0.0.1:8000`，因此后端无需 CORS。

**Tech Stack:** React 19、Vite、TypeScript、Tailwind CSS v4（`@tailwindcss/vite`）、react-router、zustand、react-markdown + remark-gfm、react-syntax-highlighter、vitest

**Spec:** `docs/superpowers/specs/2026-12-23-deepseek-chat-design.md`
**后端契约:** `docs/superpowers/plans/2026-12-23-deepseek-chat-backend.md` 末节「契约清单」

## Global Constraints

- 接口前缀 `/api`；鉴权头 `Authorization: Bearer <token>`；token 存 `localStorage`，键名 `ds_token`。
- 无 token 访问 `/` → 重定向 `/login`；有 token 访问 `/login` → 重定向 `/`。
- 模型 ID 只有 `deepseek-flash` 与 `deepseek-v4-pro`；选择存 `localStorage` 键 `ds_model`，缺省 `deepseek-flash`。
- 两个开关存 `localStorage` 键 `ds_thinking`、`ds_websearch`，缺省 `thinking=false`、`web_search=false`。
- 自定义 SSE 事件名固定：`reasoning`、`content`、`search`、`citations`、`title`、`done`、`error`；数据体是单行 JSON。
- 流式渲染节流：正文/思维链累积后**每 50ms 最多重渲染一次**。
- 输入框 Enter 发送、Shift+Enter 换行；生成中发送按钮变「停止」。
- 用户消息右对齐，助手消息左对齐；思维链面板在正文上方，流式期间展开、`done` 后自动折叠。
- 中文界面文案。
- 不做自动化组件测试；`api/sse.ts` 与 `lib/throttle.ts` 用 vitest 单测。验收靠手测清单。

## Review Focus

- 刷新页面时流式中途丢失或消息重复：应恢复到服务端已存的历史，且不重复插入。
- 用户在生成中点「停止」：应立刻停住、不发请求、已显示内容保留。
- 空输入或纯空白输入发送：应被拦截，不发请求。
- Markdown 流式渲染到半个代码块（``` 未闭合）时：应不崩、不闪烁花屏。
- 会话删除后当前正在查看的会话被删：应回到空状态，而不是报错白屏。
- 上游报错（429/500）：应显示错误提示且输入框恢复可用，而不是卡在「生成中」。

---

### Task 1: 脚手架、Tailwind、代理、路由骨架

**Files:**
- Create: `frontend/`（Vite 脚手架产物）、`frontend/vite.config.ts`（改）、`frontend/src/index.css`、`frontend/src/main.tsx`、`frontend/src/App.tsx`、`frontend/src/pages/LoginPage.tsx`、`frontend/src/pages/ChatPage.tsx`
- Modify: 无

**Interfaces:**
- Produces：可运行的空壳应用，路由 `/login`、`/`；`/api/*` 已在开发期代理到后端。

- [ ] **Step 1: 创建项目**

```powershell
cd D:\study\six\exam\1\project
pnpm create vite frontend --template react-ts
cd frontend
pnpm install
pnpm add react-router zustand react-markdown remark-gfm react-syntax-highlighter
pnpm add -D tailwindcss @tailwindcss/vite vitest @types/react-syntax-highlighter
```

若 `pnpm create vite` 交互提示，改用手写 `package.json`（`vite` + `@vitejs/plugin-react` + `typescript` 三个开发依赖，脚本 `dev`/`build`/`preview`），再 `pnpm install`。

- [ ] **Step 2: 配 Tailwind v4**

`vite.config.ts`：`plugins: [react(), tailwindcss()]`，并加代理：

```ts
server: { proxy: { "/api": { target: "http://127.0.0.1:8000", changeOrigin: true } } }
```

无需 `tailwind.config.js`。`src/index.css` 首行 `@import "tailwindcss";`。删除脚手架自带的 `App.css` 内容引用。

- [ ] **Step 3: 搭路由骨架**

`main.tsx` 挂 `BrowserRouter`；`App.tsx` 用 `Routes` 定义 `/login` → `LoginPage`、`/` → `ChatPage`、`*` → 重定向 `/`；两个页面先各放一行占位文字。

- [ ] **Step 4: 启动确认**

```powershell
pnpm dev
```

期望：终端给出本地地址；浏览器打开 `/login` 与 `/` 各自显示占位文字，控制台无报错。

- [ ] **Step 5: 提交**

```powershell
cd D:\study\six\exam\1\project
git add frontend
git commit -m "chore: 前端脚手架、Tailwind 与路由骨架"
```

---

### Task 2: HTTP 客户端与鉴权 store、登录页

**Files:**
- Create: `frontend/src/api/http.ts`、`frontend/src/api/auth.ts`、`frontend/src/stores/auth.ts`、`frontend/src/pages/LoginPage.tsx`（实写）
- Modify: `frontend/src/App.tsx`（路由守卫）

**Interfaces:**
- Produces：
  - `api/http.ts`：`class ApiError extends Error { status: number }`；`apiFetch<T>(path: string, init?: RequestInit & { auth?: boolean }) -> Promise<T>`（`auth` 缺省 true，自动带 token；非 2xx 抛 `ApiError`，错误文案取响应 `detail`）。
    **禁止 `http.ts` 导入任何 store**（否则与 `stores/auth.ts` 形成循环依赖）：token 直接从 `localStorage.getItem("ds_token")` 读；收到 401 时执行 `localStorage.removeItem("ds_token")` 并 `window.dispatchEvent(new Event("ds:unauthorized"))`，由 `App.tsx` 监听该事件后跳转 `/login`。
    `detail` 兼容两种形态：字符串直接用；数组（Pydantic 校验错误）取首项 `msg`；都取不到用「请求失败（状态码 N）」。
  - `api/auth.ts`：`register(username, password) -> Promise<TokenResponse>`、`login(username, password) -> Promise<TokenResponse>`、`me() -> Promise<{id: number; username: string}>`
  - `stores/auth.ts`：`useAuthStore`（`token: string | null`、`username: string | null`、`login(t, u)`、`logout()`、`hydrate()`）；`logout()` 清 `ds_token`、清空 chat store、把路由推回 `/login`
  - 依赖方向固定：`stores/auth.ts` → `api/auth.ts` → `api/http.ts` → `localStorage`。**反方向一律不许 import。**
  - 类型 `TokenResponse = { access_token: string; token_type: string; username: string }`

- [ ] **Step 1: 实现 `api/http.ts`**

`apiFetch` 处理：拼 `/api` 前缀、`Content-Type: application/json`（无 body 时不加）、`auth !== false` 时带 `Authorization`；401 时按 Interfaces 里的说明清 token 并派发 `ds:unauthorized`，然后抛 `ApiError`；204 返回 `undefined`。

- [ ] **Step 2: 实现 `api/auth.ts`**（三个函数各一行 `apiFetch`，`auth: false` 用于注册/登录）

- [ ] **Step 3: 实现 `stores/auth.ts`**

`hydrate()`：启动时读 `ds_token`，有则 `me()` 校验，失败则清除。用 `persist` 中间件或手写读写 localStorage 均可，键名固定 `ds_token`。

- [ ] **Step 4: 写登录页**

登录/注册同页，顶部两个 tab 切换。表单：用户名、密码（注册时提示「至少 6 位」）。提交中按钮禁用并显示「请稍候…」。错误就地在表单下方红字显示（409 → 「用户名已被占用」，401 → 「用户名或密码错误」，其余 → 错误原文）。成功后写入 store 并跳 `/`。

- [ ] **Step 5: 加路由守卫**

`App.tsx` 里包一层 `RequireAuth`：无 token 且目标为 `/` → `Navigate to="/login"`；有 token 且目标为 `/login` → `Navigate to="/"`。启动时先 `hydrate()` 再渲染（用一个 `ready` 布尔防闪烁）。
同时 `App.tsx` 在挂载时监听 `window` 的 `ds:unauthorized` 事件，收到即调 `logout()` 跳登录页。

- [ ] **Step 6: 手测**

```powershell
pnpm dev
```

后端需在跑。用 `smoke/secret1`（后端冒烟时建过，没有就新注册）登录：应跳转 `/`；刷新后仍在 `/`；手删 `ds_token` 后刷新应回 `/login`；注册重复用户名应显示「用户名已被占用」。

- [ ] **Step 7: 提交**

```powershell
git add frontend/src
git commit -m "feat: 鉴权客户端、store 与登录注册页"
```

---

### Task 3: SSE 解析器与节流（带单测）

**Files:**
- Create: `frontend/src/lib/throttle.ts`、`frontend/src/api/sse.ts`、`frontend/src/api/sse.test.ts`、`frontend/src/lib/throttle.test.ts`
- Modify: `frontend/package.json`（`test` 脚本）

**Interfaces:**
- Produces：
  - `lib/throttle.ts`：`createThrottled(fn: () => void, ms: number) -> { schedule(): void; cancel(): void }`
  - `api/sse.ts`：`type ChatEvent = { event: "reasoning" | "content" | "search" | "citations" | "title" | "done" | "error"; data: unknown }`；`async function streamChat(body: ChatRequestBody, handlers: { onEvent(e: ChatEvent): void; onClose(reason: "done" | "error" | "aborted"): void; signal: AbortSignal }): Promise<void>`
  - `ChatRequestBody = { conversation_id: number; content: string; model: string; thinking: boolean; web_search: boolean }`

- [ ] **Step 1: 写失败单测 `lib/throttle.test.ts`**

```ts
it("在窗口内只执行最后一次", async () => {
  vi.useFakeTimers();
  let n = 0;
  const t = createThrottled(() => n++, 50);
  t.schedule(); t.schedule(); t.schedule();
  vi.advanceTimersByTime(60);
  expect(n).toBe(1);
});
it("cancel 后不再执行", () => { /* 同法验证 n 不增 */ });
```

- [ ] **Step 2: 写失败单测 `api/sse.test.ts`**

```ts
it("解析 event/data 块，忽略空行与注释", async () => {
  const raw = 'event: reasoning\ndata: {"delta":"先想"}\n\nevent: content\ndata: {"delta":"答"}\n\n';
  const got: ChatEvent[] = [];
  await streamChat(body, { onEvent: e => got.push(e), onClose: () => {}, signal: freshSignal() }, fakeFetch(raw));
  expect(got).toEqual([
    { event: "reasoning", data: { delta: "先想" } },
    { event: "content", data: { delta: "答" } },
  ]);
});
it("data 跨行 JSON 与非 JSON 都能安全解析", /* data: 无 JSON 时 data 为字符串 */);
it("abort 时 onClose 收到 aborted", /* 中途 abort() */);
```

`streamChat` 需要允许注入 fetch：第四个可选参数 `fetchImpl: typeof fetch = fetch`。

- [ ] **Step 3: 运行确认失败**

```powershell
pnpm vitest run
```

期望：两个测试文件均因模块不存在失败。

- [ ] **Step 4: 实现 `lib/throttle.ts`**

每次 `schedule()` 若已有待执行则只记录；窗口结束时执行一次 `fn`；`cancel()` 清除计时器与待执行标记。

- [ ] **Step 5: 实现 `api/sse.ts`**

`fetch("/api/chat/stream", { method: "POST", headers: {...含 Authorization}, body: JSON.stringify(body), signal })`；非 2xx 时读 body 抛错并 `onClose("error")`；否则 `res.body.getReader()` 循环解码（`TextDecoder`，累计缓冲），以 `\n\n` 切块，每块解析 `event:` / `data:` 行；`event: done` → `onClose("done")` 并停止读；`error` → `onClose("error")`；`AbortError` → `onClose("aborted")`。

- [ ] **Step 6: 运行确认通过**

```powershell
pnpm vitest run
```

期望：两个文件全绿。

- [ ] **Step 7: 提交**

```powershell
git add frontend/src frontend/package.json
git commit -m "feat: SSE 流解析与渲染节流"
```

---

### Task 4: 聊天 store（会话、消息、流式写回）

**Files:**
- Create: `frontend/src/api/conversations.ts`、`frontend/src/types.ts`、`frontend/src/stores/chat.ts`
- Modify: 无

**Interfaces:**
- Produces：
  - `types.ts`：`Conversation { id: number; title: string; updated_at: string }`、`Message { id: number; role: "user" | "assistant"; content: string; reasoning_content: string | null; citations: Citation[] | null; model: string | null; thinking: boolean | null; web_search: boolean | null; status: string; created_at: string }`、`Citation { title: string; url: string }`
  - `api/conversations.ts`：`list() `、`create()`、`rename(id, title)`、`remove(id)`、`messages(id)`（返回类型对应上表）
  - `stores/chat.ts`：`useChatStore` 字段与方法：
    - `conversations: Conversation[]`、`activeId: number | null`、`messages: Message[]`
    - `streaming: boolean`、`streamError: string | null`、`searching: boolean`
    - `loadConversations()`、`select(id | null)`、`newConversation()`、`renameConversation(id, title)`、`deleteConversation(id)`
    - `send(content: string, opts: { model: string; thinking: boolean; webSearch: boolean })`、`stop()`
    - `reset()`（登出时清空）

- [ ] **Step 1: 实现 `types.ts` 与 `api/conversations.ts`**（五个函数一一对应后端契约，路径含 `/api`）

- [ ] **Step 2: 实现 `stores/chat.ts` 的读路径**

`loadConversations()` 拉列表并按 `updated_at` 倒序；`select(id)` 拉历史并覆盖 `messages`；`newConversation()` 调 `create()` 后插到列表头部并 `select` 它；`renameConversation` 先本地乐观更新、失败回滚；`deleteConversation` 删除后若删的是 `activeId` 则清空 `messages` 与 `activeId`。

- [ ] **Step 3: 实现 `send()`**

顺序：拦截空白内容 → 若 `activeId` 为空先 `newConversation()` → 本地先插入用户消息占位与助手空消息（`status: "streaming"`）→ `streaming = true` → `streamChat(...)`：
- `reasoning`：追加到占位助手消息的 `reasoning_content`，配合 `createThrottled(50)` 触发重渲染
- `content`：追加 `content`，同样节流
- `search`：`searching` 置真/假，`done` 时显示结果条数
- `citations` / `title`：写入占位消息；`title` 同时更新列表里该会话标题
- `done`：用 `data.message_id` 回填占位消息 `id`，`status="completed"`
- `error`：`streamError` 置文案，占位消息 `status="failed"`
- `onClose("aborted")`：占位消息 `status="aborted"`

最后 `streaming = false`、`searching = false`，并刷新会话列表顺序（重拉 `loadConversations()`，静默失败可忽略）。

- [ ] **Step 4: 实现 `stop()`**

持有 `AbortController` 实例；`stop()` 调 `abort()`。

- [ ] **Step 5: 提交**

```powershell
git add frontend/src
git commit -m "feat: 聊天 store 与会话接口"
```

---

### Task 5: 侧栏与会话管理交互

**Files:**
- Create: `frontend/src/components/Sidebar.tsx`、`frontend/src/components/ConversationItem.tsx`
- Modify: `frontend/src/pages/ChatPage.tsx`

**Interfaces:**
- Consumes: Task 4 的 `useChatStore`。
- Produces：`<Sidebar />` 无 props；`<ConversationItem conv={Conversation} active={boolean} />`。

- [ ] **Step 1: 写 `Sidebar.tsx`**

顶部「＋ 新对话」按钮（调 `newConversation()`）；下方会话列表（`.map` 渲染 `ConversationItem`）；空列表显示「还没有会话」。宽 260px，超长标题 `truncate`。

- [ ] **Step 2: 写 `ConversationItem.tsx`**

显示标题（点击 `select(id)`）；hover 时右侧出现两个图标按钮：重命名、删除。
重命名：就地变 `input`，Enter 或失焦保存（`renameConversation`），Esc 取消；空白则放弃保存。
删除：先 `confirm("删除后不可恢复，确定？")`，确认后 `deleteConversation(id)`。
当前选中项加背景高亮。

- [ ] **Step 3: 接入 `ChatPage` 左侧布局**，右侧先放占位区

- [ ] **Step 4: 手测**

`pnpm dev`，后端在跑。要点：新建会话出现在列表顶部；点切换会话右侧标题跟着变；重命名后刷新仍是新名字；删除当前会话回空状态；删除别人会话（可用两个账号验证）不会出现在自己列表。

- [ ] **Step 5: 提交**

```powershell
git add frontend/src
git commit -m "feat: 会话侧栏与重命名/删除"
```

---

### Task 6: 消息渲染（Markdown、思维链、引用）

**Files:**
- Create: `frontend/src/components/MessageList.tsx`、`frontend/src/components/MessageBubble.tsx`、`frontend/src/components/ReasoningPanel.tsx`、`frontend/src/components/Citations.tsx`、`frontend/src/components/Markdown.tsx`
- Modify: `frontend/src/pages/ChatPage.tsx`

**Interfaces:**
- Consumes: `types.ts` 的 `Message`、`Citation`。
- Produces：`<MessageList messages={Message[]} streaming={boolean} />`；`<Markdown source={string} />`。

- [ ] **Step 1: 写 `Markdown.tsx`**

`react-markdown` + `remark-gfm`；`components.code` 用 `react-syntax-highlighter` 的 `Prism` 渲染带语言代码块，无语言时按纯文本 `<pre>`。外链 `<a target="_blank" rel="noreferrer">`。行内代码与普通文本用 Tailwind 类，保证深浅色都可读。

- [ ] **Step 2: 写在流式中途不崩的兜底**

`Markdown` 收到未闭合的 ``` 时，`react-markdown` 会把剩余内容当代码块——可接受。但若解析抛错，用 `try/catch` 包裹渲染并降级为 `<pre>` 纯文本（错误边界组件 `SafeMarkdown`）。

- [ ] **Step 3: 写 `ReasoningPanel.tsx`**

折叠面板：标题「思考过程」+ 展开箭头；`streaming && 有内容` 时默认展开，`done` 后自动收起；内容用灰字、等宽、`whitespace-pre-wrap`。内容为空时不渲染。

- [ ] **Step 4: 写 `Citations.tsx`**

底部列「参考来源」：`1. 标题 — hostname`，点击新窗口打开；`citations` 为空不渲染。

- [ ] **Step 5: 写 `MessageBubble.tsx` 与 `MessageList.tsx`**

用户：右对齐、深色气泡、`whitespace-pre-wrap`。
助手：左对齐；上方 `ReasoningPanel`（若有），中间正文 `SafeMarkdown`，下方 `Citations`（若有）；`status === "failed"` 显示红色「生成失败」+ 错误文案；`status === "aborted"` 显示灰色「已停止」；`streaming` 且内容为空时显示闪烁光标。
`MessageList` 用 `flex-col gap-4`，新消息到来时滚动到底部（`useEffect` 监听 `messages` 长度 + `content` 尾部，用 `scrollIntoView({ block: "end" })`）。
空状态：居中显示「开始新的对话吧」与两三个示例问题（点击填入输入框）。

- [ ] **Step 6: 手测**

后端在跑，发一条「写一个带代码块和表格的示例」看渲染；中途点停止看「已停止」；把后端 `.env` 的 Key 改成错的发一条，看错误文案。

- [ ] **Step 7: 提交**

```powershell
git add frontend/src
git commit -m "feat: 消息气泡、Markdown 流式渲染、思维链与引用"
```

---

### Task 7: 输入区（开关、模型切换、停止）

**Files:**
- Create: `frontend/src/components/Composer.tsx`、`frontend/src/components/ModelPicker.tsx`、`frontend/src/components/TogglePill.tsx`、`frontend/src/lib/prefs.ts`
- Modify: `frontend/src/pages/ChatPage.tsx`、`frontend/src/components/MessageList.tsx`（把示例问题点击回调接进 `Composer`）

**Interfaces:**
- Produces：
  - `lib/prefs.ts`：`loadPrefs() -> { model: string; thinking: boolean; webSearch: boolean }`、`savePrefs(p) `（键 `ds_model`、`ds_thinking`、`ds_websearch`）
  - `<Composer onSend(content: string) />` 需要从 `useChatStore` 取 `streaming` 与 `stop()`

- [ ] **Step 1: 写 `lib/prefs.ts`**（读写三个 localStorage 键，缺省值见 Global Constraints）

- [ ] **Step 2: 写 `ModelPicker.tsx`**

下拉，两项：`Flash`（值 `deepseek-flash`）、`V4 Pro`（值 `deepseek-v4-pro`）。切换即 `savePrefs`。**不在界面标注路由说明**（用户明确要求）。

- [ ] **Step 3: 写 `TogglePill.tsx`**

胶囊按钮，`on` 时高亮。两个实例：「联网搜索」「深度思考」，各自独立持久化。

- [ ] **Step 4: 写 `Composer.tsx`**

多行 `textarea` 自适应高度（上限 200px）；Enter 发送、Shift+Enter 换行；发送前 `trim()` 为空则不发；`streaming` 时发送按钮变「停止」（调 `stop()`），`textarea` 不禁用但发送被拦截。发送时把当前 `{model, thinking, webSearch}` 传给 `send()`。
`searching` 为真时在输入框上方显示「正在联网搜索…」。
`streamError` 非空时在其上方显示红色提示条，输入框恢复可用。

- [ ] **Step 5: 接入 `ChatPage` 顶栏**

右上角放 `ModelPicker` 与用户名 + 「退出登录」（调 `logout()`）。

- [ ] **Step 6: 手测**

Enter 发送、Shift+Enter 换行、空白不发；生成中点停止立即停；切换模型后新消息用新模型（看后端落库的 `model` 字段）；开关状态刷新后保留；联网搜索开启后能看到「正在联网搜索…」与参考来源。

- [ ] **Step 7: 提交**

```powershell
git add frontend/src
git commit -m "feat: 输入区、模型切换与两个开关"
```

---

### Task 8: 历史恢复、错误收口与手测清单

**Files:**
- Create: `frontend/MANUAL-TEST.md`、`frontend/README.md`
- Modify: `frontend/src/pages/ChatPage.tsx`（首屏加载）、`frontend/src/App.tsx`（登出时 `reset()`）

**Interfaces:**
- Produces：可直接演示的完整应用。

- [ ] **Step 1: 实现首屏加载**

`ChatPage` 挂载时：`loadConversations()`；若有会话则默认选中最近的，否则显示空状态。加载中显示骨架/「加载中…」，失败显示「加载失败，点击重试」。

- [ ] **Step 2: 登出清理**

`logout()` 时调 `useChatStore.getState().reset()`，清空 `conversations`、`messages`、`activeId`、`streamError`。

- [ ] **Step 3: 写 `frontend/MANUAL-TEST.md`（10 条必测）**

1. 注册 → 直接进入聊天页
2. 登出 → 回登录页，刷新仍在登录页
3. 新建会话 → 出现在列表顶部
4. 重命名（Enter 保存、Esc 取消、空白放弃）
5. 删除（确认后消失；删当前会话回空状态）
6. 发送流式：思考过程流式展开 → 结束后折叠 → 正文 Markdown 正确
7. 生成中点「停止」→ 显示「已停止」，内容保留
8. 刷新页面 → 历史消息完整（含思维链、引用、模型与开关状态）
9. 开关与模型切换 → 刷新后保持；新消息按新设置请求
10. 错误路径：后端停掉 → 发送显示错误、输入框可用

- [ ] **Step 4: 全量手测**

后端 `uvicorn app.main:app --port 8000` + 前端 `pnpm dev` 同时跑，逐条打勾 `MANUAL-TEST.md`。任一不过则修到过。

- [ ] **Step 5: 构建检查**

```powershell
pnpm build
```

期望：`built in ...`，无 TypeScript 报错。

- [ ] **Step 6: 写 `frontend/README.md`**：环境要求（Node 24 + pnpm）、`pnpm install`、先起后端、`pnpm dev`、`pnpm vitest run`、`pnpm build`、手测清单链接。

- [ ] **Step 7: 提交**

```powershell
git add frontend
git commit -m "feat: 首屏加载、登出清理与手测清单"
```
