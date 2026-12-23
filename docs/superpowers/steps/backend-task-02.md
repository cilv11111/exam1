# Backend Task 2：密码哈希与 JWT

- 计划：Task 2（后端）
- 规格：第 8 节鉴权、第 11 节配置
- 分支：`feature/backend-task-2`
- 产出：`app/security.py`

## Steps

- [x] S1: 写失败测试 `tests/test_security.py` — 两条用例落盘
- [x] S2: 跑测试确认失败 — `ModuleNotFoundError: No module named 'app.security'`
- [x] S3: 写 `app/security.py` — `hash_password` / `verify_password` / `create_access_token` / `decode_access_token`
- [x] S4: 跑测试确认通过 — `2 passed in 0.64s`
- [x] S5: feature 分支提交

## 接口（后续任务依赖，名字不得改）

- `hash_password(password: str) -> str`
- `verify_password(password: str, password_hash: str) -> bool`
- `create_access_token(user_id: int) -> str`
- `decode_access_token(token: str) -> int | None`

## 完成标准

- bcrypt scheme；HS256；过期时间取 `JWT_EXPIRES_MINUTES`
- 解码异常一律返回 `None`，不抛
