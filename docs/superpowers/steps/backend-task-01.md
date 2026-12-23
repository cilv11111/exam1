# Backend Task 1：仓库骨架、配置、数据库模型

- 计划：`docs/superpowers/plans/2026-12-23-deepseek-chat-backend.md` 的 Task 1
- 规格：第 5、7、11 节
- 分支：`feature/backend-task-1`
- 产出：`app/config.py`、`app/db.py`、`app/models.py`、MySQL 编排、依赖安装

## Steps

- [ ] S1: `.gitignore` / `docker-compose.yml` / 依赖文件已写好（已完成后端骨架创建时生成）
- [ ] S2: `docker compose up -d` 并确认 `docker compose ps` 中 mysql 为 healthy
- [ ] S3: `python -m venv .venv` 并安装 `requirements.txt` + `requirements-dev.txt`
- [ ] S4: `backend/.env` 从 `.env.example` 复制并填入真实 `DEEPSEEK_API_KEY`（不得提交）
- [ ] S5: 写 `app/config.py`（`Settings` + `get_settings()`，字段照计划 Interfaces）
- [ ] S6: 写 `app/db.py`（`engine`、`AsyncSessionLocal`、`Base`、`init_db()`）
- [ ] S7: 写 `tests/conftest.py`（内存 SQLite + `StaticPool`，`async def session` fixture）
- [ ] S8: 写失败测试 `tests/test_models.py::test_message_defaults_and_cascade`
- [ ] S9: 跑测试确认失败（ImportError: User）
- [ ] S10: 写 `app/models.py`（User / Conversation / Message，级联删除，`order_by="Message.id"`）
- [ ] S11: 跑测试确认通过（1 passed）
- [ ] S12: feature 分支提交

## 完成标准

- `pytest tests/test_models.py` 全绿
- MySQL 容器 healthy
- 提交在 `feature/backend-task-1` 上，不在 main/dev
