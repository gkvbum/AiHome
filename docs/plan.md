# AiHome 设计文档：有记忆的 AI 团队

> 状态：草案 v0.1（2027-01-01）

## 目标

用 Orca 作为开发平台，打造一支有长期记忆、能自我学习进步的 AI 团队；换电脑、换模型都能继续使用。

## 组件分工

| 组件 | 角色 |
|---|---|
| Orca | 开发平台与载体：团队、任务、会话、工作区、审批、交付物（PR / 文档） |
| Raven | 每个 Bot 的大脑：规划、拆解任务、调用子 agent、检索技能 |
| EverOS | 长期记忆层：Bot、所有 agent、项目文档的记忆存储与检索 |
| EverMe | 个人记忆与习惯学习：跨 agent 共享关于主人的记忆 |
| SkillForge | 技能检索层：本地技能、EverOS 经验、SkillHub 目录、项目技能 |

## 分层

### 记忆

| 层 | 内容 | 归属 |
|---|---|---|
| 个人记忆 | 主人的偏好、沟通风格、习惯 | EverMe |
| 团队公共记忆 | 团队规范、通用流程、工具用法、跨项目经验 | 团队公共库 |
| 项目记忆 | 项目文档、决策、领域知识、踩过的坑 | 对应项目 |

- 项目文档（仓库里的事实源）与项目记忆（派生的决策原因、教训）分开存放，避免复制过期。
- 状态以 Orca items 和 GitHub 为准；EverOS 只做检索与沉淀，不做唯一真相。

### 能力

| 层 | 内容 |
|---|---|
| 公共能力 | 通用技能 / 流程（SKILL.md） |
| 项目能力 | 项目专属技能 / 规范 |

## 原则

1. 记忆与技能用 Markdown / SKILL.md 存储，不绑定模型和机器；记忆本体放 git，EverOS 作为索引层。
2. 模型相关调优（提示、策略）单独成层，可针对新模型重新生成。
3. 公共层（记忆、技能）的改动需主人审批，可回滚。
4. 密钥不进记忆；SkillHub 下载的技能执行前先审阅；外部检索可关闭。
5. 先跑通最小闭环，再逐层接入；每阶段可回退。

## 阶段计划

### 阶段 0：定设计（已完成）
- 本文档；写入规则、目录布局、SKILL.md 规范
- 验收：设计定稿（约定见 `docs/phase1.md`）

### 阶段 1：最小闭环（已完成，Bot = AiHome 试点）
- 不引入新组件，用 Orca 现有能力（`MEMORY.md`、`memory/`、`skills/`）
- 任务结束写回经验 → 提炼成 SKILL.md → 下次任务检索到并用上
- 验收：下次同类任务能复用上次的经验，无需主人重复交代
- 结果（2027-01-02）：Task B 完成——用 `research-design-doc` 技能调研 Orca automations 并写成 `docs/orca-automations.md`，技能被自动加载并按步骤执行

### 阶段 2：验证 Orca + Raven 的接法（spike 已完成）
- 本机安装 Raven，先走“Bot 调 Raven 作为工具 / 子 agent”
- 确认 Orca 能否直接把 Raven 作为 bot 的 agent；不行就固定在工具层
- 验收：在 Orca 里通过 Raven 完成一个多步任务
- 结果：已装 Raven v0.2.11，A2A（8710）+ MCP 桥 `raven_task` 可用；默认模型 `claude-sonnet-5-6`（见 `docs/raven-everos.md`）
- 验收（2027-01-02）：通过 `raven_task` 让 Raven 读两份文档并回答三个问题，多步任务完成

### 阶段 3：EverOS 接入（spike 已完成）
- 自托管 EverOS，把三层记忆接入检索；记忆本体放 git
- 验收：换一台机器 clone 后记忆可恢复
- 结果：EverOS v1.8.0 本地运行（8000），Ollama + bge-m3 做 embedding，MCP `everos` 工具已接入；scope 约定见 `docs/phase1.md`
- 验收（2027-01-02）：把 `~/.everos` 复制到另一目录、用 `--root` + 8010 端口起一个新实例，能搜到已存的记忆（换机恢复的模拟）

### 阶段 4：EverMe 个人记忆（已定：不上云，方案 B）
- 2027-01-02 主人决定：不用 EverMe 云端；个人记忆层用本地 EverOS + 规范实现
- 原方案（安装 EverCli，验证跨 agent 共享，评估隐私与费用）搁置

### 阶段 5：SkillForge / SkillHub 技能层（spike 完成）
- 公共技能与项目技能走 SkillForge 检索；SkillHub 默认关闭或只读
- 验收：两个 Bot 能共享并复用同一个技能
- 结果（2027-01-02）：SkillHub 已关（`skillForge.router.hub.enabled=false`、`autoInstall=off`）；`research-design-doc` 技能已放入 Raven 本地技能目录 `~/.raven/workspace/skills/`，`raven skill list --source workspace` 能看到（AiHome 与 Raven 共用同一份 SKILL.md）

### 阶段 6：学习闭环与治理
- 收集反馈信号（PR 是否合并、测试、返工、主人评价），定期复盘生成或修订技能
- 公共层改动走审批 + 可回滚，并记录效果指标
- 验收：能看到“团队在变好”的数据
- 前置闭环（2027-01-02 起，app 试点）：项目接入 → 任务反馈 → 知识库更新，草案见 `docs/project-loop.md`，项目卡见 `projects/app.md`

### 并行验证与依赖（2027-01-02 定）

没有硬依赖的阶段可以并行做**可行性验证**（安装、跑通最小示例、看 Orca 里能不能用），不必按 1→2→3→4 的顺序等；但每个阶段仍按各自的验收项判定，验收标准不放宽，哪层不通可单独回退。

| 阶段 | 依赖 | 安排 |
|---|---|---|
| 1 最小闭环（Task B） | 无 | 等下一个真实同类任务，被动验证，不为它停掉其他阶段 |
| 2 Raven 接入 | 无 | 先开 spike：本机装 Raven，验证 Orca 能否直接当 bot agent，不行就固定在工具层 |
| 3 EverOS | 无 | 先开 spike：自托管装起来，验证换机 clone 后记忆可恢复 |
| 4 EverMe | 无（但涉及费用与隐私决定） | 等 2、3 有结果再上，先定 $24.99/月 和隐私边界 |
| 5 SkillForge / SkillHub | 依赖 3（EverOS 检索层）和已有技能 | 可先看 SkillHub 本地技能检索，完整验证等 3 |
| 6 学习闭环与治理 | 依赖 1–5 有反馈数据 | 不提前 |

推荐顺序：并行开 2、3 两个 spike → 1 的 Task B 挂着等真实任务 → 4 视 2、3 结果决定 → 5、6 按依赖跟上。

## 待定问题

- Orca 的 Bot 与 Raven 的运行时关系（工具层 vs agent 层）
- 公共记忆的存放位置与同步方式
- EverOS 云版 / 自托管的选择
- 反馈信号如何采集与评分
