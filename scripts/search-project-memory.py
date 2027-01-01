#!/usr/bin/env python3
"""按项目 scope 检索 EverOS 记忆（项目文档索引 + 项目卡 + 派生记忆）。

用法（在 AiHome 仓库根目录或任意目录）：

    python3 scripts/search-project-memory.py --project app --query "app 改完代码至少要跑哪些命令"
    python3 scripts/search-project-memory.py --project app --query "shared 新增源码文件谁评审" --top-k 5
    python3 scripts/search-project-memory.py --project common --query "EverOS scope 约定"

做什么：
  1. 把 --project 映射到 EverOS scope：user_id=owner / app_id=aihome / project_id=<project>
     （--project common 就是团队公共记忆；项目记忆用仓库名，如 app）。
  2. 调本机 EverOS POST /api/v2/memory/search（默认 hybrid：关键词 + 向量 + rerank），
     打印每条命中的分数、来源（文档路径 / 章节，能确定时）和摘要（过长截断），以及命中总数。
     默认只保留分数 ≥ 0.25 的命中（--min-score 可调，0 不过滤）；不相关的问题过滤后为空就明确说没找到。
  3. 查不到时明确说「没找到」；请求失败打印错误并以非 0 退出。
     - 退出码：0 = 请求成功（含 0 条命中）；1 = 请求失败；2 = 参数错误。

来源怎么确定：
  - 优先查索引脚本写的 state 文件（~/.everos/doc-index/<app_id>-<project_id>.json），
    用 session_id 精确对回 source（文档路径）和 section（章节）；
  - state 里没有的条目（如手工 add_memory 记的派生记忆）就从摘要 / 正文里找
    「来源：…」「章节：…」或第一个 .md 路径；找不到就写「—」。

决定（2027-01-02）：AiHome 和 worker 查项目记忆都走这个脚本，不给每个项目加专属 MCP 条目
（Bot 的 everos MCP 固定 project_id=common，见 docs/project-loop.md 第 5 节）。
脚本不存任何密钥。

依赖：只用 Python 标准库。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_BASE_URL = "http://127.0.0.1:8000"
DEFAULT_APP_ID = "aihome"
DEFAULT_USER_ID = "owner"
DEFAULT_TOP_K = 5
DEFAULT_MAX_CHARS = 300  # 每条摘要最多打印多少字
DEFAULT_MIN_SCORE = 0.25  # 低于此分数的命中丢弃（实测不相关查询约 0.20，相关查询 ≥ 0.33）
DEFAULT_STATE_DIR = Path.home() / ".everos" / "doc-index"

_PATH_RE = re.compile(r"(?:/[\w.\-\u4e00-\u9fff]+)+\.md|[\w.\-\u4e00-\u9fff/]+\.md")
_SOURCE_RE = re.compile(r"来源[:：]\s*([^；;，,。\n]+)")
_SECTION_RE = re.compile(r"章节[:：]\s*([^；;，,。\n（(]+)")


def api(base_url: str, path: str, body: dict, timeout: float = 60.0) -> dict:
    """调用 EverOS HTTP API，返回解析后的 JSON；HTTP 错误抛 RuntimeError。"""
    req = urllib.request.Request(
        base_url.rstrip("/") + path,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:400]
        raise RuntimeError(f"POST {path} -> HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"POST {path} -> 无法连接 {base_url}: {exc.reason}") from exc
    except (TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"POST {path} -> 响应异常: {exc}") from exc


def load_index_state(state_dir: Path, app_id: str, project_id: str) -> dict[str, dict]:
    """读索引脚本的 state 文件，返回 session_id → 条目（含 source / source_display / section）。"""
    path = state_dir / f"{app_id}-{project_id}.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    entries = data.get("entries", {})
    return entries if isinstance(entries, dict) else {}


def guess_source(ep: dict) -> tuple[str, str]:
    """从 episode 文本里猜来源路径和章节；猜不到返回空串。"""
    text = " ".join(str(ep.get(k) or "") for k in ("subject", "summary", "episode"))
    source = ""
    m = _SOURCE_RE.search(text)
    if m:
        source = m.group(1).strip()
    if not source:
        m = _PATH_RE.search(text)
        if m:
            source = m.group(0)
    m = _SECTION_RE.search(text)
    section = m.group(1).strip() if m else ""
    return source, section


def describe_source(ep: dict, index_state: dict[str, dict]) -> str:
    """返回「来源 › 章节」一行；state 里有就精确取，没有就猜，猜不到写 —。"""
    sid = ep.get("session_id") or ""
    known = index_state.get(sid)
    if known:
        source = known.get("source") or known.get("source_display") or ""
        section = known.get("section") or ""
        part = known.get("part") or ""
        label = source
        if section:
            label += f" › {section}"
        if part and "/" in part and not part.endswith("/1"):
            label += f"（分段 {part}）"
        return label or "—"
    source, section = guess_source(ep)
    if source and section:
        return f"{source} › {section}"
    if source:
        return source
    return "—"


def truncate(text: str, max_chars: int) -> str:
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if max_chars > 0 and len(text) > max_chars:
        return text[: max_chars - 1].rstrip() + "…"
    return text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="按项目 scope（project_id=<project>）检索 EverOS 记忆，打印分数、来源和摘要",
    )
    parser.add_argument("--project", required=True, help="项目名（仓库名，如 app）；common 为团队公共记忆")
    parser.add_argument("--query", required=True, help="检索问题 / 关键词（2～8 个词最准，别贴整段话）")
    parser.add_argument("--top-k", type=int, default=DEFAULT_TOP_K, help=f"最多返回几条（默认 {DEFAULT_TOP_K}，-1 让 EverOS 决定）")
    parser.add_argument("--method", default="hybrid", choices=["hybrid", "keyword", "vector"], help="检索方式（默认 hybrid）")
    parser.add_argument("--min-score", type=float, default=DEFAULT_MIN_SCORE, help=f"最低分数，低于它的命中丢弃（默认 {DEFAULT_MIN_SCORE}；0 不过滤；只对 hybrid 生效）")
    parser.add_argument("--app-id", default=DEFAULT_APP_ID, help=f"EverOS app_id（默认 {DEFAULT_APP_ID}）")
    parser.add_argument("--user-id", default=DEFAULT_USER_ID, help=f"EverOS user_id（默认 {DEFAULT_USER_ID}）")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help=f"EverOS 地址（默认 {DEFAULT_BASE_URL}）")
    parser.add_argument("--state-dir", type=Path, default=DEFAULT_STATE_DIR, help=f"索引状态目录（默认 {DEFAULT_STATE_DIR}）")
    parser.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS, help=f"每条摘要最多打印多少字（默认 {DEFAULT_MAX_CHARS}，0 不截断）")
    parser.add_argument("--json", action="store_true", help="输出原始 JSON（不打印格式化文本）")
    args = parser.parse_args(argv)

    query = args.query.strip()
    project = args.project.strip()
    if not query or not project:
        print("--project 和 --query 不能为空", file=sys.stderr)
        return 2
    if args.top_k == 0 or args.top_k < -1 or args.top_k > 100:
        print("--top-k 取值应为 -1 或 1～100", file=sys.stderr)
        return 2

    scope = {"user_id": args.user_id, "app_id": args.app_id, "project_id": project}
    body = {**scope, "query": query, "method": args.method, "top_k": args.top_k}
    if args.min_score > 0:
        body["min_score"] = args.min_score
    try:
        resp = api(args.base_url, "/api/v2/memory/search", body)
    except RuntimeError as exc:
        print(f"检索失败（scope {args.user_id}/{args.app_id}/{project}）: {exc}", file=sys.stderr)
        return 1

    episodes = resp.get("data", {}).get("episodes") or []
    if args.json:
        print(json.dumps(resp, ensure_ascii=False, indent=2))
        return 0

    print(f"检索：{query!r}（scope {args.user_id}/{args.app_id}/{project}，{args.method}）")
    if not episodes:
        if args.min_score > 0:
            print(f"没找到相关记忆（分数低于 {args.min_score} 的已过滤；用 --min-score 0 可看全部）。")
        else:
            print("没找到相关记忆。")
        return 0

    index_state = load_index_state(args.state_dir, args.app_id, project)
    print(f"命中 {len(episodes)} 条：")
    for i, ep in enumerate(episodes, start=1):
        score = ep.get("score")
        score_text = f"{score:.3f}" if isinstance(score, (int, float)) else "—"
        source = describe_source(ep, index_state)
        summary = ep.get("summary") or ep.get("episode") or ""
        print(f"\n{i}. [分数 {score_text}] {source}")
        print(f"   id: {ep.get('id', '—')} | session: {ep.get('session_id', '—')}")
        if ep.get("subject"):
            print(f"   主题: {truncate(ep['subject'], args.max_chars)}")
        print(f"   摘要: {truncate(summary, args.max_chars)}")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
