# Backend Task 5：历史拼装（纯函数）

- 计划：Task 5（后端）
- 规格：第 8.1.1、8.3 节
- 分支：`feature/backend-task-5`
- 产出：`app/services/history.py`

## Steps

- [ ] S1: 写失败测试 `tests/test_history.py`（五条：plain 形状、tools 恒声明、空 aborted 丢弃、thinking 映射、title 仅首轮）
- [ ] S2: 跑测试确认失败（ModuleNotFoundError）
- [ ] S3: 写 `build_messages(history, pending_content)`（跳过空内容的 aborted/failed 助手消息）
- [ ] S4: 写 `should_declare_tools(history, web_search)`
- [ ] S5: 写 `build_payload(...)`（含 thinking/reasoning_effort/tools/title 开关）
- [ ] S6: 跑测试确认通过（5 passed）
- [ ] S7: feature 分支提交

## 接口

- `build_messages(history: Sequence[Message], pending_content: str) -> list[dict]`
- `should_declare_tools(history: Sequence[Message], web_search: bool) -> bool`
- `build_payload(history, pending_content: str, model: str, thinking: bool, web_search: bool, enable_title: bool) -> dict`

## 陷阱

- `thinking=True` → `{"thinking":{"type":"enabled"}, "reasoning_effort":"high"}`
- `thinking=False` → `{"thinking":{"type":"disabled"}}`，**且不出现** `reasoning_effort`
- 历史中有 `server_tool_calls` 时即使本次关联网也必须声明 tools
- 助手消息回传 `reasoning_content` 与 `server_tool_calls`；**不构造 `tool` 角色消息**
