# 项目开发约束

本文件是本项目（DeepSeek 聊天页面）开发过程的**强制约束**。任何开发动作（含 AI 助手）都必须遵守。

## 一、权威文档

| 角色 | 路径 | 说明 |
|---|---|---|
| 规格设计 | `docs/superpowers/specs/2026-12-23-deepseek-chat-design.md` | 需求与设计**唯一**事实来源 |
| 计划文档 | `docs/superpowers/plans/2026-12-23-deepseek-chat-backend.md`<br>`docs/superpowers/plans/2026-12-23-deepseek-chat-frontend.md` | 后端、前端各一份，可独立执行 |
| 步骤文档 | `docs/superpowers/steps/` | 每个 task 一个文件，是 task 内 step 的执行清单 |

三者的一致性关系：**规格 → 计划（按 task 拆分）→ 步骤（按 step 拆分）**。下层不得偏离上层；若发现冲突，停下并上报，不得自行选一边执行。

## 二、执行纪律

1. **严格按顺序执行步骤。** 只能从 `docs/superpowers/steps/` 中当前 task 的第一个未完成 step 开始，按文件内顺序推进；不得跳跃、不得合并步骤、不得插做清单外的"顺手改动"。
2. **完成即打标记。** 每完成一个 step，立刻把该 step 的 `- [ ]` 改为 `- [x]`，并补一行结果（测试通过数 / 命令输出要点）。
3. **每个 task 结束后必须停下。** 一个 task（即一组 step）完成后：
   - 提交该 task 的收尾内容；
   - 向我输出一段总结：本 task 做了什么、改了哪些文件、验证结果、遗留问题；
   - **等待我手动确认**，未得到确认不得开始下一个 task。
4. **每个 task 结束做一致性核对。** 逐条比对「step 文档 ↔ 计划文档该 task 的 Files/Interfaces/Step ↔ 规格对应章节」，输出核对结论：一致 / 哪里有偏差。**不允许存在偏差**；发现偏差先修正文档或代码，再提交，再停下等确认。
5. 不得跳过测试步骤；测试失败时不得提交，也不得用"稍后修"的方式绕过。

## 三、Git 分支模型（强制）

```
main ──●──────────────────────●───────────────► (PR 合入)
        \                    /
         ●── dev ───────────●
              \   /   \    /
               feature/backend-task-1 …
```

- **main**：禁止直接修改代码。main 上只允许存在文档、配置类提交（规格、计划、步骤、CLAUDE.md、README）。
- **dev**：从 main 建立，是集成分支。所有 feature 分支从 **dev** 切出，完成后合并回 **dev**。
- **feature 分支**：**每个 task 一个分支**，命名 `feature/<域>-task-<N>`，例如 `feature/backend-task-1`、`feature/frontend-task-3`。
- **提交**：每个完成并验证过的 step，在**当前 feature 分支**上提交一次；提交信息前缀用 `feat:` / `test:` / `chore:` / `docs:`。
- **合并**：task 结束、**经我确认无误**后，才可把该 feature 分支合并到 dev（`--no-ff` 保留历史）。未确认不得合并。
- **收尾**：前后端全部功能完成后，推送 dev 到远程仓库，向 main 提交 PR。不得直接 push 到 main。
- 禁止：直接在 main 上 commit 代码、在 feature 分支上做别的 task 的改动、未经确认合并、`git push --force` 到 dev/main。

## 四、技术边界（与规格一致）

- 后端：Python 3.13 / FastAPI / SQLAlchemy 2.0 async / MySQL 8（docker-compose）/ httpx 裸 JSON 请求上游。
- 前端：React 19 + Vite + TypeScript / Tailwind CSS v4 / zustand / react-markdown。
- 上游密钥只存在 `backend/.env`，**绝不可**出现在前端代码、日志或提交历史中。
- 模型 ID 只能是 `deepseek-flash`、`deepseek-v4-pro`；SSE 事件名只能是 `reasoning`/`content`/`search`/`citations`/`title`/`done`/`error`。
- 所有带资源 id 的接口按 `user_id` 过滤，查不到一律 404。
- 输入校验（密码长度、标题长度、空消息）在路由内返回 **400**，不要用 Pydantic `min_length`（会变成 422）。

## 五、当前进度

见 `docs/superpowers/steps/PROGRESS.md`。每完成一个 task 必须同步更新它。
