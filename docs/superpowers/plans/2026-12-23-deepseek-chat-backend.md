# DeepSeek 聊天页面 · 后端实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 用 FastAPI 提供账号、会话管理与 SSE 流式对话中转，把结果落库到 MySQL，供前端计划 `2026-12-23-deepseek-chat-frontend.md` 消费。

**Architecture:** 单进程 FastAPI 服务；SQLAlchemy 2.0 async + MySQL；`httpx.AsyncClient` 以裸 JSON 请求 DeepSeek，用 `StreamingResponse` 边收边转发到浏览器，并把累积的正文/思维链/搜索记录写入数据库。上游密钥只存在服务端 `.env`。

**Tech Stack:** Python 3.13、FastAPI、SQLAlchemy 2.0 (async)、aiomysql、alembic 不用（`create_all`）、pydantic v2 + pydantic-settings、passlib[bcrypt]、PyJWT、httpx、pytest + pytest-asyncio + aiosqlite

**Spec:** `docs/superpowers/specs/2026-12-23-deepseek-chat-design.md`

## Global Constraints

- 所有业务接口前缀 `/api`；除 `POST /api/auth/register`、`POST /api/auth/login` 外全部需要 `Authorization: Bearer <JWT>`。
- 所有带资源 id 的接口按 `user_id = 当前用户` 过滤，查不到一律 **404**。
- 上游模型 ID 只有两个合法值：`deepseek-flash`、`deepseek-v4-pro`；其它值请求体校验即 400。
- `thinking: true` → 上游 `{"thinking": {"type": "enabled"}, "reasoning_effort": "high"}`；`thinking: false` → `{"thinking": {"type": "disabled"}}` 且不传 `reasoning_effort`。
- `web_search: true` → 上游 `"tools": [{"type": "deepseek_web_search"}]`；否则不传 `tools`。
- 首轮对话（会话标题为「新对话」且历史为空）额外传顶层 `"title": {"enabled": true}`，取最后一块 `delta.title`。
- 联网历史只回传 assistant 消息及其 `server_tool_calls`（含 `kind`、`signature`），**不构造 `tool` 角色消息**。声明了 `tools` 时必须回传全部历史 `reasoning_content`。
- 密码 ≥ 6 位且 ≤ 72 字节；bcrypt 哈希；JWT 有效期 10080 分钟（7 天）。**长度校验在路由内做并返回 400，不要用 Pydantic 的 `min_length`（会变成 422）。**
- 会话标题长度 1–100；去首尾空格后为空 → 400。**同样在路由内校验。**
- 消息状态枚举固定为 `streaming` / `completed` / `aborted` / `failed`。
- 自定义 SSE 事件名固定：`reasoning`、`content`、`search`、`citations`、`title`、`done`、`error`。
- 时区统一 UTC 存储；`updated_at` 在每条新消息写入时刷新。

## Review Focus

- 标题为纯空格或 101 个字符：应 400，而不是写进库。
- 同一会话已有 `streaming` 消息时再次发起对话：应 409，而不是并发写乱历史。
- 上游返回 429 / 5xx / 连接超时：应发 `error` 事件、消息落 `failed`，而不是流挂住或抛 500 页。
- 用户在中途断开（点停止/关页面）：已收到内容落 `aborted`，不丢半截回答。
- 会话被删除后其消息不应残留（级联），且删除别的用户的会话得 404。
- 中文用户名、仅大小写不同的用户名：按字符串原样存，重复判定用完全相等。

---

### Task 1: 仓库骨架、配置、数据库模型

**Files:**
- Create: `.gitignore`、`docker-compose.yml`、`backend/requirements.txt`、`backend/requirements-dev.txt`、`backend/.env.example`、`backend/app/__init__.py`、`backend/app/config.py`、`backend/app/db.py`、`backend/app/models.py`
- Test: `backend/tests/conftest.py`、`backend/tests/test_models.py`

