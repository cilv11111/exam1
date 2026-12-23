# Backend Task 4：会话 CRUD

- 计划：Task 4（后端）
- 规格：第 7、8 节
- 分支：`feature/backend-task-4`
- 产出：`app/routers/conversations.py` + schema 追加 + 路由挂载

## Steps

- [ ] S1: 写失败测试 `tests/test_conversations.py`（增删改查、空白/超长标题 400、跨用户 404、列表排序）
- [ ] S2: `conftest.py` 增加 `auth` fixture（注册并返回 Bearer 头）；SQLite 连接上开 `PRAGMA foreign_keys=ON`
- [ ] S3: 跑测试确认失败（404，路由未挂）
- [ ] S4: 追加 `ConversationOut` / `ConversationRename` / `MessageOut`（`title` 不加 Pydantic 约束）
- [ ] S5: 写 `get_owned_conversation()`（跨用户 404 的唯一出口，聊天路由要复用）
- [ ] S6: 写五个端点（list / create / rename / delete / messages）
- [ ] S7: 挂路由到 `main.py`
- [ ] S8: 跑测试确认通过（4 passed）
- [ ] S9: feature 分支提交

## 陷阱

- 标题 strip 后长度 1–100，否则 **400**（路由内校验）
- 删除必须级联清消息；SQLite 需 `PRAGMA foreign_keys=ON` 才生效
- 列表按 `updated_at DESC`
