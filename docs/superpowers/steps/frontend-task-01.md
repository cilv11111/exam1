# Frontend Task 1：脚手架、Tailwind、代理、路由骨架

- 计划：Task 1（前端）
- 规格：第 6.3、9 节
- 分支：`feature/frontend-task-1`
- 产出：`frontend/` 工程 + 路由骨架

## Steps

- [ ] S1: `pnpm create vite frontend --template react-ts`
- [ ] S2: 安装依赖（react-router、zustand、react-markdown、remark-gfm、react-syntax-highlighter；dev: tailwindcss、@tailwindcss/vite、vitest）
- [ ] S3: `vite.config.ts` 加 `tailwindcss()` 与 `/api` → `http://127.0.0.1:8000` 代理
- [ ] S4: `src/index.css` 首行 `@import "tailwindcss";`
- [ ] S5: `main.tsx` 挂 `BrowserRouter`；`App.tsx` 定义 `/login`、`/`、`*`
- [ ] S6: 两个页面各放占位文字，`pnpm dev` 确认可开
- [ ] S7: feature 分支提交

## 完成标准

- `/login` 与 `/` 都能打开，控制台无报错
- 页面类名生效（Tailwind 已工作）
