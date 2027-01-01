# EverMind 生态调研笔记（2027-01-01）

## 产品线

- **EverOS**：开源（Apache 2.0）AI Agent 长期记忆操作系统，本地优先，Markdown 存记忆源数据（SQLite + LanceDB），跨会话/跨任务/跨工作流记忆。官方报告 LoCoMo 94.61%、LongMemEval 94.0%。有开源版和全托管云版；底层是 EverCore。
- **Raven**：开源 agent harness（"harness of harnesses"），内置 Research / Code / Design / Oncall，能编排第三方 agent（ACP / CLI / OpenAI 兼容），Powered by EverOS，带 Evolver / Curator 自进化（标注实验性）。安装：`curl -fsSL https://raven.evermind.ai/install.sh | bash`；WebUI：`raven web`。
- **EverMe**：面向个人的记忆中心 / 数字分身，基于 EverOS。记忆分个人资料、行为习惯、情境经历、前瞻洞察四类，可纠正、回滚。跨 agent 共享（Claude Code 原生插件，Cursor/Codex 等用 MCP）。专业版 $24.99/月。
- **SkillForge**：Raven 里的技能检索与分发层，来源：本地 `~/.raven/workspace/skills`、EverOS 记忆、SkillHub 远程目录、项目 `.agents/skills`。`raven skill list/get/block` 管理。开 SkillHub 时查询文本会发到外部（`skillForge.router.hub.enabled: false` 可关）；`autoInstall` 默认 auto，下载的 bundle 执行前要审。
- **SkillHub**：EverMind 的开放技能库（SKILL.md），宣传口径 1,240+ 每周精炼，Raven 文档写 100,000+/114,000+，数字对不上。提供 HTTP API 和多种插件。

## 对 AiHome 的结论

- Orca 已有编排/记忆/技能；Raven 也有 → 要定唯一事实源：状态以 Orca items + GitHub 为准，EverOS 只做检索与沉淀。
- Orca Bot 底层是 Claude Code / Codex 等 TUI agent，Raven 本身是 host agent → 接法二选一：Bot 就是 Raven，或 Bot 把 Raven 当工具/子 agent。倾向先走后者。
- EverMe 学的是"主人"，不是团队学习能力；团队学习靠 EverOS 沉淀 + SkillForge 复用 + Raven Evolver。
- 本机（2027-01-01）未安装 raven / evercli，没有 `~/.raven`、`~/.everos`、`~/.everme`。
