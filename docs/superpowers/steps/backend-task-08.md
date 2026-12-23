# Backend Task 8：冒烟与交付说明

- 计划：Task 8（后端）
- 分支：`feature/backend-task-8`
- 产出：`backend/README.md` + 真实链路冒烟结论

## Steps

- [ ] S1: 起真实服务 `uvicorn app.main:app --port 8000`，确认 `/docs` 可访问
- [ ] S2: 确认 MySQL 中三张表已建（`show tables;`）
- [ ] S3: curl 冒烟：注册 → 建会话 → `/api/chat/stream` 出现 `event: reasoning/content/done`
- [ ] S4: 复核接口契约与规格第 8 节逐字段一致
- [ ] S5: 写 `backend/README.md`
- [ ] S6: feature 分支提交

## 完成标准

- 真实上游能流式返回（非 mock）
- 契约表与实际响应一致，无遗漏字段
