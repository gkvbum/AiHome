# 项目知识库：初始化与主分支增量更新（2027-01-02 定）

> 上游：`docs/project-loop.md`（项目接入、项目记忆 scope）、`docs/plan.md`（阶段 3、6）
> 试点：app（`/Users/kvbu/workspace/app`）

## 目标

- 新项目接入时，把**项目文档 + 代码结构**一次性变成 EverOS 里的项目知识（`project_id=<仓库名>`），以后任务先查知识库，不用每次读一遍代码和文档。
- 主分支（`dev` 或 `master`，按仓库自动识别）有更新时，只更新变动涉及的部分。

## 知识库放什么

| 条目类型 | 内容 | 生成方式 | 花 token | 何时更新 |
|---|---|---|---|---|
| 文档知识（新，替换旧文档索引） | 文档拆成原子知识条目：类型、主题、陈述、范围、标签、原文摘录 | **LLM 整篇拆** | 是（拆分一次） | 文档文件变了 |
| 代码地图（新） | 目录与模块清单、文件数、入口、package scripts、导出符号 | 静态扫描 | 否 | 代码变了 |
| 模块摘要（新） | 每个模块一段：干什么、关键文件、怎么改、注意点 | LLM 按模块生成 | 是（每个模块一次） | 该模块代码变了 |
| 决策/教训（已有） | 任务回执里的候选记忆 | `record-task-memory.py` | 少量 | 任务结束 |

原则：

- 只存「地图 + 摘要」，**不存源码原文**；每条带来源路径和 commit，细节以仓库为准。
- 一个主题下的几条要点合成一条（不强制一条规则一条）。
- 旧的文档索引（`<项目>-docs-*`，按章节切的那种）**直接替换**：初始化时删掉，不留两份。

## 条目格式

每条知识写成一条 EverOS 记忆（session 前缀 `<项目>-kb-`），内容形如：

```
【项目知识】项目：app；类型：rule；主题：依赖方向；来源：docs/协作/项目规则.md；commit：a929070
features 之间不能互相引用，只能通过 entities / shared。
范围：src/features, src/entities；标签：依赖方向, eslint, 架构
原文：…（文档原句摘录）
```

LLM 拆分时每条输出：

```json
{"type": "rule|command|step|fact|decision|pitfall",
 "title": "短标题",
 "statement": "可独立回答问题的陈述（同主题多条要点可合一条）",
 "scope": ["src/features"],
 "tags": ["关键词"],
 "quote": "原文摘录"}
```

## 存储与状态

- EverOS：`user_id=owner` / `app_id=aihome` / `project_id=<仓库名>`。
- session 前缀：`<项目>-kb-doc-<hash>`（文档）、`<项目>-kb-mod-<hash>`（模块摘要）、`<项目>-kb-code-map`（代码地图）。
- 状态文件：`~/.everos/doc-index/aihome-<project>.json`，记录 `branch`、`last_commit`、`entries`（session → 来源 / 主题 / episode_id / commit）。
- `scripts/search-project-memory.py` 仍用于检索（读同一状态文件显示来源）。

## 初始化（`init`）

`python3 scripts/project-knowledge.py --project app init`

1. 识别主分支：`origin/HEAD` 指向的远端分支；没有就依次找 `origin/dev`、`origin/master`。取 `origin/<branch>` 的 commit 作为 `last_commit`。
2. 删除旧的 `<项目>-docs-*` 文档索引条目。
3. 文档：README / AGENTS / DEPLOY、`docs/**/*.md`、`src/**/README.md`、项目卡 `projects/<项目>.md` → 每篇整篇交给 LLM 拆成条目 → 写入 EverOS。
4. 代码地图：静态扫描（目录、模块、文件数、package scripts、入口、导出符号）→ 1 条。
5. 模块摘要：`src/features/*`、`src/entities/*`、`src/shared/*`、`src/*`（有源码的目录）逐个用 LLM 写摘要（读 README + 文件列表 + 导出名）→ 每模块 1 条。
6. 写状态文件（`branch`、`last_commit`、`entries`）。

## 增量更新（`update`）

`python3 scripts/project-knowledge.py --project app update`

1. `git fetch origin <branch>`，比较 `origin/<branch>` 与状态里的 `last_commit`：相同 → 输出「无更新」退出 0。
2. `git diff --name-only <last>..<new>`：
   - 变了文档 → 删该文档的旧条目，用新 commit 的内容重拆；
   - 变了代码 → 映射到所属模块，重写该模块摘要；同时重写代码地图；
   - 更新 `last_commit`。
3. 文件内容都从新 commit 读（`git show <sha>:<path>`），不依赖工作区当前分支。
4. 触发：Orca automation 定时（如每小时）跑 `update --check` 预检，有更新才执行；也可以合回主分支后手动跑。

## 限制 / 注意

- 依赖本机网关做 LLM 调用（`ANTHROPIC_BASE_URL` + `ANTHROPIC_AUTH_TOKEN`），没设时提示并退出。
- 不修改项目仓库、不写密钥。
- 文档拆分会把原文摘录（quote）带进记忆，可能较长，但只用于核对。
