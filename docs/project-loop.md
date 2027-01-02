# 项目接入 → 任务反馈 → 知识库更新闭环

> 状态：草案 v0.1（2027-01-02，待主人审）
> 试点：app 项目（`/Users/kvbu/workspace/app`，项目卡见 `projects/app.md`）
> 上游：`docs/plan.md`（分层、原则、阶段 6）、`docs/phase1.md`（记忆写回规则、三层记忆、scope 约定）

这条闭环解决三个问题：新项目怎么进 AiHome、worker 做完任务怎么回报、知识库怎么跟着更新。三者首尾相接——项目卡告诉 worker 该读什么、怎么验证；任务回执把结果和候选记忆带回来；知识库更新把候选变成可复用的记忆和项目文档。

## 1. 项目接入（项目卡）

### 项目卡字段

每个接入 AiHome 的项目在 AiHome 仓库 `projects/<仓库名>.md` 放一张项目卡（公共层，走审批）。字段只写「去哪找、怎么验证、谁来定」，不复制项目文档正文。

| 字段 | 内容 | 来源（查法） |
|---|---|---|
| 仓库 | 本地路径、远程地址与托管平台、Orca 是否注册及 repo id、默认分支 / 当前分支 | 路径约定；`git remote -v`、`git branch`；`orca repo list` |
| 文档入口 | 人读入口、Agent 入口、文档总导航 | README / AGENTS.md / docs 导航页 |
| 项目规范文件 | 规范正文（唯一完整版）、摘要文件、能力索引、开发指南 | 通常 AGENTS.md、CLAUDE.md、`docs/协作/项目规则.md`、`src/shared/README.md` |
| 验证命令 | build / test / lint / lint:style 的准确命令、通过标准、提交钩子做了什么 | `package.json` scripts、husky / lint-staged、CI 配置（如有） |
| 完成标准（done-means） | 什么算做完：跑通哪些命令、要不要评审、要不要知会谁 | 项目规则；项目没写就写「待确认」，不替它定 |
| 记忆归属 | EverOS `project_id=<仓库名>`；项目决策 / 教训写回项目仓库 `docs/`（如 `docs/决策/`） | `docs/phase1.md` scope 约定；项目文档导航的归属约定 |
| 项目技能 | `.agents/skills/` 下的技能及正文位置；是否进 git | 目录检查 + `git check-ignore` |
| 谁能审批 | 谁确认 commit / push、谁评审公共代码、谁能拍板 | 项目规则、AGENTS.md、git 作者；AiHome 任务本身的审批人由主人定 |
| 负责 bot | 该项目的项目 bot 名（没有就写「未派生」）；项目 bot 用 `project_id=<仓库名>` 记忆 | `orca bot list`；`docs/project-loop.md` 第 6 节 |

写法约定：

- 查不到的字段写「待确认」，不猜；后面标上「怎么确认」。
- 只写结论和路径，不抄规则正文——项目规则改了，项目卡不用跟着改。
- 项目卡带日期和「依据哪些检查」，过期时按项目仓库现状重新核对。

### 接入步骤

1. **建项目卡**：按上面字段检查项目仓库（只读），写 `projects/<仓库名>.md`，提交给主人审。
2. **文档索引进 EverOS 项目 scope**：把项目文档入口（README、AGENTS.md、规范、docs 导航及其下文档）按 `project_id=<仓库名>` 索引。仓库文档是事实源，EverOS 只做检索索引，不复制会过期的正文。用 `scripts/index-project-docs.py`：
   ```bash
   python3 scripts/index-project-docs.py --project app --repo /Users/kvbu/workspace/app --project-id app --dry-run   # 先看计划
   python3 scripts/index-project-docs.py --project app --repo /Users/kvbu/workspace/app --project-id app
   ```
   脚本收集仓库根的 README / AGENTS / DEPLOY、`docs/**/*.md`、`src/*/README.md` 和 `projects/<项目>.md`，按二级标题分章节（长章节再分段），每段一条记忆（来源路径 + 章节 + 要点）；可重复跑：内容没变跳过，变了删旧写新，文档删了删对应条目；只动 `<项目>-docs-` 前缀的 session，state 记在 `~/.everos/doc-index/<app_id>-<project_id>.json`。只读项目仓库，不写密钥。
   **项目文档改动后要重跑这个脚本更新索引**（试点阶段手工重跑，不做定时自动同步）：派任务前、文档改过之后、发现索引过期（检索到旧内容或对不上）时各跑一次；内容没变的部分自动跳过。
