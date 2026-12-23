# Frontend Task 2：HTTP 客户端、鉴权 store、登录页

- 计划：Task 2（前端）
- 规格：第 9 节登录页、第 10 节错误码
- 分支：`feature/frontend-task-2`

## Steps

- [ ] S1: 写 `api/http.ts`（`ApiError`、`apiFetch`；**不 import 任何 store**；401 → 清 token + 派发 `ds:unauthorized`）
- [ ] S2: 写 `api/auth.ts`（register / login / me）
- [ ] S3: 写 `stores/auth.ts`（`token`、`username`、`login`、`logout`、`hydrate`）
- [ ] S4: 写 `pages/LoginPage.tsx`（登录/注册 tab、错误就地显示、提交中禁用）
- [ ] S5: `App.tsx` 加 `RequireAuth` 与 `ds:unauthorized` 监听
- [ ] S6: 手测（登录跳转、刷新保持、删 token 回登录页、重复用户名提示）
- [ ] S7: feature 分支提交

## 陷阱

- 依赖方向：`stores/auth` → `api/auth` → `api/http` → localStorage；**反向 import 会造成循环依赖**
- 错误文案兼容 `detail` 为字符串或 Pydantic 数组
