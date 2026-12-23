# Frontend Task 6：消息渲染

- 分支：`feature/frontend-task-6`
- 计划：Task 6（前端）

## Steps

- [ ] S1: 写 `components/Markdown.tsx`（react-markdown + remark-gfm + Prism 代码高亮；外链 `rel="noreferrer"`）
- [ ] S2: 写 `SafeMarkdown`（渲染异常降级为 `<pre>`，防半个代码块崩页）
- [ ] S3: 写 `components/ReasoningPanel.tsx`（流式展开、完成后折叠、内容为空不渲染）
- [ ] S4: 写 `components/Citations.tsx`（「参考来源」列表，空则不渲染）
- [ ] S5: 写 `MessageBubble.tsx` / `MessageList.tsx`（用户右、助手左；failed 红提示、aborted 灰「已停止」；自动滚底）
- [ ] S6: 手测（代码块/表格渲染、中途停止、错误文案）
- [ ] S7: feature 分支提交
