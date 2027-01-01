# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp<2"]
# ///
"""Raven MCP bridge — exposes Raven's A2A endpoint as an MCP tool.

Raven itself is not an MCP server; it serves A2A (JSON-RPC over HTTP) at
http://127.0.0.1:8710/a2a with a bearer token from ~/.raven/config.json
(a2a.server.token). This script is a tiny stdio MCP server that forwards a
message to that endpoint and returns Raven's answer text.

Run via: uv run /path/to/raven-mcp.py
"""

import json
import os
import uuid
import urllib.request

from mcp.server.fastmcp import FastMCP

CONFIG = os.path.expanduser("~/.raven/config.json")
DEFAULT_URL = "http://127.0.0.1:8710/a2a"

mcp = FastMCP("raven")


def _a2a_config():
    try:
        with open(CONFIG) as f:
            cfg = json.load(f)
        a2a = cfg.get("a2a", {}).get("server", {})
        return a2a.get("token", ""), a2a.get("path", "/a2a")
    except Exception:
        return "", "/a2a"


def _extract_text(result: dict) -> str:
    """Pull the answer text out of an A2A SendMessage result."""
    task = result.get("task") or {}
    status = task.get("status") or {}
    parts = (status.get("message") or {}).get("parts") or []
    texts = [p.get("text", "") for p in parts if p.get("text")]
    if texts:
        return "\n".join(texts)
    # fall back to artifacts if present
    out = []
    for art in task.get("artifacts") or []:
        for p in art.get("parts") or []:
            if p.get("text"):
                out.append(p["text"])
    return "\n".join(out) or json.dumps(result, ensure_ascii=False)[:2000]


@mcp.tool()
def raven_task(message: str, timeout: int = 600) -> str:
    """Send a task to Raven (the agent host on this machine) and return its final answer.

    Use this for multi-step work Raven can orchestrate (research, code, design,
    oncall). Raven runs with its own tools and memory; give it a complete,
    self-contained instruction, including any file paths or context it needs.
    """
    token, path = _a2a_config()
    if not token:
        return "Raven A2A is not configured (no a2a.server.token in ~/.raven/config.json)."
    base = os.environ.get("RAVEN_A2A_URL", DEFAULT_URL).rstrip("/")
    if not base.endswith("/a2a"):
        base = base + path if path.startswith("/") else base + "/" + path
    payload = {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": "SendMessage",
        "params": {
            "message": {
                "messageId": str(uuid.uuid4()),
                "role": "ROLE_USER",
                "parts": [{"text": message}],
            }
        },
    }
    req = urllib.request.Request(
        base,
        data=json.dumps(payload).encode(),
        headers={
            "content-type": "application/json",
            "Authorization": f"Bearer {token}",
            "A2A-Version": "1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode())
    except Exception as e:  # connection refused, timeout, auth, etc.
        return f"Raven A2A call failed: {e}"
    if "error" in body:
        return f"Raven A2A error: {json.dumps(body['error'], ensure_ascii=False)[:1000]}"
    return _extract_text(body.get("result") or {})


if __name__ == "__main__":
    mcp.run()
