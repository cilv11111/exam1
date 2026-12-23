# Frontend Task 4：聊天 store

- 计划：Task 4（前端）
- 规格：第 9 节交互
- 分支：`feature/frontend-task-4`

## Steps

- [ ] S1: 写 `types.ts`（Conversation / Message / Citation）
- [ ] S2: 写 `api/conversations.ts`（list / create / rename / remove / messages）
- [ ] S3: 写 `stores/chat.ts` 读路径（loadConversations / select / newConversation / renameConversation / deleteConversation）
- [ ] S4: 写 `send()`（本地占位消息 → streamChat → 事件写回 → 收尾刷新列表）
- [ ] S5: 写 `stop()`（AbortController）与 `reset()`
- [ ] S6: feature 分支提交

## 状态字段

`conversations`、`activeId`、`messages`、`streaming`、`streamError`、`searching`

## 陷阱

- `reasoning` / `content` 累加后**经 50ms 节流**再触发渲染，否则每个 token 重排会卡
- `onClose("aborted")` → 助手消息 `status="aborted"`，保留已收到内容
- 删除当前会话 → 清空 `messages` 与 `activeId`，回空状态
- `id` 缺失（新建会话）时先建会话再发