**Interfaces:**
- Produces:
  - `app.config.Settings`（字段：`deepseek_api_key: str`、`deepseek_base_url: str = "https://api.deepseek.com"`、`database_url: str`、`jwt_secret: str`、`jwt_expires_minutes: int = 10080`）、`app.config.get_settings() -> Settings`（`lru_cache`）
  - `app.db.Base`、`app.db.engine`、`app.db.AsyncSessionLocal`（`async_sessionmaker[AsyncSession]`）、`async def init_db() -> None`
  - `app.models.User`（`id`、`username`、`password_hash`、`created_at`）、`app.models.Conversation`（`id`、`user_id`、`title`、`created_at`、`updated_at`、`messages` 关系，级联删除）、`app.models.Message`（`id`、`conversation_id`、`role`、`content`、`reasoning_content`、`server_tool_calls`、`citations`、`model`、`thinking`、`web_search`、`status`、`created_at`）
  - `Message.CONTENT_TYPE` = `Text().with_variant(LONGTEXT(), "mysql")`，`server_tool_calls` / `citations` 用 `JSON`

- [ ] **Step 1: 初始化仓库与目录**

```powershell
cd D:\study\six\exam\1\project
git init
New-Item -ItemType Directory -Force backend\app\routers, backend\app\services, backend\tests
```

- [ ] **Step 2: 写 `.gitignore`**（内容：`.venv/`、`__pycache__/`、`.env`、`*.db`、`node_modules/`、`dist/`、`.pytest_cache/`）

- [ ] **Step 3: 写 `docker-compose.yml`**，只起 MySQL 8.4：库 `deepseek_chat`，用户 `chatuser` / 密码 `chatpass`，root 密码 `rootpass`，映射 `3306:3306`，命名卷 `mysql_data` 持久化，`healthcheck` 用 `mysqladmin ping`。启动并确认：

```powershell
docker compose up -d
docker compose ps   # 期望 mysql 状态 healthy
```

- [ ] **Step 4: 写依赖文件**

`backend/requirements.txt`：

```
fastapi==0.115.6
uvicorn[standard]==0.34.0
sqlalchemy[asyncio]==2.0.36
aiomysql==0.2.0
pydantic==2.10.4
pydantic-settings==2.7.0
passlib[bcrypt]==1.7.4
bcrypt==4.2.1
PyJWT==2.10.1
httpx==0.28.1
python-multipart==0.0.20
```

`backend/requirements-dev.txt`：

```
pytest==8.3.4
pytest-asyncio==0.25.0
aiosqlite==0.20.0
```

- [ ] **Step 5: 建虚拟环境并安装**

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
```

- [ ] **Step 6: 写 `backend/.env.example`**（照规格第 11 节原样，`DATABASE_URL=mysql+aiomysql://chatuser:chatpass@127.0.0.1:3306/deepseek_chat`），再复制为 `.env` 并填入真实 `DEEPSEEK_API_KEY`。

- [ ] **Step 7: 写 `app/config.py` 与 `app/db.py`**

`config.py`：`Settings(BaseSettings)` 从 `.env` 读，字段见 Interfaces；`get_settings()` 加 `lru_cache`。
`db.py`：`engine = create_async_engine(get_settings().database_url, echo=False, pool_pre_ping=True)`；`AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)`；`Base(DeclarativeBase)`；`init_db()` 用 `engine.begin()` + `run_sync(Base.metadata.create_all)`。

- [ ] **Step 8: 写失败测试 `backend/tests/test_models.py`**

```python
async def test_message_defaults_and_cascade(session):
    user = User(username="alice", password_hash="x")
    conv = Conversation(user_id=user.id, title="新对话")
    session.add_all([user, conv])
    await session.commit()
    msg = Message(conversation_id=conv.id, role="assistant", content="hi", status="completed")
    session.add(msg)
    await session.commit()
    assert msg.id is not None
    assert conv.messages[0].content == "hi"
    await session.delete(conv)
    await session.commit()
    remaining = (await session.execute(select(Message))).scalars().all()
    assert remaining == []
```

`conftest.py`：每个测试用独立 `sqlite+aiosqlite:///:memory:` engine（`create_async_engine(..., poolclass=StaticPool)`）建全部表，`async def session` fixture 产出 `AsyncSession`，测试结束 dispose。

- [ ] **Step 9: 运行测试确认失败**

```powershell
cd backend
.venv\Scripts\python.exe -m pytest tests/test_models.py -v
```

期望：`ImportError: cannot import name 'User'`（models 尚未实现）。

- [ ] **Step 10: 实现 `app/models.py`**

