# Frontend Task 3：SSE 解析器与节流

- 计划：Task 3（前端）
- 规格：第 8.2、9 节
- 分支：`feature/frontend-task-3`

## Steps

- [ ] S1: 写失败单测 `lib/throttle.test.ts`（窗口内只执行一次、cancel 后不执行）
- [ ] S2: 写失败单测 `api/sse.test.ts`（解析事件块、abort → aborted）
- [ ] S3: 跑 `pnpm vitest run` 确认失败
- [ ] S4: 写 `lib/throttle.ts`（`createThrottled(fn, ms)`)
- [ ] S5: 写 `api/sse.ts`（`streamChat(body, {onEvent, onClose, signal}, fetchImpl?)`）
- [ ] S6: 跑 `pnpm vitest run` 确认通过
- [ ] S7: feature 分支提交

## 接口

```ts
type ChatEvent = { event: "reasoning" | "content" | "search" | "citations" | "title" | "done" | "error"; data: unknown }
streamChat(body: ChatRequestBody, handlers: { onEvent(e: ChatEvent): void; onClose(r: "done" | "error" | "aborted"): void; signal: AbortSignal }, fetchImpl?: typeof fetch): Promise<void>
```

## 陷阱

- 必须用 `fetch` + `ReadableStream`，**不能用 EventSource**（不支持 POST 与 Authorization）
- 以 `\n\n` 切块，容忍 `data:` 跨行
- `done` 后停止读流
