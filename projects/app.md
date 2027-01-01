# 项目卡：app

> 项目卡模板与接入步骤见 `docs/project-loop.md`。
> 检查日期：2027-01-02。依据：只读检查 `/Users/kvbu/workspace/app` 的 README、AGENTS.md、CLAUDE.md、package.json、vite.config.ts、eslint.config.js、husky pre-commit、docs/、`.agents/`、`.claude/`、`.gitignore`、`git remote -v`、`git branch`、`git status`、`git log`；`orca repo list`；EverOS 检索 `project_id=app`。未运行构建 / 测试 / lint，未改动 app 仓库。

## 基本信息

| 字段 | 内容 |
|---|---|
| 项目名 | app（DD H5 移动端 H5 / PWA；package `dd-h5`） |
| 本地路径 | `/Users/kvbu/workspace/app` |
| 远程 | `https://gitea.ddevatfxte7utru9.com/dd/app.git`（自建 Gitea，不是 GitHub；Orca 的 GitHub connector 用不上） |
| Orca 注册 | 已注册：repo 名 `app`，id `c3e96a03-977d-44a2-9b85-0c7b380f52b1` |
| 分支 | 默认 `dev`（`origin/HEAD -> origin/dev`）；当前在 `dev`，与 `origin/dev` 同步；另有 `origin/master`、`origin/test` 及若干个人分支 |
| 技术栈 | React 19 + TypeScript 5.9，Vite 7，pnpm 11（`packageManager: pnpm@11.9.0`），Node `>=22.22.1`（`.nvmrc` 为 24），Tailwind CSS 3.4，React Router 7，Zustand + TanStack Query，i18next，vite-plugin-pwa，Vitest + Testing Library |
| 协作方式 | 3 人按业务域分工（git 历史作者：Trent、toomee、kvbu）；回复和文档用中文，代码标识符用英文 |

## 文档与规范

| 字段 | 内容 |
|---|---|
| 人读入口 | `README.md`（项目介绍、环境要求、启动、常用命令） |
| Agent 入口 | `AGENTS.md`（规则摘要、按任务阅读路径、写代码时要判断的点） |
| 文档总导航 | `docs/README.md`（唯一完整导航，覆盖 `docs/` 和源码旁说明） |
| 规范正文 | `docs/协作/项目规则.md`（编号 ARCH / PLACE / DATA / I18N / ROUTE / LAYOUT / DOC / COLLAB，含检查方式和状态；与摘要不一致时以它为准） |
| 其他入口 | `CLAUDE.md`（仅 `@AGENTS.md` 引用，不维护独立正文）；`DEPLOY.md`（给运维的部署环境需求）；`docs/开发/开发指南.md`；`src/shared/README.md`（底座能力索引）、`src/features/README.md`、`src/entities/README.md`、`src/assets/README.md` |
| 文档归属约定 | 项目级知识放 `docs/`，模块级就近放源码目录；决策放 `docs/决策/`（目录目前不存在）；历史放 `docs/归档/`；个人草稿放 `.localD/`（不提交）；新增团队文档要在 `docs/README.md` 登记 |

## 验证命令

| 项 | 命令 | 说明 |
|---|---|---|
| lint | `pnpm lint`（`eslint .`） | 依赖方向、域边界、循环引用等由 ESLint 拦；ESLint 拦不住的（PLACE-* 放置、命名、评审类）靠 AI 自检和人工评审 |
| lint:style | `pnpm lint:style`（`stylelint "src/**/*.{css,scss}"`） | |
| test | `pnpm test`（`vitest run --passWithNoTests`） | 测试文件按 `src/**/*.{test,spec}.{ts,tsx}` 收集，当前共 373 个；`pnpm test:watch` 监听，`pnpm test:coverage` 出覆盖率 |
| build | `pnpm build:production`（`tsc -b && vite build --mode production`） | 另有 `build:dev`、`build:test`；预览用 `pnpm preview:production` |
| 提交钩子 | husky `pre-commit` + lint-staged | 先检查 Node `>=22.22.1`（不满足会尝试 `nvm use v22`）；改动文件 `.ts/.tsx` 跑 `eslint --max-warnings=0` 和 `vitest related --run --passWithNoTests`，`.css/.scss` 跑 `stylelint` |
| 通过标准 | 命令退出码 0；lint-staged 对改动文件零 warning | `AGENTS.md`：改完代码至少跑 `pnpm lint` 和 `pnpm test`。CI 配置：待确认（仓库根目录未见 CI 配置） |
| 本次是否跑过 | 未跑（本次是只读检查） | |

## 环境坑（2027-01-02 实测）

- **Node v26.15.1 下跑 vitest 的 jsdom 用例**：需加 `NODE_OPTIONS=--no-experimental-webstorage`，否则 Node 自带的全局 `localStorage` 遮蔽 jsdom，`clientInfo` 等基线用例因 `localStorage` 为 undefined 失败（未加时基线 HEAD 同样失败）。例：`NODE_OPTIONS=--no-experimental-webstorage ./node_modules/.bin/vitest run --passWithNoTests`。
- **pnpm 不在 PATH**：本机 pnpm 11.9.0 位于 `~/.npm/_npx/f444441de2b6bbff/node_modules/.bin/pnpm`；新 worktree 无 `node_modules` 时可用它执行 `pnpm install --offline --frozen-lockfile`（约 4 秒完成，依赖来自本机 store）。

## 完成标准（done-means）

