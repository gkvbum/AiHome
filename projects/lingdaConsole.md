# 项目卡：lingdaConsole

> 项目卡模板与接入步骤见 `docs/project-loop.md`。
> 检查日期：2027-01-02。依据：只读检查 `/Users/kvbu/workspace/lingdaConsole` 的 README、CLAUDE.md / AGENTS.md、PRODUCT.md、package.json、`.github/workflows/`、`.agents/`、`.claude/`、`.env`（只看键名）、`git remote -v`、`git branch`、`git status`、`git log`；`orca repo list`。未运行构建 / 测试 / lint，未改动 lingdaConsole 仓库。

## 基本信息

| 字段 | 内容 |
|---|---|
| 项目名 | lingdaConsole（灵答管理控制台 — 平台方内部管理后台：租户管理、工具方法管理等） |
| 本地路径 | `/Users/kvbu/workspace/lingdaConsole` |
| 远程 | `git@github.com:gkvbum/lingdaConsole.git`（GitHub） |
| Orca 注册 | 已注册：repo 名 `lingdaConsole`，id `dddd3f87-c9cd-4d18-960b-20d78470c516` |
| 分支 | 主分支 `master`（`origin/HEAD -> origin/master`）；当前在 `master`，HEAD `3bca7cb`，与 `origin/master` 一致；另有 `dev_remote_update`、`feat/quota-billing` 等远端分支 |
| 技术栈 | Vite 7.3.8、React 19、React Router 7、antd v6 + ProComponents v3、TanStack Query 5、Tailwind CSS v4、Biome（无 ESLint / Prettier）、TypeScript ~5.9（strict）、Vitest 5 + Playwright、pnpm 11.21.0、Node ≥22.22 |
| 工程结构 | 单包：`src/`（`pages/` 页面：adapter、exception、log、optimize、payment、plan、quota-rate、tenant、tool、user；`components/`；`services/`；`locales/` zh-CN / en-US；`routes.tsx`、`app.tsx`、`session.tsx`、`access.ts`）；`mock/`（Express Mock + 浏览器 Mock 兜底）；`e2e/`；`tests/`；`scripts/check-page-size.mjs` |
| 关系 | 灵答智能客服 SaaS 的平台方后台；商户工作台是同级项目 `../lingdaWorkbench`（本仓库从它复制为模板）；后端是 `../customer-service`，接口契约见 `customer-service/docs/api.md` |

## 文档与规范

| 字段 | 内容 |
|---|---|
| 人读入口 | `README.md`（开发命令、Mock 机制、接口地址、部署说明） |
| Agent 入口 | `AGENTS.md`（软链接 → `CLAUDE.md`：部署规则、命令、关键规则、架构要点、AI 技能） |
| 产品说明 | `PRODUCT.md`（用户、定位、主要模块、约束；明确：租户管理 / 工具方法管理字段待定，「工具方法」含义待定，不要自行假设；不编造数据） |
| 项目技能 | `.agents/skills/antd`（Ant Design CLI 用法：`npx antd info <Component>` 必查、`npx antd lint ./src` 必过）、`.agents/skills/impeccable`（界面设计流程） |
| 子代理 | `.claude/agents/impeccable-*.md`（设计文档、素材、动效/收尾评审等） |
| CI | `.github/workflows/`：`ci.yml`（biome:lint、tsc、build、check:size）、`e2e.yml`（test + e2e）、`antd-cli.yml`、`react-doctor.yml`、`deploy.yml`（只在推送 `v*` 标签时部署，scp 到服务器替换 `$DEPLOY_DIR/dist`） |

## 验证命令

| 项 | 命令 | 说明 |
|---|---|---|
| lint | `pnpm run lint`（`biome check` + `tsc --noEmit`） | 提交前必过；另有 `npx antd lint ./src` 必过 |
| test | `pnpm test`（`vitest run`） | 默认 Playwright Chromium，首次 `pnpm exec playwright install chromium`；可用 `PLAYWRIGHT_CHANNEL=chrome` |
| e2e | `pnpm e2e`（Playwright，独立启动 Mock 服务端口 18174） | |
| 体积预算 | `pnpm check:size` | 登录页 ≤365 kB、租户列表 ≤790 kB（gzip） |
| 构建 | `pnpm build`；`pnpm build:pre` / `build:test` 固定接口域名 `https://cs.dinux.fun` | |
| 本地开发 | `pnpm start`（dev + Express Mock，账号 `admin` / `123456`）、`pnpm dev`（接口优先，缺失接口回落浏览器 mock） | |
| 类型生成 | `pnpm openapi`（由 `config/oneapi.json` 生成 `src/services/openapi.d.ts`） | 禁止手改 `openapi.d.ts` |

## 完成标准（done-means）

待确认。仓库里的相关约束：`pnpm run lint` 和 `npx antd lint ./src` 必须通过；Conventional commits（commitlint）；会改变线上行为的改动先经用户确认；部署只能打 `v*` 标签。

## 记忆归属

| 项 | 内容 |
|---|---|
| EverOS scope | `user_id=owner` / `app_id=aihome` / `project_id=lingdaConsole` |
| 项目决策 / 教训写回 | 项目仓库（`CLAUDE.md`、`PRODUCT.md`、README） |
| 知识库 | 2027-01-02 初始化：文档 3 篇（LLM 拆条）+ 项目卡 25 条 + 代码地图 + 25 个模块摘要（`src/pages/<页>`、`src/components/<组件>`、`src/locales`、`src/services`）；当日已随 master 新提交（392d379，新增 `src/pages/config`）增量更新一次；状态文件 `~/.everos/doc-index/aihome-lingdaConsole.json`，`last_commit` 记 master 的 commit；更新脚本 `scripts/project-knowledge.py --project lingdaConsole update` |
| 检索 | `python3 scripts/search-project-memory.py --project lingdaConsole --query "问题"` |

## 项目技能

| 项 | 内容 |
|---|---|
| `.agents/skills/antd/SKILL.md` | Ant Design CLI（`antd info` / `antd lint` / `antd demo`） |
| `.agents/skills/impeccable/SKILL.md` | 界面设计与评审流程 |
| 是否进 git | `.agents/`、`.claude/` 存在 |

## 谁能审批

待确认（见 `docs/project-loop.md` 第 5 节）。仓库里的相关约束：会改变线上行为的改动先经用户确认；部署需推送 `v*` 标签。

## 负责 bot

LingdaConsoleBot（2027-01-02 创建；EverOS scope `project_id=lingdaConsole`，bot home `~/.orca/bots/lingdaconsolebot`，已配 everos / raven MCP、gateway.json、research-design-doc 技能）。

## 待确认清单

- 完成标准（done-means）：待确认。
- 审批人：待确认。
- 「工具方法」的确切含义（PRODUCT.md 标注待定）。

## 已定（2027-01-02）

- 项目知识库用 `scripts/project-knowledge.py` 初始化（LLM 整篇拆文档 + 静态代码地图 + 模块 LLM 摘要），主分支变动时 `update` 增量更新（Orca automation 每小时预检）。
- 脚本为 lingdaConsole 做了适配：根目录文档加 `CLAUDE.md`、`PRODUCT.md`（`AGENTS.md` 是 `CLAUDE.md` 的软链接，只收一篇）；`src/pages/<页>`、`src/components/<组件>` 各算一个模块。
