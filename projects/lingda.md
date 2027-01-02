# 项目卡：lingda

> 项目卡模板与接入步骤见 `docs/project-loop.md`。
> 检查日期：2027-01-02。依据：只读检查 `/Users/kvbu/workspace/lingda` 的 README、AGENTS.md、package.json、docs/、`.agents/`、`.gitignore`、`git remote -v`、`git branch`、`git status`、`git log`；`orca repo list`。未运行构建 / 测试 / lint，未改动 lingda 仓库。

## 基本信息

| 字段 | 内容 |
|---|---|
| 项目名 | lingda（灵答 AI — 电商多平台 AI 客服机器人，Electron 执行端） |
| 本地路径 | `/Users/kvbu/workspace/lingda` |
| 远程 | `git@github.com:gkvbum/lingda.git`（GitHub） |
| Orca 注册 | 已注册：repo 名 `lingda`，id `1f48cc1f-71f0-45cb-b89b-395a68bf60c4` |
| 分支 | 主分支 `master`（`origin/HEAD -> origin/master`）；当前在 `master`，HEAD `ba4b8ed`（提交信息 "temp"），与 `origin/master` 一致 |
| 技术栈 | Electron 45.4.1（不要随意升级，Chromium 版本影响指纹）、TypeScript 7.0.2、Vite 8.3.8 + electron-vite 6、React + Ant Design、`node:sqlite`、pnpm 10.19.0、Node >=22 |
| 工程结构 | monorepo `packages/`：`main`（Electron 主进程：调度、CDP 内核、本地库、传输层）、`preload`、`renderer`（React + Ant Design UI）、`adapters`（各平台适配器，独立构建与发布）、`shared`（类型、协议常量、适配器接口） |
| 协作方式 | 中文回复与文档；后端代码在 `/Users/kvbu/workspace/customer-service`（Java/Go）；跨语言契约放 `contracts/` |

## 文档与规范

| 字段 | 内容 |
|---|---|
| 人读入口 | `README.md`（快速开始、工程结构、版本锁定、开发环境、已落地的关键约束） |
| Agent 入口 | `AGENTS.md`（协作约定、按任务该先读哪篇文档） |
| 规范正文 | `docs/coding-standard.md`（分层与 import 规则、平台目录结构、页面查询写法、热更新约束） |
| 其他入口 | `docs/roadmap.md`（推进计划：做到哪一步、已定决定、下一步）、`docs/project-overview.md`（功能总览与状态）、`docs/platform-event-integration-standard.md`（第三方平台接入架构）、`docs/admin-feature-standard.md`（后台功能开发规范）、`docs/remote-update/README.md`（适配器热更新）、`docs/merge-tools-workbench.md`、`docs/pdd-message-types.md`、`docs/frontend-tools/` |
| 项目技能 | `.agents/skills/platform-onboarding/SKILL.md`（接入新平台或补功能：取证 → 写适配器 → 实页自测，取证用 `pnpm onboard`）、`.agents/skills/web-data-probe/SKILL.md`（纯网页只读取数 / DOM / 接口取证） |

## 验证命令

| 项 | 命令 | 说明 |
|---|---|---|
| typecheck | `pnpm typecheck`（`tsc --noEmit`） | |
| lint | `pnpm lint`（`oxlint`） | TS 7 无 JS 编译器 API，不用 typescript-eslint |
| test | `pnpm test`（`node scripts/run-tests.mjs`） | 自行收集测试文件，不依赖 shell 通配 |
| probe | `pnpm probe:shop` | 不开 Electron 跑通店铺启动链路 |
| 提交前 | `pnpm check` | typecheck + lint + test + probe:shop |
| 构建 | `pnpm build`（typecheck + electron-vite build）、`pnpm adapters:build`、`pnpm dist:win`（必须在 Windows 上跑） | |
| 环境要求 | Node 22+（`.nvmrc`）、`pnpm install`（会跑 electron-builder install-app-deps 编译 native 模块） | Mac 开发，Windows 验证出包（多店铺并发 / 风控 / NSIS 只能在 Windows 上算数） |

## 完成标准（done-means）

待确认（仓库里没有单独的 done-means 定义）。仓库里的相关约束：提交前跑 `pnpm check`；第三方平台相关的设计 / 接入先读 `docs/platform-event-integration-standard.md`；用真实页面测，不做 demo；会改变线上行为的改动先经用户确认。

## 记忆归属

| 项 | 内容 |
|---|---|
| EverOS scope | `user_id=owner` / `app_id=aihome` / `project_id=lingda` |
| 项目决策 / 教训写回 | 项目仓库 `docs/`（推进计划 `docs/roadmap.md`、功能总览 `docs/project-overview.md`） |
| 知识库 | 2027-01-02 初始化：文档 16 篇（LLM 拆条，484 条；其中 4 条因 EverOS flush 503 缺失）+ 项目卡 15 条 + 代码地图 + 27 个模块摘要；状态文件 `~/.everos/doc-index/aihome-lingda.json`，`last_commit` 记 master 的 commit；更新脚本 `scripts/project-knowledge.py --project lingda update` |
| 检索 | `python3 scripts/search-project-memory.py --project lingda --query "问题"` |

## 项目技能

| 项 | 内容 |
|---|---|
| `.agents/skills/platform-onboarding/SKILL.md` | 接入新平台或给平台补功能（取证 → 写适配器 → 实页自测） |
| `.agents/skills/web-data-probe/SKILL.md` | 纯网页只读取数、DOM 或接口取证 |
| 是否进 git | `.agents/` 存在（`.gitignore` 未忽略它） |

## 谁能审批

待确认（见 `docs/project-loop.md` 第 5 节）。仓库里的相关约束：会改变线上行为的改动先经用户确认；`AGENTS.md` 未写 commit / push 审批规则。

## 负责 bot

LingdaBot（2027-01-02 创建；EverOS scope `project_id=lingda`，bot home `~/.orca/bots/lingdabot`，已配 everos / raven MCP、gateway.json、research-design-doc 技能）。

## 待确认清单

- 完成标准（done-means）：待确认。
- 审批人：待确认。
- CI 是否存在：待确认。

## 已定（2027-01-02）

- 项目知识库用 `scripts/project-knowledge.py` 初始化（LLM 整篇拆文档 + 静态代码地图 + 模块 LLM 摘要），主分支变动时 `update` 增量更新（Orca automation 每小时预检）。