3. **冒烟验证**：问 AiHome 一个关于该项目的问题（例如「app 改完代码要跑哪些命令」），看能否检索到正确的项目卡和项目文档，并答对。答不对就回到第 1、2 步修，不进入任务派发。检索用 `scripts/search-project-memory.py`：
   ```bash
   python3 scripts/search-project-memory.py --project app --query "shared 新增源码文件谁评审" [--top-k 5]
   ```
   `--project` 映射到 scope `user_id=owner` / `app_id=aihome` / `project_id=<project>`（`--project common` 是团队公共记忆）；默认 hybrid，分数低于 0.25 的命中会过滤掉，查不到时明确说没找到；请求失败退出码非 0。**已定（2027-01-02）：AiHome 和 worker 查项目记忆都走这个脚本，不给每个项目加专属 MCP 条目**（Bot 的 everos MCP 固定 `project_id=common`）。
4. 之后该项目派给 worker 的任务，spec 里带上项目卡路径；worker 按项目卡的验证命令自检，查项目记忆用 `scripts/search-project-memory.py --project <仓库名> --query ...`，按第 2 节的格式回报。

## 2. 任务完成反馈（任务回执）

### 回执格式

worker 任务结束时按固定五项回报，写进最终消息（长内容放报告文件，给路径）：

| 项 | 写什么 |
|---|---|
| 做了什么、改动在哪 | 结论 + 文件路径 / PR 链接 / 分支；只列实际改动的 |
| 怎么验证的 | 跑了哪些命令、结果如何（通过 / 失败 / 没跑及原因）；没跑就不写「已验证」 |
| 没做 / 遗留 | 范围外、被阻塞、发现但没修的问题 |
| 需要主人决定的事 | 一句话一个问题，给选项和推荐；没有就写「无」 |
| 候选记忆 | 新学到的事实、坑、决策原因，每条一行并标来源（文档路径 / PR / 日期）；交给 AiHome 判断是否入库，worker 自己不直接写长期记忆 |

与 Orca 的关系：`worker_done` 的 `--body` 只有三句话（做了什么 / 发现了什么 / 还剩什么），完整回执放在 worker 最终消息或 `--report-path` 里，`worker_done` 里写三句摘要并指向它。

### 结果信号

任务回执是一次性的；结果信号是事后看「这次做得好不好」，是阶段 6 学习闭环的数据来源。

| 信号 | 含义 | 来源 | 现状 |
|---|---|---|---|
| PR 是否合并 | 改动被接受还是被打回 / 关闭 | Orca / GitHub（`watch-pr`、`gh`） | 能自动取；但 app 仓库在自建 Gitea、当前不强制开 PR，需要另找信号源（见第 5 节） |
| 测试是否通过 | 本地验证命令和 CI 的最终结果 | Orca worker 回执 / CI | 回执里可拿到；CI 是否可查待确认 |
| 有无返工 | 同一任务被主人退回修改、或 review 要求修改的次数 | Orca 会话 / PR review | 能从会话和 review 数出来，先手工记 |
| 主人评价 | 主人对结果的满意程度 / 一句话反馈 | 主人 | 先手工记录（如在 Orca item 或回执备注里写一句） |

先手工记录即可，不急着建自动采集；等 app 试点跑几个任务，看哪些信号真的拿得到、用得上，再定采集方式。

## 3. 知识库更新

