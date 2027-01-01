#!/usr/bin/env python3
"""把一次 Orca 任务（worktree / agent 会话）的结果写进 EverOS 的项目记忆。

用法：
    python3 scripts/record-task-memory.py --project app --session <orca_session_id> \
        [--worktree /path/to/worktree] [--note "补充说明"]

做的事：
  1. 若给了 --session：用 `orca agent read <id> --json --limit 20` 取会话内容，
     摘出最后一条 assistant 消息作为“结果摘要”；
  2. 若给了 --worktree：用 git 读当前分支；
  3. 拼成一条任务记录（含 worktree、分支、session id、摘要、备注），
     通过 EverOS HTTP API 写入 project_id=<project>（app_id=aihome，user_id=owner），
     然后 flush 触发抽取；
  4. 打印写入结果和 session_id。
"""

import argparse
import json
import subprocess
import sys
import time
import urllib.request

EVEROS = "http://127.0.0.1:8000"


def http_post(path, payload, timeout=120):
    req = urllib.request.Request(
        EVEROS + path,
        data=json.dumps(payload).encode(),
        headers={"content-type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def read_session(session_id):
    """Return the last assistant message text from an Orca agent session."""
    out = subprocess.run(
        ["orca", "agent", "read", session_id, "--json", "--limit", "20"],
        capture_output=True, text=True, timeout=60,
    )
    if out.returncode != 0:
        raise RuntimeError(f"orca agent read failed: {out.stderr[:200]}")
    data = json.loads(out.stdout)
    entries = data.get("result", {}).get("entries", [])
    for e in reversed(entries):
        if e.get("kind") == "message" and e.get("role") == "assistant" and e.get("text"):
            return e["text"]
    return ""


def git_branch(path):
    try:
        r = subprocess.run(["git", "-C", path, "branch", "--show-current"],
                           capture_output=True, text=True, timeout=15)
        return r.stdout.strip()
    except Exception:
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True, help="EverOS project_id，如 app")
    ap.add_argument("--session", help="Orca agent session id")
    ap.add_argument("--worktree", help="worktree 路径")
    ap.add_argument("--note", default="", help="补充说明")
    ap.add_argument("--no-flush", action="store_true")
    args = ap.parse_args()

    parts = ["任务记录"]
    if args.worktree:
        parts.append(f"worktree: {args.worktree}")
        br = git_branch(args.worktree)
        if br:
            parts.append(f"branch: {br}")
    if args.session:
        parts.append(f"orca session: {args.session}")
    if args.note:
        parts.append(f"备注: {args.note}")
    summary = ""
    if args.session:
        try:
            summary = read_session(args.session)[:1500]
        except Exception as e:
            print(f"warn: 读取会话失败：{e}", file=sys.stderr)
    if summary:
        parts.append(f"结果摘要: {summary}")
    content = "\n".join(parts)

    now_ms = int(time.time() * 1000)
    session_id = f"task-{args.project}-{time.strftime('%Y%m%d-%H%M%S')}"
    payload = {
        "session_id": session_id,
        "app_id": "aihome",
        "project_id": args.project,
        "messages": [{
            "sender_id": "owner",
            "sender_name": "AiHome",
            "role": "user",
            "timestamp": now_ms,
            "content": content,
        }],
    }
    res = http_post("/api/v2/memory/add", payload)
    print("add:", json.dumps(res, ensure_ascii=False)[:300])
    if not args.no_flush:
        fl = http_post("/api/v2/memory/flush", {
            "session_id": session_id, "app_id": "aihome", "project_id": args.project,
        })
        print("flush:", json.dumps(fl, ensure_ascii=False)[:200])
    print("session_id:", session_id)
    print("content:", content[:200].replace("\n", " "))


if __name__ == "__main__":
    main()