按 Interfaces 定义三张表；`Conversation.messages` 用 `relationship(back_populates="conversation", cascade="all, delete-orphan", order_by="Message.id")`；`Message.conversation_id` 外键带 `ondelete="CASCADE"`；`status` 用 `String(16)` 默认 `"completed"`。

- [ ] **Step 11: 运行测试确认通过**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_models.py -v
```

期望：`1 passed`。

- [ ] **Step 12: 提交**

```powershell
git add .gitignore docker-compose.yml backend
git commit -m "chore: 初始化仓库、MySQL 编排与数据库模型"
```

---

### Task 2: 密码哈希与 JWT

**Files:**
- Create: `backend/app/security.py`
- Test: `backend/tests/test_security.py`

**Interfaces:**
- Produces（后续任务全部依赖这四个函数名）：
  - `hash_password(password: str) -> str`
  - `verify_password(password: str, password_hash: str) -> bool`
  - `create_access_token(user_id: int) -> str`
  - `decode_access_token(token: str) -> int | None`（无效/过期返回 `None`）

- [ ] **Step 1: 写失败测试 `tests/test_security.py`**

```python
def test_hash_and_verify_roundtrip():
    h = hash_password("secret1")
    assert h != "secret1"
    assert h.startswith("$2b$")
    assert verify_password("secret1", h) is True
    assert verify_password("wrong", h) is False

def test_token_roundtrip_and_garbage():
    tok = create_access_token(42)
    assert decode_access_token(tok) == 42
    assert decode_access_token("not-a-jwt") is None
```

- [ ] **Step 2: 运行确认失败**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_security.py -v
```

期望：`ImportError`（security 不存在）。

- [ ] **Step 3: 实现 `app/security.py`**

`CryptContext(schemes=["bcrypt"], deprecated="auto")`；JWT 用 `jwt.encode({"sub": str(user_id), "exp": now + minutes}, secret, algorithm="HS256")`；解码用 `jwt.decode(..., algorithms=["HS256"])` 并捕获 `jwt.PyJWTError` 返回 `None`。