| 问题 | 约定 |
|---|---|
| 谁写 | worker 只提「候选记忆」；AiHome 整理、判断是否入库。主人的偏好、公共规范类决定，AiHome 可直接记（阶段 1 已授权 `add_memory`） |
| 写哪 | 仓库文档是事实源：项目知识写项目仓库 `docs/`（决策类进 `docs/决策/` 一类目录），团队规范写 AiHome 仓库 `memory/`；EverOS 只做索引和派生记忆（决策原因、教训、偏好），不复制会过期的文档内容（命令、版本、路径清单等） |
| 来源 | 每条记忆尽量带来源：文档路径 / PR / commit / 日期；没有来源的候选不直接入库，先回查 |
| 什么时候写 | 任务结束（回执里有候选）；被主人纠正；做了一个决定；发现旧记忆被推翻 |
| 冲突处理 | 沿用阶段 1：旧事实被推翻就改掉或删掉，不留矛盾的两条；改了项目文档的，同步更新对应的 EverOS 记忆 |
| 索引更新 | 项目文档（或项目卡）改了，就重跑 `scripts/index-project-docs.py` 更新 EverOS 索引：派任务前、文档改过之后、发现索引过期时。试点阶段手工重跑，不做定时自动同步；内容没变自动跳过，变了删旧写新 |
| 检索 | AiHome 和 worker 查项目记忆都用 `scripts/search-project-memory.py --project <仓库名> --query "..."`（`--project common` 查公共记忆）；不加项目专属 MCP 条目（2027-01-02 定） |
| 审批 | 公共层（AiHome 仓库 `memory/`、`projects/`、`skills/`）改动先给主人看；项目层跟随项目仓库自己的评审规则（如 app 的 commit / push 前须经人确认） |

分工一句话：worker 发现 → AiHome 判断和整理 → 事实写进仓库文档 → 派生记忆进 EverOS（带来源）→ 下次任务用 `scripts/search-project-memory.py` 检索到。

## 4. 与阶段 1、阶段 6 的关系

- **阶段 1（最小闭环）**：本文是它的放大版。阶段 1 的写回规则（时机、写什么、不写什么、格式、推翻即改）和三层记忆 scope 不变；区别是多了「项目卡」作为任务输入，以及 worker 只能提候选、由 AiHome 入库。
- **阶段 6（学习闭环与治理）**：第 2 节的回执和结果信号就是阶段 6 要收集的反馈数据。阶段 6 用这些数据定期复盘、修订技能、记录效果指标；本文只定「数据从哪来、长什么样」，不定义评分和复盘流程。
- **阶段 3（EverOS）**：第 1 节的文档索引和第 3 节的派生记忆都落到 `project_id=<仓库名>`，沿用阶段 1 的 scope 约定。

## 5. 待定问题（需要主人拍板）

1. **项目卡的维护人**：项目卡由 AiHome 维护（仓库改动走主人审批），还是项目负责人也能改？
2. **app 的文档索引方式**：用 EverOS 现有方式（脚本 / 手工 add）把 `docs/` 和 AGENTS.md 索引进 `project_id=app`，还是先只索引文档入口和项目卡？
3. **项目层的审批人**：app 的规则是「commit / push 前必须经人确认」，AiHome 派出的 worker 改动 app 时，由主人 kvbu 确认，还是按业务域找 Trent / toomee？
4. **app 的 PR 信号**：app 托管在自建 Gitea、当前不强制开 PR。是要求 AiHome 任务都开 PR（再想办法读 Gitea 事件），还是用「commit 合入 dev」作为合并信号？
5. **回执的候选记忆写到哪**：直接写在回执里由 AiHome 从会话里读，还是让 worker 同时写一个约定文件（如 Orca item 评论 / 报告文件）方便收集？
6. **主人评价怎么记**：先手工记在 Orca item 评论里，还是给一个固定字段？

### 已定（2027-01-02）

- **项目文档索引怎么更新（原第 7 条）**：先手工重跑 `scripts/index-project-docs.py`，试点阶段不做自动同步。重跑时机：派任务前、文档改过之后、发现索引过期时；脚本幂等，内容没变自动跳过。要不要做定时自动同步等试点跑一段再议。
- **AiHome 怎么检索项目 scope（原第 8 条）**：用脚本 `scripts/search-project-memory.py`，不给每个项目加 MCP 条目。`--project <仓库名>` 映射到 `project_id=<仓库名>`（`--project common` 是公共记忆）；AiHome 和 worker 查项目记忆都走这个脚本。

