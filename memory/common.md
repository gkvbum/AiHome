# 团队公共记忆

> 这里放团队公共层的记忆：规范、决定、通用经验。由 AiHome 维护，改动走 Git 提交。
> 个人记忆和可检索的经验在 EverOS（scope：user_id=owner / app_id=aihome / project_id=common）。

## 决定记录

- 2027-01-02 Raven 默认模型用 `claude-sonnet-5-6`（低于 opus 5.6 的模型由 AiHome 自行决定，无需再确认）。
- 2027-01-02 公共记忆放 AiHome 仓库（本目录），EverOS 存可检索的经验和个人记忆。
- 2027-01-02 EverOS scope 约定：个人 `user_id=owner`；团队公共 `project_id=common`；项目记忆 `project_id=<仓库名>`；`app_id=aihome`。
- 2027-01-02 SkillHub 默认关闭（`skillForge.router.hub.enabled=false`、`autoInstall=off`），需要时再开。
- 2027-01-02 主人授权 AiHome 自己记重要决定和偏好（`add_memory`），不用先问。
- 2027-01-02 不上 EverMe 云端（方案 B）：个人记忆层用本地 EverOS + 规范实现。
- 2027-01-02 本地 embedding 用 Ollama + bge-m3（1024 维）；EverOS/Raven A2A/Ollama 由 launchd 常驻。
- 2027-01-02 派活规则改定：worktree 默认从项目主分支创建（主分支以项目卡为准，如 lingda 是 `master`），主人特别要求时除外；不再是「建在 dev 分支上、不新建分支」。创建时仍要清掉 bot 会话环境变量，让 worktree 显示在项目下（见 `docs/project-loop.md` 第 6 节）。