- [ ] **Step 4: 运行确认通过**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_security.py -v
```

期望：`2 passed`。

- [ ] **Step 5: 提交**

```powershell
git add backend/app/security.py backend/tests/test_security.py
git commit -m "feat: bcrypt 密码哈希与 JWT 签发校验"
```

---

### Task 3: 认证路由与依赖

**Files:**
- Create: `backend/app/schemas.py`、`backend/app/deps.py`、`backend/app/routers/__init__.py`、`backend/app/routers/auth.py`、`backend/app/main.py`
- Test: `backend/tests/test_auth.py`

**Interfaces:**
- Consumes: Task 2 的四个函数；Task 1 的 `User`、`AsyncSessionLocal`。
- Produces:
  - `app.schemas.RegisterRequest(username: str, password: str)`、`app.schemas.TokenResponse(access_token: str, token_type: str = "bearer", username: str)`
  - `app.deps.get_db() -> AsyncIterator[AsyncSession]`、`app.deps.get_current_user(credentials, db) -> User`
  - `app.main.create_app() -> FastAPI`（挂 `/api` 前缀路由，注册 `app.state.session_factory = AsyncSessionLocal`，`init_db` 在 lifespan 启动时执行）
  - `app.main.app`（模块级实例）

- [ ] **Step 1: 写失败测试 `tests/test_auth.py`**

```python
async def test_register_then_me(client):
    r = await client.post("/api/auth/register", json={"username": "alice", "password": "secret1"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    assert r.json()["username"] == "alice"
    r2 = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r2.status_code == 200 and r2.json()["username"] == "alice"

async def test_duplicate_username_conflicts(client):
    await client.post("/api/auth/register", json={"username": "bob", "password": "secret1"})
    r = await client.post("/api/auth/register", json={"username": "bob", "password": "secret2"})
    assert r.status_code == 409

async def test_short_password_rejected(client):
    r = await client.post("/api/auth/register", json={"username": "carol", "password": "12345"})
    assert r.status_code == 400

async def test_login_wrong_password(client):
    await client.post("/api/auth/register", json={"username": "dave", "password": "secret1"})
    r = await client.post("/api/auth/login", json={"username": "dave", "password": "nope123"})
    assert r.status_code == 401

async def test_me_requires_token(client):
    assert (await client.get("/api/auth/me")).status_code == 401
```

`conftest.py` 增加 `client` fixture：`httpx.AsyncClient(transport=ASGITransport(app=create_app()), base_url="http://test")`，并用 `app.dependency_overrides[get_db]` 指向测试 session 工厂（覆盖每个请求新建 session → 都用同一个内存库）。

- [ ] **Step 2: 运行确认失败**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_auth.py -v
```

期望：`ModuleNotFoundError: app.main`。

- [ ] **Step 3: 实现 `app/schemas.py`（先只放认证相关）**

`username: str = Field(min_length=1, max_length=32)`；`password: str`（**故意不设 `min_length`**：长度校验放路由里，使过短返回 400 而不是 Pydantic 的 422；路由同时校验 ≤ 72 字节，bcrypt 上限）。

- [ ] **Step 4: 实现 `app/deps.py`**

`get_db` 用 `AsyncSessionLocal()` 的 `async with`；`get_current_user` 用 `HTTPBearer(auto_error=False)` 取 token，`decode_access_token` 为 `None` 或用户不存在 → `HTTPException(401)`。

- [ ] **Step 5: 实现 `app/routers/auth.py`**

三个端点：`register`（用户名已存在 → 409；密码长度 < 6 或 > 72 字节 → 400）、`login`（用户不存在或密码错 → 401，文案统一「用户名或密码错误」；密码长度非法同样 400）、`me`（返回 `{"id", "username"}`）。

- [ ] **Step 6: 实现 `app/main.py`**

`create_app()` 里 `app.include_router(auth.router, prefix="/api")`、`app.state.session_factory = AsyncSessionLocal`、lifespan 内 `await init_db()`。**不设全局 CORS** —— 开发期靠前端 Vite 代理，避免额外配置面。

- [ ] **Step 7: 运行确认通过**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_auth.py -v
```

期望：`5 passed`。

- [ ] **Step 8: 提交**

```powershell
git add backend/app
git commit -m "feat: 注册/登录/当前用户接口与应用装配"
```

---

### Task 4: 会话 CRUD

**Files:**
- Create: `backend/app/routers/conversations.py`
- Modify: `backend/app/schemas.py`（追加会话/消息 schema）、`backend/app/main.py`（挂路由）
- Test: `backend/tests/test_conversations.py`

**Interfaces:**
- Consumes: Task 3 的 `get_current_user`、`get_db`。
- Produces:
  - 路由：`GET /api/conversations`、`POST /api/conversations`、`PATCH /api/conversations/{id}`、`DELETE /api/conversations/{id}`、`GET /api/conversations/{id}/messages`
  - `app.schemas.ConversationOut(id: int, title: str, updated_at: datetime)`、`ConversationRename(title: str)`、`MessageOut(id, role, content, reasoning_content, citations, model, thinking, web_search, status, created_at)`
  - `app.routers.conversations.get_owned_conversation(conversation_id: int, user: User, db: AsyncSession) -> Conversation`（跨用户 404 的唯一出口，供聊天路由复用）

- [ ] **Step 1: 写失败测试 `tests/test_conversations.py`**

```python
async def test_create_list_rename_delete(client, auth):
    h = await auth("alice")
    r = await client.post("/api/conversations", headers=h)
    cid = r.json()["id"]
    assert r.json()["title"] == "新对话"

    names = [c["title"] for c in (await client.get("/api/conversations", headers=h)).json()]
    assert "新对话" in names

    r = await client.patch(f"/api/conversations/{cid}", json={"title": "  旅行计划  "}, headers=h)
    assert r.json()["title"] == "旅行计划"

    assert (await client.delete(f"/api/conversations/{cid}", headers=h)).status_code == 204

async def test_blank_or_long_title_rejected(client, auth):
    h = await auth("bob")
    cid = (await client.post("/api/conversations", headers=h)).json()["id"]
    assert (await client.patch(f"/api/conversations/{cid}", json={"title": "   "}, headers=h)).status_code == 400
    assert (await client.patch(f"/api/conversations/{cid}", json={"title": "x" * 101}, headers=h)).status_code == 400

async def test_cross_user_access_is_404(client, auth):
    a, b = await auth("alice"), await auth("bob")
    cid = (await client.post("/api/conversations", headers=a)).json()["id"]
    assert (await client.get(f"/api/conversations/{cid}/messages", headers=b)).status_code == 404
    assert (await client.patch(f"/api/conversations/{cid}", json={"title": "抢"}, headers=b)).status_code == 404
    assert (await client.delete(f"/api/conversations/{cid}", headers=b)).status_code == 404

async def test_list_is_sorted_by_updated_at_desc(client, auth):
    h = await auth("carol")
    first = (await client.post("/api/conversations", headers=h)).json()["id"]
    second = (await client.post("/api/conversations", headers=h)).json()["id"]
    listed = (await client.get("/api/conversations", headers=h)).json()
    assert [c["id"] for c in listed][:2] == [second, first]
```

`conftest.py` 增加 `auth` fixture：注册给定用户名并返回 `{"Authorization": "Bearer <token>"}`。

- [ ] **Step 2: 运行确认失败**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_conversations.py -v
```

期望：404（路由未挂）。

- [ ] **Step 3: 追加 schema**

`ConversationRename.title: str` 不加任何 Pydantic 约束，校验全放路由里（strip 后长度 1–100，否则 `HTTPException(400)`），以保证规格要求的 400 而不会被 Pydantic 提前转成 422。

- [ ] **Step 4: 实现 `routers/conversations.py`**

`get_owned_conversation` 用 `select(Conversation).where(Conversation.id == cid, Conversation.user_id == user.id)`，`scalar_one_or_none()` 为 `None` → `HTTPException(404)`。列表按 `Conversation.updated_at.desc()`。删除用 `db.delete(conv)`，外键 `ON DELETE CASCADE` 清消息；SQLite 测试需在连接上 `PRAGMA foreign_keys=ON`（写进 conftest）。

- [ ] **Step 5: 挂路由并运行测试**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_conversations.py -v
```

期望：`4 passed`。

- [ ] **Step 6: 提交**

```powershell
git add backend/app backend/tests
git commit -m "feat: 会话增删改查与跨用户隔离"
```

---

### Task 5: 历史拼装（纯函数）

**Files:**
- Create: `backend/app/services/__init__.py`、`backend/app/services/history.py`
- Test: `backend/tests/test_history.py`

**Interfaces:**
- Consumes: Task 1 的 `Message` 模型字段。
- Produces：
  - `build_messages(history: Sequence[Message], pending_content: str) -> list[dict]`
  - `should_declare_tools(history: Sequence[Message], web_search: bool) -> bool`
  - `build_payload(history, pending_content: str, model: str, thinking: bool, web_search: bool, enable_title: bool) -> dict`（返回完整上游请求体）

- [ ] **Step 1: 写失败测试 `tests/test_history.py`**

```python
def msg(role, content, **kw):
    return Message(conversation_id=1, role=role, content=content, **kw)

def test_plain_history_shape():
    out = build_messages([msg("user", "你好"), msg("assistant", "你好！")], "继续")
    assert out == [
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "你好！"},
        {"role": "user", "content": "继续"},
    ]

def test_tools_stay_declared_when_history_has_search():
    old = msg("assistant", "答案", server_tool_calls=[{"index": 0, "calls": []}], reasoning_content="想")
    assert should_declare_tools([old], web_search=False) is True
    payload = build_payload([old], "继续", "deepseek-flash", True, False, False)
    assert payload["tools"] == [{"type": "deepseek_web_search"}]
    assert payload["messages"][0]["reasoning_content"] == "想"
    assert payload["messages"][0]["server_tool_calls"] == [{"index": 0, "calls": []}]

def test_empty_aborted_assistant_is_dropped():
    history = [msg("user", "问"), msg("assistant", "", status="aborted")]
    assert build_messages(history, "再问") == [
        {"role": "user", "content": "问"},
        {"role": "user", "content": "再问"},
    ]

def test_thinking_switch_mapping():
    on = build_payload([], "hi", "deepseek-v4-pro", True, False, False)
    assert on["thinking"] == {"type": "enabled"} and on["reasoning_effort"] == "high"
    off = build_payload([], "hi", "deepseek-v4-pro", False, False, False)
    assert off["thinking"] == {"type": "disabled"} and "reasoning_effort" not in off
    assert "tools" not in off

def test_title_only_for_first_turn():
    assert build_payload([], "hi", "deepseek-flash", False, False, True)["title"] == {"enabled": True}
    assert "title" not in build_payload([msg("user", "旧")], "hi", "deepseek-flash", False, False, True)
```

- [ ] **Step 2: 运行确认失败**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_history.py -v
```

期望：`ModuleNotFoundError: app.services.history`。

- [ ] **Step 3: 实现 `services/history.py`**

`build_messages`：跳过 `role == "assistant"` 且 `content` 为空且 `status in {"aborted", "failed"}` 的消息；助手消息带非空 `reasoning_content` 时输出 `reasoning_content`，带 `server_tool_calls` 时输出该字段；末尾追加 `{"role": "user", "content": pending_content}`。
`should_declare_tools`：`web_search` 为真，或任一助手消息 `server_tool_calls` 非空。
`build_payload`：组装 `model`、`messages`、`stream: True`、`thinking`、可选 `reasoning_effort`、可选 `tools`、可选 `title`。

- [ ] **Step 4: 运行确认通过**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_history.py -v
```

期望：`5 passed`。

- [ ] **Step 5: 提交**

```powershell
git add backend/app/services backend/tests/test_history.py
git commit -m "feat: 上游请求体与历史拼装"
```

---

### Task 6: 上游流翻译

**Files:**
- Create: `backend/app/services/deepseek.py`
- Test: `backend/tests/test_deepseek_stream.py`

**Interfaces:**
- Consumes: Task 5 的 `build_payload`。
- Produces：
  - `class StreamState`（`content: str`、`reasoning_content: str`、`server_tool_calls: list[dict]`、`citations: list[dict]`、`title: str | None`、`usage: dict`）
  - `async def stream_upstream(payload: dict, *, state: StreamState, client: httpx.AsyncClient | None = None) -> AsyncIterator[tuple[str, object]]`（产出 `(event_name, data)`，并就地写入 `state`；各事件写入顺序见实现步骤）
  - `def sse_format(event: str, data: object) -> str`（返回 `event: {e}\ndata: {json}\n\n`）
  - 无模块级长驻 client：每次调用自建 `httpx.AsyncClient` 并在 `finally` 中关闭，测试通过 `client` 参数注入 `MockTransport`

- [ ] **Step 1: 写失败测试 `tests/test_deepseek_stream.py`**，用 `httpx.MockTransport` 返回固定 SSE：

```python
UPSTREAM = """data: {"choices":[{"delta":{"reasoning_content":"先想"}}]}

data: {"choices":[{"delta":{"reasoning_content":"一想"}}]}

data: {"choices":[{"delta":{"content":"答案"}}]}

data: {"choices":[{"delta":{"content":"如下"},"finish_reason":"stop",
"annotations":[{"title":"Example","url":"https://example.com"}],
"server_tool_calls":[{"index":0,"calls":[{"id":"srvtoolu_1","kind":"search","signature":"sig"}]}],
"title":"示例标题"}],"usage":{"total_tokens":42}}

data: [DONE]

"""

async def test_stream_translation():
    state = StreamState()
    events = [e async for e in stream_upstream(payload, client=client_with(UPSTREAM), state=state)]
    assert [e[0] for e in events] == ["reasoning", "reasoning", "content", "content", "citations", "title"]
    assert state.reasoning_content == "先想一想"
    assert state.content == "答案如下"
    assert state.citations == [{"title": "Example", "url": "https://example.com"}]
    assert state.server_tool_calls == [{"index": 0, "calls": [{"id": "srvtoolu_1", "kind": "search", "signature": "sig"}]}]
    assert state.title == "示例标题"
    assert state.usage == {"total_tokens": 42}

async def test_upstream_429_surfaces_error_event():
    events = [e async for e in stream_upstream(payload, client=status_client(429), state=StreamState())]
    assert events == [("error", {"message": "上游 429：请求过于频繁"})]
```

`payload` 与 client 由 fixture 提供；`stream_upstream` 的 `state` 为必需关键字参数。

- [ ] **Step 2: 运行确认失败**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_deepseek_stream.py -v
```

- [ ] **Step 3: 实现 `services/deepseek.py`**

用 `client.stream("POST", f"{base}/chat/completions", json=payload, headers={"Authorization": f"Bearer {key}"}, timeout=httpx.Timeout(10.0, read=300.0))` 逐行读 `resp.aiter_lines()`；以空行切块，取 `data:` 行；`[DONE]` 结束。
每个 chunk：`delta.reasoning_content` 非空 → 追加 state 并 yield `("reasoning", {"delta": ...})`；`delta.content` 非空 → 同理 `("content", ...)`；`delta.server_tool_calls` 存在 → 存 state 并 yield `("search", {"status": "done", "count": sum(len(s.get("calls", [])) for s in ...)})`；`delta.annotations` 存在 → 存 state 并 yield `("citations", [...])`；`delta.title` 存在 → 存 state 并 yield `("title", {"title": ...})`；`usage` 存入 state。
HTTP 状态 ≥ 400：读 body 片段，yield `("error", {"message": f"上游 {status}：{短消息}"})` 并 `return`（429/401/403/5xx 各给中文短句）。`httpx.RequestError` 同样收敛为 `("error", ...)`。

- [ ] **Step 4: 运行确认通过**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_deepseek_stream.py -v
```

期望：`2 passed`。

- [ ] **Step 5: 提交**

```powershell
git add backend/app/services/deepseek.py backend/tests/test_deepseek_stream.py
git commit -m "feat: 上游 SSE 解析与事件翻译"
```

---

### Task 7: 聊天流路由

**Files:**
- Create: `backend/app/routers/chat.py`
- Modify: `backend/app/schemas.py`（`ChatRequest`）、`backend/app/main.py`（挂路由）
- Test: `backend/tests/test_chat_stream.py`

**Interfaces:**
- Consumes: Task 4 的 `get_owned_conversation`；Task 5 的 `build_payload`；Task 6 的 `stream_upstream`、`StreamState`、`sse_format`；`app.state.session_factory`。
- Produces：
  - `app.schemas.ChatRequest(conversation_id: int, content: str, model: Literal["deepseek-flash", "deepseek-v4-pro"], thinking: bool, web_search: bool)`
  - `POST /api/chat/stream`，响应 `media_type="text/event-stream"`，响应头 `Cache-Control: no-cache`、`X-Accel-Buffering: no`
  - 事件顺序：可选的 `search`/`reasoning`/`content` 若干 → 可选 `citations`/`title` → 必发 `done`（`{"message_id": int, "usage": {...}}`）或 `error`

- [ ] **Step 1: 写失败测试 `tests/test_chat_stream.py`**

用 `httpx.MockTransport` 替换 `services.deepseek` 的 client 工厂，覆盖四条：

```python
async def test_stream_persists_completed_message(client, auth, session):
    h = await auth("alice")
    cid = (await client.post("/api/conversations", headers=h)).json()["id"]
    async with client.stream("POST", "/api/chat/stream", headers=h, json={
        "conversation_id": cid, "content": "hi", "model": "deepseek-flash",
        "thinking": True, "web_search": False}) as r:
        body = "".join([chunk async for chunk in r.aiter_text()])
    assert "event: content" in body and "event: done" in body
    msgs = (await client.get(f"/api/conversations/{cid}/messages", headers=h)).json()
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    assert msgs[0]["model"] == "deepseek-flash" and msgs[0]["thinking"] is True
    assert msgs[1]["status"] == "completed" and msgs[1]["reasoning_content"] == "先想"

async def test_conflict_while_streaming(client, auth, session): ...   # 预置一条 status="streaming" 助手消息 → 409

async def test_upstream_error_marks_failed(client, auth, session): ...  # 上游 500 → 含 event: error，助手消息 status="failed"

async def test_title_saved_on_first_turn(client, auth, session): ...   # 上游返回 delta.title → 会话标题被改写

async def test_cancel_persists_aborted(client, auth, session): ...     # 流被中途关闭 → 已收到内容保留，status="aborted"
```

- [ ] **Step 2: 运行确认失败**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_chat_stream.py -v
```

期望：404（路由未挂）。

- [ ] **Step 3: 实现 `ChatRequest` schema**

`content` 用 `str` + 路由内校验（`strip()` 后为空 → 400；长度 > 20000 → 400），与标题同样理由避开 422；`model` 用 `Literal` 限定两个 ID（非法值 422 可接受，因为前端只会传合法值）。

- [ ] **Step 4: 实现 `routers/chat.py`**

流程固定：
1. `get_owned_conversation`；
2. 查该会话是否存在 `status == "streaming"` 的助手消息 → `HTTPException(409, "该会话正在生成回复")`；
3. 写入用户消息（带 `model`/`thinking`/`web_search`，`status="completed"`），刷新 `conv.updated_at`，提交；
4. 用 `request.app.state.session_factory()` 开**独立 session**（生成器内使用，避免请求依赖离开后 session 关闭）：读历史 → `build_payload` → 建助手消息 `status="streaming"` → 提交；
5. `StreamingResponse(gen(), media_type="text/event-stream")`；`gen` 内 `async for (event, data) in stream_upstream(payload, state=state)`：转发 `sse_format(event, data)`；收到 `error` 事件时置 `failed = True` 并继续趟完生成器后收敛。
6. 结束（正常或 `asyncio.CancelledError`）：用新 session 写回 `state` 的全部字段，`status` 置 `completed`/`aborted`；正常结束时先 yield `done`；
7. `title` 非空且会话标题仍为「新对话」时改写标题；标题缺失且首轮时以 `content[:20]` 兜底。

- [ ] **Step 5: 运行确认通过**

```powershell
.venv\Scripts\python.exe -m pytest tests/test_chat_stream.py -v
```

期望：`5 passed`。

- [ ] **Step 6: 全量测试**

```powershell
.venv\Scripts\python.exe -m pytest -v
```

期望：全部通过（约 17 个用例）。

- [ ] **Step 7: 提交**

```powershell
git add backend/app backend/tests
git commit -m "feat: SSE 聊天流式接口与落库"
```

---

### Task 8: 冒烟与交付说明

**Files:**
- Create: `backend/README.md`
- Modify: 无

**Interfaces:**
- Produces：可运行的真实服务入口 `uvicorn app.main:app --reload --port 8000`，以及给前端计划的接口契约（即规格第 8 节）。

- [ ] **Step 1: 启动真实服务**

```powershell
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

期望：`Application startup complete.`，且 MySQL 中已出现 `users`/`conversations`/`messages` 三张表（`docker compose exec mysql mysql -uchatuser -pchatpass deepseek_chat -e "show tables;"`）。

- [ ] **Step 2: 用 curl 验证真实链路**（需 `.env` 已填真实 Key）

```powershell
$tok = (Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/auth/register -ContentType 'application/json' -Body '{"username":"smoke","password":"secret1"}').access_token
$conv = (Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/conversations -Headers @{Authorization="Bearer $tok"}).id
curl.exe -N -X POST http://127.0.0.1:8000/api/chat/stream -H "Authorization: Bearer $tok" -H "Content-Type: application/json" -d "{\"conversation_id\":$conv,\"content\":\"用一句话介绍你自己\",\"model\":\"deepseek-flash\",\"thinking\":true,\"web_search\":false}"
```

期望：终端逐行出现 `event: reasoning` / `event: content` / `event: done`，最后 `done` 带 `message_id`。

- [ ] **Step 3: 打开 API 文档核对契约**

浏览器访问 `http://127.0.0.1:8000/docs`，确认五个会话接口与 `/api/chat/stream` 均在列，字段名与规格第 8 节一致。

- [ ] **Step 4: 写 `backend/README.md`**：环境要求（Python 3.13、Docker）、`docker compose up -d`、建 venv、填 `.env`、跑测试、起服务、冒烟命令。

- [ ] **Step 5: 提交**

```powershell
git add backend/README.md
git commit -m "docs: 后端运行说明"
```

---

## 完成后交给前端计划的契约清单

| 前端需要 | 后端已提供 |
|---|---|
| 登录/注册 | `POST /api/auth/register`、`POST /api/auth/login` → `{access_token, token_type, username}` |
| 当前用户 | `GET /api/auth/me` → `{id, username}` |
| 会话列表 | `GET /api/conversations` → `[{id, title, updated_at}]` |
| 新建 | `POST /api/conversations` → `{id, title, updated_at}` |
| 重命名 | `PATCH /api/conversations/{id}` body `{title}` |
| 删除 | `DELETE /api/conversations/{id}` → 204 |
| 历史 | `GET /api/conversations/{id}/messages` → `[{id, role, content, reasoning_content, citations, model, thinking, web_search, status, created_at}]` |
| 对话 | `POST /api/chat/stream` body `{conversation_id, content, model, thinking, web_search}`，SSE 事件见规格 8.2 |
