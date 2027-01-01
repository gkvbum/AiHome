# Memory

One line per fact, newest first. Longer notes go in memory/<topic>.md.
- 2027-01-02 主人定：用 app 项目做试点，跑通「项目接入 → 任务回执 → 知识库更新」闭环；草案放 AiHome 仓库 docs/project-loop.md 和 projects/app.md。
- 2027-01-02 主人定：阶段验证可并行做可行性验证（无依赖的先做），验收标准不放宽；并行/依赖关系已写入 AiHome docs/plan.md。
- 2027-01-01 AiHome 仓库在 /Users/kvbu/workspace/AiHome（github gkvbum/AiHome），已注册到 Orca。主人用中文交流。
- 2027-01-01 主人目标：Orca 作开发平台、Raven 作 Bot 大脑、EverOS 作 Bot/所有 agent/项目文档的长期记忆、EverMe 作学习能力，打造可自我学习进步、换电脑换模型都能用的 AI 团队；记忆和能力都分公共与项目两层。
- 2027-01-02 EverMind 生态调研笔记在 memory/evermind.md；阶段 1 约定见 AiHome 仓库 docs/phase1.md，种子技能 skills/research-design-doc/SKILL.md。
- 2027-01-02 已装 Raven v0.2.11（~/.raven，custom provider 走 Orca 网关，A2A 127.0.0.1:8710）和 EverOS v1.8.0（~/.everos，127.0.0.1:8000）；网关同步脚本 AiHome/scripts/sync-gateway.py，Raven MCP 桥 scripts/raven-mcp.py；bot tools 已加 everos、raven。Bot 设置里的 MCP 服务器开关目前是关的，需要打开工具才会到 Bot。
- 2027-01-02 本地 embedding 已配好：Ollama（/Applications/Ollama.app，11434）+ bge-m3（HF GGUF 导入，1024 维），EverOS [embedding] 指向它，search_memory 可用；EverOS/Raven A2A/Ollama 由 ~/Library/LaunchAgents/com.aihome.*.plist 常驻（launchd）。
- 2027-01-02 主人定：Raven 默认模型 claude-sonnet-5-6（低于 opus5.6 由我定）；团队公共记忆放 AiHome 仓库 memory/common.md；EverOS scope：user_id=owner / app_id=aihome / project_id=common（个人）、project_id=<仓库名>（项目）；SkillHub 默认关；不上 EverMe 云端；授权我自动 add_memory 记决定和偏好。
- 2027-01-02 阶段 1 Task B 完成：用 research-design-doc 技能调研 Orca automations，产出 docs/orca-automations.md。
- 2027-01-02 本地 rerank 已配：scripts/rerank-server.py（fastembed bge-reranker-v2-m3-int8，11435），EverOS [rerank] provider=vllm；launchd com.aihome.rerank 常驻；health rerank=true。
- 2027-01-02 备份：scripts/backup-bot-home.py 把 bot home（MEMORY.md/SOUL.md/gateway.json/bot-tools.json/memory/skills）镜像到仓库 bot/aihome/，EverOS 数据（~/.everos/aihome + doc-index）镜像到 bot/everos/；Orca automation「AiHome bot 记录备份（每3天）」cron 0 9 */3 * * 自动提交推送。
