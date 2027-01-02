# 项目卡：lingdaWorkbench

> 项目卡模板与接入步骤见 `docs/project-loop.md`。
> 检查日期：2027-01-02。依据：只读检查 `/Users/kvbu/workspace/lingdaWorkbench` 的 README、CLAUDE.md / AGENTS.md、PRODUCT.md、DESIGN.md、package.json、`.github/workflows/`、`.agents/`、`.claude/`、`.impeccable/`、`git remote -v`、`git branch`、`git status`、`git log`；`orca repo list`。未运行构建 / 测试 / lint，未改动 lingdaWorkbench 仓库。

## 基本信息

| 字段 | 内容 |
|---|---|
| 项目名 | lingdaWorkbench（灵答工作台 — 商家配置知识库、商品、AI 设置与数据看板的后台） |
| 本地路径 | `/Users/kvbu/workspace/lingdaWorkbench` |
| 远程 | `git@github.com:gkvbum/lingdaWorkbench.git`（GitHub） |
| Orca 注册 | 已注册：repo 名 `lingdaWorkbench`，id `f470e971-924d-4613-8340-2eac634b4cb7` |
| 分支 | 主分支 `master`（`origin/HEAD -> origin/master`）；当前在 `master`，HEAD `8c1ea17`，与 `origin/master` 一致；另有 `feat/quota-billing` 等远端分支 |
| 技术栈 | Vite、React 19、React Router 7、antd v6 + ProComponents v3、TanStack Query 5、Tailwind CSS v4、Biome（无 ESLint / Prettier）、TypeScript strict、Vitest + Playwright、pnpm 11.21.0、Node ≥22.22.1 |
| 工程结构 | 单包：`src/`（`pages/`：overview、shop、session、knowledge、product、ai-settings、plan、team、account、notification、optimize、user、wechat-groups、exception；`components/`；`hooks/`；`services/`；`locales/` zh-CN / en-US；`routes.tsx`、`app.tsx`、`workbenchState.tsx`、`clientMode.ts`、`authNavigation.ts`、`i18n.ts`）；`mock/`（Express Mock `plugin.ts` + 浏览器 Mock 兜底）；`e2e/`；`DESIGN.md` + `.impeccable/design.json`（设计系统） |
| 关系 | 灵答智能客服的商户工作台；平台方后台是同级项目 `../lingdaConsole`（本仓库是它的模板来源）；后端是 `../customer-service`；可被灵答执行端内嵌打开（`?client=lingda`，见 `src/clientMode.ts`） |

## 文档与规范

| 字段 | 内容 |
|---|---|
| 人读入口 | `README.md`（开发命令、端口 8002 / Mock 端口 8012、Mock 机制、内嵌 Mock 的 `MOCK_ACCEPT_ANY_TOKEN`） |
| Agent 入口 | `AGENTS.md`（软链接 → `CLAUDE.md`：部署规则、命令、关键规则、架构要点、AI 技能） |
| 产品说明 | `PRODUCT.md`（用户是店主/老板；拟人化是核心机制；不编造客户案例/数据；不用机器人形象） |
| 设计系统 | `DESIGN.md` + `.impeccable/design.json`（品牌色、明暗主题 token） |
| 项目技能 | `.agents/skills/antd`（Ant Design CLI：`antd info` 必查、`antd lint ./src` 必过）、`.agents/skills/impeccable`（界面设计流程） |
| 子代理 | `.claude/agents/impeccable-*.md` |
| CI | `.github/workflows/`：`ci.yml`（biome:lint、tsc、build）、`e2e.yml`、`antd-cli.yml`、`react-doctor.yml`、`deploy.yml`（只在推送 `v*` 标签时部署） |

## 验证命令

| 项 | 命令 | 说明 |
|---|---|---|
| lint | `pnpm lint`（`biome lint` + `tsc --noEmit`） | 提交前必过；另有 `pnpm exec antd lint ./src` 必过 |
| test | `pnpm test`（`vitest run`） | 默认 Playwright Chromium |
| e2e | `pnpm e2e`（Playwright，独立 Mock 端口 8012） | |
| 构建 | `pnpm build`；`pnpm build:pre` / `build:test` 固定接口域名 `https://cs.dinux.fun` | |
| 本地开发 | `pnpm start`（dev + Express Mock，端口 8002，账号 `admin` / `123456`）、`pnpm dev`（接口优先，缺失接口回落浏览器 mock） | |

## 完成标准（done-means）

待确认。仓库里的相关约束：`pnpm lint` 和 `pnpm exec antd lint ./src` 必须通过；Conventional commits（commitlint）；会改变线上行为的改动先经用户确认；部署只能打 `v*` 标签；不编造客户案例、评价或数据。

## 记忆归属

| 项 | 内容 |
|---|---|
| EverOS scope | `user_id=owner` / `app_id=aihome` / `project_id=lingdaWorkbench` |
| 项目决策 / 教训写回 | 项目仓库（`CLAUDE.md`、`PRODUCT.md`、`DESIGN.md`、README） |
| 知识库 | 2027-01-02 初始化：文档 4 篇（LLM 拆条）+ 代码地图 + 35 个模块摘要（`src/pages/<页>`、`src/components/<组件>`、`src/hooks`、`src/locales`、`src/services`）；状态文件 `~/.everos/doc-index/aihome-lingdaWorkbench.json`，`last_commit` 记 master 的 commit；更新脚本 `scripts/project-knowledge.py --project lingdaWorkbench update` |
| 检索 | `python3 scripts/search-project-memory.py --project lingdaWorkbench --query "问题"` |

## 项目技能

| 项 | 内容 |
|---|---|
| `.agents/skills/antd/SKILL.md` | Ant Design CLI（`antd info` / `antd lint` / `antd demo`） |
| `.agents/skills/impeccable/SKILL.md` | 界面设计与评审流程 |
| 是否进 git | `.agents/`、`.claude/`、`.impeccable/` 存在 |

## 谁能审批

待确认（见 `docs/project-loop.md` 第 5 节）。仓库里的相关约束：会改变线上行为的改动先经用户确认；部署需推送 `v*` 标签。

## 负责 bot

LingdaWorkbenchBot（2027-01-02 创建；EverOS scope `project_id=lingdaWorkbench`，bot home `~/.orca/bots/lingdaworkbenchbot`，已配 everos / raven MCP、gateway.json、research-design-doc 技能）。

## 待确认清单

- 完成标准（done-means）：待确认。
- 审批人：待确认。

## 已定（2027-01-02）

- 项目知识库用 `scripts/project-knowledge.py` 初始化（LLM 整篇拆文档 + 静态代码地图 + 模块 LLM 摘要），主分支变动时 `update` 增量更新（Orca automation 每小时预检）。
- 脚本适配：根目录文档加 `DESIGN.md`；`src/pages/<页>`、`src/components/<组件>` 各算一个模块；拆条 JSON 解析失败时自动重试一次。
