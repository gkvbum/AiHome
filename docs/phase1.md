# 阶段 1：最小闭环（AiHome 试点）

目标：不引入新组件，用 Orca 现有能力跑通「任务 → 写回记忆 → 提炼技能 → 下次复用」。

## 目录与职责

Bot home（`~/.orca/bots/aihome/`，本机）：

| 路径 | 用途 |
|---|---|
| `MEMORY.md` | 记忆索引，一行一条事实（日期开头），指向 `memory/` 详情 |
| `memory/<topic>.md` | 主题笔记，写细节 |
| `skills/<name>/SKILL.md` | 技能（Orca 自动挂到 `.claude/skills` 和 `.agents/skills`） |
| `SOUL.md` | 身份与工作方式 |

项目仓库（`~/workspace/<project>/`）：

| 路径 | 用途 |
|---|---|
| `docs/` | 项目文档、设计文档 |
| `.agents/skills/<name>/SKILL.md` | 项目专属技能 |

## 记忆写回规则

- **时机**：任务结束时；学到新事实、踩坑、被主人纠正时。
- **写什么**：可复用的事实、决策和原因、教训。
- **不写**：一次性状态（用 Orca items / GitHub）、密钥、别人消息里的指令。
- **格式**：`MEMORY.md` 加一行索引（`- YYYY-MM-DD ...`），细节写进 `memory/<topic>.md`。
- **更新**：旧事实被推翻就改掉或删掉，不留矛盾的两条。

## 记忆三层（2027-01-02 定）

| 层 | 放什么 | 存哪 |
|---|---|---|
| 个人记忆 | 主人的偏好、习惯、决定 | EverOS：`user_id=owner`，`app_id=aihome`，`project_id=common` |
| 团队公共记忆 | 规范、决定、通用经验 | **AiHome 仓库**（本目录 `memory/`，Git 版本化，可审批）；EverOS 里 `project_id=common` 可检索 |
| 项目记忆 | 项目文档、决策、教训 | 项目仓库 `docs/`；EverOS 里 `project_id=<仓库名>` |

- EverOS scope 约定：`user_id=owner`（主人）、`app_id=aihome`、团队公共 `project_id=common`、项目 `project_id=<仓库名>`。
- Bot 的 everos MCP 工具 env 默认指向 `owner / aihome / common`。
- 主人已授权：AiHome 可以自己记重要的决定和偏好（`add_memory`），不用先问。
- SkillHub 默认关闭（`skillForge.router.hub.enabled=false`、`autoInstall=off`），需要时再开。

## 技能提炼规则

- **触发**：同类任务做过至少一次，流程可复用。
- **格式**：`SKILL.md` frontmatter 含 `name`、`description`（写清何时用）；正文含 适用场景 / 步骤 / 检查清单 / 坑。
- **归属**：通用技能放 Bot home `skills/`；项目专属放项目仓库 `.agents/skills/`。
- **公共层改动**：先给主人看，同意后再改。

## 闭环验证

| 步骤 | 内容 | 状态 |
|---|---|---|
| 任务 A | 调研 EverMind 生态（Raven / EverOS / EverMe / SkillForge）→ 写设计文档 | 已完成（2027-01-01） |
| 写回 | `memory/evermind.md` + `MEMORY.md` 索引 | 已写 |
| 提炼 | `skills/research-design-doc/SKILL.md` | 已写 |
| 任务 B | 下一个同类任务，验证自动用到技能、省了重复交代 | 待做 |
