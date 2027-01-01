# Raven / EverOS 接入记录（2027-01-02）

## 已装好的组件

| 组件 | 位置 | 端口 / 命令 |
|---|---|---|
| Raven v0.2.11 | `~/.local/bin/raven`，配置 `~/.raven/config.json` | `raven agent -m '...'`；A2A：`raven a2a serve` → `http://127.0.0.1:8710/a2a` |
| EverOS v1.8.0 | `~/.local/bin/everos`，配置 `~/.everos/everos.toml` | `everos server start` → `http://127.0.0.1:8000` |
| 网关同步 | `scripts/sync-gateway.py` | 读 Orca 注入的 `ANTHROPIC_BASE_URL` / `ANTHROPIC_AUTH_TOKEN`，写两边的 LLM 配置 |
| Raven MCP 桥 | `scripts/raven-mcp.py`（工具 `raven_task`） | 调 Raven A2A，`uv run` 启动 |
| EverOS MCP | `uvx everos-mcp`（需 `EVEROS_BASE_URL=http://127.0.0.1:8000`） | 工具：search_memory / add_memory / get_profile / list_memories 等 |
| Ollama + bge-m3 | `/Applications/Ollama.app`（CLI 在 `Contents/Resources/ollama`），模型 `bge-m3`（Q8_0 GGUF，1024 维） | `http://127.0.0.1:11434`，给 EverOS 做 embedding |
| 本地 rerank | `scripts/rerank-server.py`（fastembed ONNX，`BAAI/bge-reranker-v2-m3-int8`，缓存 `~/.cache/fastembed-rerank`） | `http://127.0.0.1:11435/v1/rerank`，EverOS `[rerank]` 用 `provider=vllm` |
| 常驻服务 | `~/Library/LaunchAgents/com.aihome.{everos,raven-a2a,ollama,rerank}.plist` | launchd 登录自启 + 挂了自动拉起 |

## 网关配置

- 网关地址优先级：`gateway.json` 的 `base_url`（手动固定）> 环境变量 `ANTHROPIC_BASE_URL`（跟随 Orca）> `GATEWAY_BASE_URL`。
- `gateway.json` 在 `~/.orca/bots/aihome/gateway.json`；key 永远来自环境变量（`api_key_env`，默认 `ANTHROPIC_AUTH_TOKEN`），不写进文件。
- 启动服务前先跑：`python3 scripts/sync-gateway.py`（`--dry-run` 只打印，`--base-url` 临时覆盖）。
- Raven 的 `custom` provider 用 `protocol: chat`、`apiBase: <网关>/v1`；`agents.defaults.temperature` 设为 `1.0`（网关不接受 claude-haiku-5-5 的非默认 temperature）。
- 默认模型 `custom/claude-sonnet-5-6`（2027-01-02 定；低于 opus 5.6 的模型由 AiHome 自行决定）。
- SkillHub 默认关闭：`skillForge.router.hub.enabled=false`、`skillForge.autoInstall=off`（需要时再开）。

## 已验证

- `raven agent -m` 单次任务：通过。
- A2A `SendMessage`（Bearer token 来自 `~/.raven/config.json` 的 `a2a.server.token`）：返回答案。
- MCP 桥 `raven_task`：tools/list、tools/call 都通（"2+2 is 4."）。
- EverOS 记忆闭环：`/api/v2/memory/add` → `/flush` → 生成 `~/.everos/.../episodes/*.md` → `/api/v2/memory/search`（keyword）能召回。
- EverOS MCP：`add_memory` / `list_memories` 正常；接上 Ollama bge-m3 后 `search_memory`（hybrid）正常（health 显示 `embed: true`）。
- 本地 rerank：`bge-reranker-v2-m3-int8`（ONNX，约 0.57 GB）在 11435 端口，EverOS health 显示 `rerank: true`（2027-01-02）。
- 常驻：launchd 三个 agent 已加载（`launchctl list | grep aihome`），EverOS / Raven A2A / Ollama 均在线。

## 已知限制

- **Ollama 拉模型被代理挡**：本机 FlClash 的 fake-IP（198.18.x.x）让 `ollama pull` 报 "redirect target not allowed"。绕法：从 Hugging Face 下 GGUF（`gpustack/bge-m3-GGUF`），`ollama create bge-m3 -f Modelfile` 导入。
- 网关 token 变化后要重跑 `sync-gateway.py`（配置里存的是当时的 key）。
- 网关没有 embedding 模型（只列 14 个 Claude 聊天模型），所以 embedding 走本地。
