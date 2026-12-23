# Backend Task 6：上游流翻译

- 计划：Task 6（后端）
- 规格：第 8.2 节事件名
- 分支：`feature/backend-task-6`
- 产出：`app/services/deepseek.py`

## Steps

- [ ] S1: 写失败测试 `tests/test_deepseek_stream.py`（固定 SSE 转译、429 出 error 事件）
- [ ] S2: 跑测试确认失败
- [ ] S3: 写 `StreamState` 数据类
- [ ] S4: 写 `stream_upstream(payload, *, state, client=None)`，按块解析并 yield
- [ ] S5: 写 `sse_format(event, data)`
- [ ] S6: 跑测试确认通过（2 passed）
- [ ] S7: feature 分支提交

## 接口

```python
class StreamState:
    content: str
    reasoning_content: str
    server_tool_calls: list[dict]
    citations: list[dict]
    title: str | None
    usage: dict

async def stream_upstream(payload: dict, *, state: StreamState, client: httpx.AsyncClient | None = None) -> AsyncIterator[tuple[str, object]]
def sse_format(event: str, data: object) -> str
```

## 实现要点

- 无模块级长驻 client；`client is None` 时自建并 `finally` 关闭
- 超时：`httpx.Timeout(10.0, read=300.0)`
- HTTP ≥ 400 → yield `("error", {"message": "上游 4xx/5xx：中文短句"})` 后 return
- `httpx.RequestError` 同样收敛成 `error` 事件
- 事件顺序：reasoning → content → citations → title（最后一块才有的字段只发一次）
