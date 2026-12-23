# Backend Task 7：聊天流路由

- 计划：Task 7（后端）
- 规格：第 8.1、8.1.2、8.2 节
- 分支：`feature/backend-task-7`
- 产出：`app/routers/chat.py`、`ChatRequest`、路由挂载

## Steps

- [ ] S1: 写失败测试 `tests/test_chat_stream.py`（落库 completed、并发 409、上游错 failed、标题写入、中断 aborted）
- [ ] S2: 跑测试确认失败（404）
- [ ] S3: 写 `ChatRequest`（`model` 用 `Literal`；`content` 在路由内校验）
- [ ] S4: 实现 `POST /api/chat/stream` 主流程（校验归属 → 409 检查 → 写用户消息 → 拼历史 → 建 streaming 助手消息 → 流式转发 → 收尾落库）
- [ ] S5: 实现 `asyncio.CancelledError` 分支落 `aborted`
- [ ] S6: 实现标题写入（`delta.title` 优先，缺失且首轮用 `content[:20]` 兜底）
- [ ] S7: 跑单测确认通过（5 passed）
- [ ] S8: 跑全量 `pytest -v`（约 17 用例）
- [ ] S9: feature 分支提交

## 陷阱

- 生成器内必须用 **独立 session**（`request.app.state.session_factory()`），不能复用请求依赖的 session——依赖在流开始后就关闭了
- 存在 `status="streaming"` 的助手消息时再发请求 → **409**
- 响应头 `Cache-Control: no-cache`、`X-Accel-Buffering: no`
- 上游 `error` 事件后助手消息置 `failed`，仍要收尾落库