待确认（仓库里没有单独的 done-means 定义）。仓库里的相关约束：改动满足 `AGENTS.md` 和 `docs/协作/项目规则.md`；`pnpm lint`、`pnpm test` 通过；`shared/` 新增源码文件需底座维护人 Trent、kvbu 评审（PLACE-06）；改 `entities/<实体>/` 对外接口、`entities/session/`、`shared/`、`app/`、`routes/`、`src/locales/` 合入前知会相关人（COLLAB-01 / 04）。

## 记忆归属

| 项 | 内容 |
|---|---|
| EverOS scope | `user_id=owner` / `app_id=aihome` / `project_id=app`（阶段 1 约定） |
| 项目决策 / 教训写回 | 项目仓库 `docs/`，决策类按 `docs/README.md` 约定放 `docs/决策/`（目录尚未建，有实际内容再建） |
| 当前索引状态 | 已索引（2027-01-02）：17 个文档 → 121 条 EverOS 记忆条目，scope `owner / aihome / app`（项目卡整张 1 条；其余文档按章节分条 120 条）。索引脚本 `scripts/index-project-docs.py`，状态文件 `~/.everos/doc-index/aihome-app.json`；重跑幂等（内容没变跳过，变了删旧写新） |
| 检索 | `python3 scripts/search-project-memory.py --project app --query "问题" [--top-k 5]`（映射 scope `owner / aihome / app`；默认 hybrid，分数 < 0.25 过滤，查不到会说没找到）。已定（2027-01-02）：AiHome 和 worker 查项目记忆都走这个脚本，不加项目专属 MCP 条目 |
| 任务经验派生记忆 | session 前缀 `app-exp-` 的任务经验类派生记忆已入 EverOS `project_id=app`；例如 2027-01-02 试点任务写入的 3 条：`app-exp-20270102-node-webstorage`、`app-exp-20270102-client-header-docs`、`app-exp-20270102-channel-source` |

## 项目技能

| 项 | 内容 |
|---|---|
| `.agents/skills/lanhu-to-code/SKILL.md` | 蓝湖（Lanhu）设计稿转代码：拉稿、比较版本、规划实现页面、Chrome 对稿；正文共享 `scripts/lanhu/WORKFLOW.md`，页面 / 样式 / 金额约定见 `scripts/lanhu/design.md` |
| 是否进 git | 否。`.agents/`、`.claude/`、`scripts/lanhu/` 都在 `.gitignore` 里（AI 工具个人配置、本地工具，不提交）；本机这三处都存在 |
| 其他本地文件 | `.claude/rules/agents.md`（本地规则入口，提到蓝湖工具、skill 触发约定）；`.claude/skills/lanhu-to-code/SKILL.md`（`CLAUDE.md` 说读 skill 一律走 `.agents/` 路径） |
| 注意 | 团队必需的知识应在 git 可见文档里（`docs/README.md` 维护约定）；项目技能是本机辅助，换机器不一定有 |

## 谁能审批

| 事项 | 谁 | 依据 |
|---|---|---|
| AI 执行 `git commit` / `git push` | 必须先经人确认，列出文件、提交信息、远程和分支 | AGENTS.md / 项目规则 COLLAB-02 |
| 合入 `dev` | 人工评审；当前可直接合 `dev`，不强制开 PR，说明写在 commit / 群通知里 | 项目规则「检查方式」说明 |
| `shared/` 新增源码文件 | 底座维护人 Trent、kvbu 评审 | PLACE-06 |
| 改 `entities/<实体>/` 对外接口、全站公共代码 | 知会相关人 / 对应业务域负责人 | COLLAB-01、COLLAB-04（谁知会、是否加 CODEOWNERS 仍是「待讨论」） |
| AiHome 派给 worker 的 app 任务的审批人 | 待确认（建议主人 kvbu） | 待主人拍板 |

## 冒烟验证

已做（2027-01-02，EverOS `POST /api/v2/memory/search`，scope `owner / aihome / app`，hybrid，top_k 5）：

| 问题 | 命中的条目 | 结论 |
|---|---|---|
| ① app 改完代码至少要跑哪些命令 | 第 1 条 `AGENTS.md › 项目`；其后还有本卡、`docs/开发/PWA Web Push 接入.md › 测试` 等 | `pnpm lint` 和 `pnpm test`（AGENTS.md 原文：「改完代码至少跑 `pnpm lint` 和 `pnpm test`」） |
| ② shared 新增源码文件谁评审 | 第 1 条 `src/shared/README.md › （开头）`；其后为 `docs/协作/项目规则.md › 代码放哪里`（PLACE-06）、本卡等 | 底座维护人 Trent、kvbu 评审（PLACE-06） |

- 项目卡本身：整张 1 条，检索「app 项目卡」在 top_k 30 内命中，加关键词（如「项目卡 app 验证命令 审批 冒烟验证」）排第 1。
- 隔离：同 query 在 `project_id=common` 下搜不到 app 的条目。
- 重跑脚本（内容没变时）：跳过 121 条，新增 0 条，EverOS 中本项目条目仍为 121 条。
- 注意：新写入或更新的条目要等约 30 秒才进检索索引（`memory/get` 立刻可见，`memory/search` 有延迟）。

## 待确认清单

- 完成标准（done-means）：待确认。
- CI 是否存在、结果怎么查：待确认。
- app 任务的审批人：待确认（见 `docs/project-loop.md` 第 5 节）。

## 已定（2027-01-02）

- 索引更新：试点阶段手工重跑 `scripts/index-project-docs.py`，不做定时自动同步；派任务前、文档改过之后、发现索引过期时重跑（脚本幂等，内容没变跳过）。
- 项目记忆检索：用 `scripts/search-project-memory.py --project app --query "..."`（`--project common` 查公共记忆），不加项目专属 MCP 条目。
