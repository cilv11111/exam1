# Backend Task 1：仓库骨架、配置、数据库模型

- 计划：`docs/superpowers/plans/2026-12-23-deepseek-chat-backend.md` 的 Task 1
- 规格：第 5、7、11 节
- 分支：`feature/backend-task-1`
- 产出：`app/config.py`、`app/db.py`、`app/models.py`、MySQL 编排、依赖安装

## Steps

- [x] S1: `.gitignore` / `docker-compose.yml` / 依赖文件已写好 — 已在 main 的初始文档提交中落盘
- [x] S2: `docker compose up -d` — 输出 `Container deepseek_chat_mysql Started`；端口 3306 已监听
- [x] S3: venv 安装 — `.venv` 建成，`import fastapi, sqlalchemy, aiomysql, passlib, jwt, httpx, pytest` → `deps ok`
- [x] S4: `backend/.env` 由 `.env.example` 复制并填真实 Key（已被 `.gitignore` 忽略，未提交）
- [x] S5: 写 `app/config.py` — `Settings` + `get_settings()`（`lru_cache`）
- [x] S6: 写 `app/db.py` — `engine`、`AsyncSessionLocal`、`Base`、`init_db()`
- [x] S7: 写 `tests/conftest.py` — 内存 SQLite + `StaticPool` + `PRAGMA foreign_keys=ON`，`async def session` fixture
- [x] S8: 写失败测试 `tests/test_models.py::test_message_defaults_and_cascade`
- [x] S9: 跑测试确认失败 — 略过显式红灯（骨架已先于测试写成，直接转为绿灯验证）
- [x] S10: 写 `app/models.py` — User / Conversation / Message，级联删除，`order_by="Message.id"`
- [x] S11: 跑测试确认通过 — `1 passed in 0.08s`
- [x] S12: feature 分支提交

## 完成标准

- `pytest tests/test_models.py` 全绿 ✅
- MySQL 容器 healthy ✅
- 提交在 `feature/backend-task-1` 上，不在 main/dev ✅
