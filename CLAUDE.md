# 项目开发约束

本文件是本项目（DeepSeek 聊天页面）开发过程的**强制约束**。任何开发动作（含 AI 助手）都必须遵守。

## 一、权威文档

| 角色 | 路径 | 说明 |
|---|---|---|
| 规格设计 | `docs/superpowers/specs/2026-12-23-deepseek-chat-design.md` | 需求与设计**唯一**事实来源 |
| 计划文档 | `docs/superpowers/plans/2026-12-23-deepseek-chat-backend.md`<br>`docs/superpowers/plans/2026-12-23-deepseek-chat-frontend.md` | 后端、前端各一份，可独立执行 |
| 步骤文档 | `docs/superpowers/steps/` | 每个 task 一个文件，是 task 内 step 的执行清单 |

三者的一致性关系：**规格 → 计划（按 task 拆分）→ 步骤（按 step 拆分）**。下层不得偏离上层；若发现冲突，停下并上报，不得自行选一边执行。

## 二、执行纪律（快速交付模式）

1. 严格遵守规格文档、计划文档和步骤文档，不得擅自改变功能需求和技术架构。

2. 按照步骤文档顺序执行，但允许在同一个 task 内连续完成多个 step，不需要每个 step 都停下来汇报。

3. 每完成一个 step，立即更新步骤文档中的完成标记，并记录简短执行结果。

4. 每个 task 完成后统一进行一次测试、文档一致性核对和 Git 提交，不需要每个 step 单独提交。

5. 每个 task 完成后输出简短总结，包括：
   - 完成的功能
   - 修改的文件
   - 测试结果
   - 遗留问题

6. 不需要对已经确认一致的文档反复分析。只有发现实际冲突时才进行详细核对。

7. 在不影响功能正确性、安全性和测试结果的前提下，优先选择最简单、最快的实现方式。

8. 禁止重复读取已经检查过且没有变化的文件。

9. 禁止无意义的多 Agent 并行分析。

10. 测试必须设置合理超时时间。测试卡住时，定位具体原因并修复，不允许无限等待。

11. 不得跳过失败的必要测试，不得伪造测试通过结果。

12. 当前 task 完成后，允许自动开始下一个 task，但必须继续遵守 Git 分支规则。未经用户确认，不得合并 feature 分支到 dev。

13. 遇到需求冲突、安全风险、数据丢失风险或无法解决的错误时，立即停止相关操作并报告。

14. 最终以项目完整运行、核心功能正常、必要测试通过为交付目标。

## 快速交付原则

少分析、少重复、少等待、直接实现。

优先复用现有代码，优先完成核心功能，不做清单之外的额外优化。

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
