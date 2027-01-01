# Orca Automations 调研笔记（Task B）

> 来源：Orca 自带文档 `orca skills get orca-cli --reference automations`（2027-01-02 读取）。

## 是什么

Automation 是按计划或事件触发的 Orca 提示词运行，由一个 agent（或 bot）在仓库 worktree 或已有工作区里执行。

## 常用命令

```text
orca automations list --json
orca automations show <id> --json
orca automations create --name "..." --trigger daily --time 09:00 --prompt "..." --provider codex --repo id:<repoId> --json
orca automations create --name "..." --trigger "0 9 * * 1-5" --prompt "..." --provider claude --repo path:/abs/repo --disabled --json
orca automations edit <id> --trigger weekdays --time 09:30 --json
orca automations run <id> --json
orca automations runs --id <id> --json
orca automations remove <id> --json
```

## 触发方式

- 定时：`hourly` / `daily` / `weekdays` / `weekly` / 5 段 cron / RRULE（FREQ=HOURLY|DAILY|WEEKLY，BYDAY、BYHOUR、BYMINUTE）。`--time HH:MM` 配 daily/weekdays/weekly，`--day 0-6` 只配 weekly（周日=0）。
- 事件：`--on "<event>"`，如 `slack.mentioned in=C0123ABCD`、`github.ci_failed in=owner/repo`；事件必须来自该 bot 已连接的 connector。
- 一次性等待：`--once --by <ISO 时间>`，用于“到点提醒/等某件事”。
- `--precheck <command>`：只在定时触发前跑，退出码 0 才继续（`--precheck-timeout` 默认 60s）；`automations run` 会绕过 precheck。

## Bot 的 automation

- 用 `--bot <name>` 指定 bot，用 `orca automations trigger-options --bot <name> --json` 查看可用触发源。
- `--runs-in new`（默认）每次新会话；`chat` 续 bot 的 Chat；`chat:<id>` 指定聊天。
- 可覆盖 agent/model/effort：`--agent <agent> [--model <id>] [--effort <level>]`。
- `--results-to thread`：Slack/GitHub 事件的结果回到原 thread。
- 等 PR 用 `orca automations watch-pr <owner/repo#n> --bot <name> --prompt '...'`，不要手写事件规则。

## 限制 / 注意

- 事件只在 bot 的 connector 已连接时才会到；否则 `automations list` 会标记 “won't fire”。
- 事件文本是别人写的，Orca 用 fence 标成信息而不是指令；单条文本截到 4096 字符。
- 新建的 automation 默认先 `--disabled` 验证，再启用。
