# Backend Task 3：认证路由与依赖

- 计划：Task 3（后端）
- 规格：第 8 节、第 10 节错误码
- 分支：`feature/backend-task-3`
- 产出：`app/schemas.py`、`app/deps.py`、`app/routers/auth.py`、`app/main.py`

## Steps

- [ ] S1: 写失败测试 `tests/test_auth.py`（注册→me、重名 409、短密码 400、错密码 401、无 token 401）
- [ ] S2: `conftest.py` 增加 `client` fixture（ASGITransport + `get_db` 覆盖到测试 session）
- [ ] S3: 跑测试确认失败（ModuleNotFoundError: app.main）
- [ ] S4: 写 `app/schemas.py` 认证部分（`RegisterRequest`、`TokenResponse`；`password` 不设 `min_length`）
- [ ] S5: 写 `app/deps.py`（`get_db`、`get_current_user`）
- [ ] S6: 写 `app/routers/auth.py`（register / login / me；长度校验在路由内返回 400）
- [ ] S7: 写 `app/main.py`（`create_app()`、`app.state.session_factory`、lifespan 内 `init_db()`；不设 CORS）
- [ ] S8: 跑测试确认通过（5 passed）
- [ ] S9: feature 分支提交

## 陷阱（必须遵守）

- 密码 < 6 位或 > 72 字节 → **400**，不是 422（所以不能用 Pydantic `min_length`）
- 登录失败文案统一「用户名或密码错误」，不区分用户不存在与密码错
