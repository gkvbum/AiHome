# Raven / EverOS 接入记录（2027-01-02）

## 已装好的组件

| 组件 | 位置 | 端口 / 命令 |
|---|---|---|
| Raven v0.2.11 | `~/.local/bin/raven`，配置 `~/.raven/config.json` | `raven agent -m '...'`；A2A：`raven a2a serve` → `http://127.0.0.1:8710/a2a` |
| EverOS v1.8.0 | `~/.local/bin/everos`，配置 `~/.everos/everos.toml` | `everos server start` → `http://127.0.0.1:8000` |
| 网关同步 | `scripts/sync-gateway.py` | 读 Orca 注入的 `ANTHROPIC_BASE_URL` / `ANTHROPIC_AUTH_TOKEN`，写两边的 LLM 配置 |
| Raven MCP 桥 | `scripts/raven-mcp.py`（工具 `raven_task`） | 调 Raven A2A，`uv run` 启动 |
| EverOS MCP | `uvx everos-mcp`（需 `EVEROS_BASE_URL=http://127.0.0.1:8000`） | 工具：search_memory / add_memory / get_profile / list_memories 等 |

## 网关配置

- 网关地址优先级：`gateway.json` 的 `base_url`（手动固定）> 环境变量 `ANTHROPIC_BASE_URL`（跟随 Orca）> `GATEWAY_BASE_URL`。
- `gateway.json` 在 `~/.orca/bots/aihome/gateway.json`；key 永远来自环境变量（`api_key_env`，默认 `ANTHROPIC_AUTH_TOKEN`），不写进文件。
- 启动服务前先跑：`python3 scripts/sync-gateway.py`（`--dry-run` 只打印，`--base-url` 临时覆盖）。
- Raven 的 `custom` provider 用 `protocol: chat`、`apiBase: <网关>/v1`；`agents.defaults.temperature` 设为 `1.0`（网关不接受 claude-haiku-5-5 的非默认 temperature）。
- 默认模型目前是 `custom/claude-haiku-5-5`（试跑够用，正式可换 sonnet）。

## 已验证

- `raven agent -m` 单次任务：通过。
- A2A `SendMessage`（Bearer token 来自 `~/.raven/config.json` 的 `a2a.server.token`）：返回答案。
- MCP 桥 `raven_task`：tools/list、tools/call 都通（"2+2 is 4."）。
- EverOS 记忆闭环：`/api/v2/memory/add` → `/flush` → 生成 `~/.everos/.../episodes/*.md` → `/api/v2/memory/search`（keyword）能召回。
- EverOS MCP：stdio 握手、tools/list 正常（无 embedding key，向量/混合检索关闭，关键词检索可用）。

## 待办 / 限制

- **Bot 设置里的 MCP 服务器开关目前是关的**（`orca bot tools` 显示 "Your MCP servers: off"），需要在 Orca 的 Bot 设置 › Tools 里打开，everos / raven 工具才会进到 Bot 会话。
- 没有 embedding / rerank key：EverOS 的向量检索、混合检索、反思、技能抽取不可用；以后可配 DeepInfra 或其它 OpenAI 兼容 embedding 端点。
- 服务进程要常驻：目前是手动后台启动（`everos server start`、`raven a2a serve`），重启电脑后要重新起。