## 6. 项目 bot 与派活规则（2027-01-02 定）

### 项目 bot

- **主入口是 AiHome**：主人默认对 AiHome 交代。
- **按需派生**：某个项目还没有 bot 时，由 AiHome 用 `orca bot create` 派生一个和该项目关联的 bot（先给主人确认卡片，主人接受后才创建）；已经有就直接找那个项目 bot。
- **路由**：主人直接找项目 bot，或找 AiHome 由它指派给该项目的 bot（`orca orchestration send --to bot:<name>`）。
- **项目 bot 的配置**：记忆用 `project_id=<仓库名>`，共享公共层（`memory/common.md`、`skills/`）；项目卡里记「负责 bot」字段。
- 项目多的时候按项目分工。

### 任务分流（2027-01-02 定）

派活前先分流，不是每个任务都走完整流程：

| 任务类型 | 谁做 | 走什么 |
|---|---|---|
| 简单改动（改一行、小修、文档小改、明显无风险的小调整） | AiHome 直接改 | 不走项目卡 / worker / 回执这一整套流程 |
| 复杂或多文件改动、需要跑构建/测试验证、需要新 worktree | 派 worker | 完整流程：项目卡 → worktree（从主分支创建）→ 回执 → 知识库更新 |

### worktree / agent 会话的记忆收录（2027-01-02 定）

- **谁创建**：worktree 和 agent 会话都由 bot 通过 Orca CLI 创建（`orca worktree create` / `orca agent launch` / `orca orchestration worker-start`），不手工点界面——这样会话记录里能看见谁在什么时候做了什么，可追溯。
- **怎么进长期记忆**：Orca 里的 worktree / agent 会话只是 Orca 本地的会话记录，不会自动进 EverOS。任务结束时用 `scripts/record-task-memory.py` 把结果写进项目记忆：
  ```bash
  python3 scripts/record-task-memory.py --project app --session <orca_session_id> --worktree <worktree 路径> --note "一句话备注"
  ```
  脚本用 `orca agent read` 取会话最后一条回复，连同 worktree、分支、session id 一起写入 EverOS `project_id=<项目>`（带来源），并 flush 抽取。
- Bot 自己的聊天记录同样不自动进 EverOS：重要决定、偏好由 bot 自己用 `add_memory` 记（AiHome 已授权自动记；项目 bot 同理）。

### 派活规则（worktree）

- **worktree 默认从项目主分支创建**（2027-01-02 改定）：主分支以项目卡为准（如 lingda、lingdaConsole、lingdaWorkbench 是 `master`，app、dd-apk 是 `dev`）；主人特别要求时按主人说的来。旧规则「都建在 `dev` 上、不新建分支」已作废。
- worktree 和 agent 会话都在 Orca 平台上创建和管理（`orca worktree create` / `orca orchestration worker-start` / `orca agent launch`），不自己起终端。
- **worktree 必须显示在项目下面，不能挂到 bot 下**（2027-01-02 定）：bot 的会话里带着 `ORCA_AGENT_SESSION_ID` 等环境变量，Orca 会把 `orca worktree create` 建的 worktree 归到该 bot（`botOwner.how=created`，界面上显示在 bot 下）。bot 创建 worktree 时要清掉这些变量：

  ```bash
  env -u ORCA_AGENT_SESSION_ID -u ORCA_AGENT_SESSION_SPAWN_TOKEN -u ORCA_BOT_TOOLS_TOKEN -u ORCA_STRUCTURED_SESSION \
    orca worktree create --repo <项目> --name <名字> --base-branch <主分支> --no-parent --json
  ```

  验证过：这样建出来的 worktree `botOwner` 为空，显示在项目（repo）下。

- **agent 会话不挂到 bot 下**（2027-01-02 验证）：`orca agent launch` 不带调用者身份，建出的会话在 `orca agent list` 里显示在所属 worktree（项目）下，不会出现在 `orca bot chats` 里，不需要额外处理。`orca orchestration worker-start` 的 `--from` 默认是当前 bot 会话——这只决定 worker 出现在 bot 的 work list（追溯谁派了什么），不是项目树里的归属，保留即可。
