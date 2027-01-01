#!/usr/bin/env python3
"""把项目的 Markdown 文档索引进 EverOS 记忆，供 AiHome / worker 检索。

用法（在 AiHome 仓库根目录或任意目录）：

    python3 scripts/index-project-docs.py --project app --repo /Users/kvbu/workspace/app --project-id app

做什么：
  1. 收集文档：仓库根的 README.md / AGENTS.md / DEPLOY.md、docs/**/*.md、src/*/README.md，
     外加 AiHome 仓库 projects/<project>.md（项目卡，存在就带上）。
  2. 按「## 」二级标题切章节，章节过长（默认 3000 字）再分段；去掉链接 / 图片语法，保留正文要点。
  3. 每个分段作为一条记忆写进 EverOS（scope：user_id / app_id / project_id），
     内容是「项目文档索引」条目：来源路径 + 章节 + 要点，不是整篇复制原文。
  4. 可重复跑：脚本在 state 文件里记每个分段的来源、内容 sha256 和 EverOS 里的 episode id。
     内容没变且 episode 还在 → 跳过；内容变了 → 删旧 episode 再写新的；文档删了 → 删对应 episode。
     只动 session_id 以 `<project>-docs-` 开头的条目，不碰同 scope 下的其他记忆。

EverOS 写入方式（本机 127.0.0.1:8000，见 everos 的 /api/v2/memory/add + /flush）：
  - 每个分段用独立 session_id，add 后立即 flush，同步提取成一条 episode；
  - 验证 episode 是否落库用 /api/v2/memory/get 按 session_id 匹配。
脚本不存任何密钥。

依赖：只用 Python 标准库。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_BASE_URL = "http://127.0.0.1:8000"
DEFAULT_APP_ID = "aihome"
DEFAULT_USER_ID = "owner"
DEFAULT_MAX_CHARS = 3000
DEFAULT_STATE_DIR = Path.home() / ".everos" / "doc-index"
DEFAULT_WORKERS = 4  # 并发提取数（EverOS memorize.async_queue.max_concurrency 也是 4）
# 仓库根下直接索引的文件；CLAUDE.md 只是指向 AGENTS.md 的引用，不收
ROOT_DOCS = ("README.md", "AGENTS.md", "DEPLOY.md")
SENDER_NAME = "项目文档索引"
ENTRY_PREFIX = "【项目文档索引】"
MAX_EPISODE_POLL_SECONDS = 30


# ── HTTP ────────────────────────────────────────────────────────────────────


def api(base_url: str, method: str, path: str, body: dict | None = None, timeout: float = 180.0):
    """调用 EverOS HTTP API，返回解析后的 JSON；HTTP 错误抛 RuntimeError。"""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        base_url.rstrip("/") + path,
        data=data,
        headers={"Content-Type": "application/json"},
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:400]
        raise RuntimeError(f"{method} {path} -> HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"{method} {path} -> 无法连接 {base_url}: {exc.reason}") from exc


# ── 文档收集与切分 ───────────────────────────────────────────────────────────


def discover_docs(repo: Path, card: Path | None) -> list[Path]:
    docs: list[Path] = []
    for name in ROOT_DOCS:
        p = repo / name
        if p.is_file():
            docs.append(p)
    docs_dir = repo / "docs"
    if docs_dir.is_dir():
        docs.extend(sorted(p for p in docs_dir.rglob("*.md") if p.is_file()))
    src_dir = repo / "src"
    if src_dir.is_dir():
        docs.extend(sorted(p for p in src_dir.glob("*/README.md") if p.is_file()))
    if card is not None and card.is_file():
        docs.append(card)
    # 去重并保持顺序
    seen: set[Path] = set()
    uniq = []
    for p in docs:
        rp = p.resolve()
        if rp not in seen:
            seen.add(rp)
            uniq.append(p)
    return uniq


def split_h2(text: str) -> list[tuple[str, str]]:
    """按二级标题（## ）切章节，返回 [(章节标题, 正文)]；第一个章节标题为「（开头）」。"""
    lines = text.replace("\r\n", "\n").split("\n")
    # 去掉 YAML front matter
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                lines = lines[i + 1 :]
                break
    sections: list[tuple[str, list[str]]] = []
    title = "（开头）"
    buf: list[str] = []
    for line in lines:
        if line.startswith("## ") and not line.startswith("###"):
            if any(l.strip() for l in buf) or title != "（开头）":
                sections.append((title, buf))
            title = line[3:].strip()
            buf = []
        else:
            buf.append(line)
    if any(l.strip() for l in buf) or title != "（开头）":
        sections.append((title, buf))
    # 丢弃只有标题没有正文的章节
    return [(t, "\n".join(b)) for t, b in sections if "\n".join(b).strip()]


def condense(body: str) -> str:
    """把 Markdown 正文压成纯文本要点：去链接 / 图片 / 强调符 / 表格分隔线，保留代码块内容。"""
    out: list[str] = []
    in_code = False
    for raw in body.split("\n"):
        line = raw.rstrip()
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if not in_code:
            line = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", line)
            line = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", line)
            line = line.replace("**", "").replace("`", "")
            # 表格分隔行 |---|---|
            if re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", line) and "-" in line:
                continue
            # 压缩表格行内的多余空格
            if stripped.startswith("|"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                line = " | ".join(c for c in cells if c)
        out.append(line.strip())
    return "\n".join(x for x in out if x)


def chunk_text(text: str, max_chars: int) -> list[str]:
    """按行把长文本切成不超过 max_chars 的分段。"""
    chunks: list[str] = []
    cur: list[str] = []
    cur_len = 0
    for line in text.split("\n"):
        while len(line) > max_chars:
            if cur:
                chunks.append("\n".join(cur))
                cur, cur_len = [], 0
            chunks.append(line[:max_chars])
            line = line[max_chars:]
        add = len(line) + (1 if cur else 0)
        if cur and cur_len + add > max_chars:
            chunks.append("\n".join(cur))
            cur, cur_len = [line], len(line)
        else:
            cur.append(line)
            cur_len += add
    if cur:
        chunks.append("\n".join(cur))
    return [c.strip() for c in chunks if c.strip()]


def session_id_for(project_slug: str, source: str, section: str, part: int, total: int) -> str:
    key = f"{source}#{section}#{part}/{total}"
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:10]
    return f"{project_slug}-docs-{digest}"


def build_entries(docs: list[Path], repo: Path, project: str, max_chars: int, card: Path | None = None) -> list[dict]:
    """把文档转成待索引条目列表。每条含 session_id / source / section / part / content / sha256。

    项目卡（projects/<project>.md）整张作为一条（过长才分段），方便一次检索到整张卡；
    其余文档按章节分段。
    """
    slug = re.sub(r"[^a-zA-Z0-9_-]", "-", project) or "project"
    card_resolved = card.resolve() if card is not None else None
    entries: list[dict] = []
    for doc in docs:
        try:
            text = doc.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            print(f"  ! 读不了 {doc}: {exc}", file=sys.stderr)
            continue
        try:
            source = str(doc.resolve().relative_to(repo.resolve()))
            # 相对仓库的路径；项目卡在 AiHome 仓库，写成绝对路径
            source_display = str(doc.resolve())
        except ValueError:
            source = str(doc.resolve())
            source_display = source
        note = ""
        if "归档" in Path(source).parts:
            note = "注意：该文档属于历史归档，不作为当前规范。"
        is_card = card_resolved is not None and doc.resolve() == card_resolved
        if is_card:
            sections = [("项目卡（整张）", text)]
            section_max = max(max_chars, 8000)
        else:
            sections = split_h2(text)
            section_max = max_chars
        for title, body in sections:
            condensed = condense(body)
            if not condensed:
                continue
            parts = chunk_text(condensed, section_max)
            for idx, part_text in enumerate(parts, start=1):
                sid = session_id_for(slug, source, title, idx, len(parts))
                part_note = f"，分段 {idx}/{len(parts)}" if len(parts) > 1 else ""
                content = (
                    f"{ENTRY_PREFIX}项目：{project}；来源：{source_display}；章节：{title}{part_note}。"
                    "这是项目文档的检索索引条目，不是对话。"
                    + (note if note else "")
                    + f"\n{part_text}"
                )
                entries.append(
                    {
                        "session_id": sid,
                        "source": source,
                        "source_display": source_display,
                        "section": title,
                        "part": f"{idx}/{len(parts)}",
                        "content": content,
                        "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
                    }
                )
    return entries


# ── EverOS 读写 ──────────────────────────────────────────────────────────────


def list_episodes(base_url: str, app_id: str, project_id: str, user_id: str) -> dict[str, list[dict]]:
    """列出 scope 下全部 episode，按 session_id 分组。"""
    grouped: dict[str, list[dict]] = {}
    page = 1
    while True:
        resp = api(
            base_url,
            "POST",
            "/api/v2/memory/get",
            {
                "user_id": user_id,
                "app_id": app_id,
                "project_id": project_id,
                "memory_type": "episode",
                "page": page,
                "page_size": 100,
                "sort_by": "timestamp",
                "sort_order": "asc",
            },
        )
        data = resp.get("data", {})
        eps = data.get("episodes", [])
        for ep in eps:
            grouped.setdefault(ep.get("session_id", ""), []).append(ep)
        total = data.get("total_count", 0)
        if not eps or page * 100 >= total:
            break
        page += 1
    return grouped


def delete_episodes(base_url: str, app_id: str, project_id: str, user_id: str, ids: list[str]) -> int:
    deleted = 0
    for i in range(0, len(ids), 50):
        batch = ids[i : i + 50]
        resp = api(
            base_url,
            "POST",
            "/api/v2/memory/delete_by_ids",
            {
                "app_id": app_id,
                "project_id": project_id,
                "user_id": user_id,
                "memory_type": "episode",
                "memory_ids": batch,
                "reason": {"code": "outdated", "note": "项目文档索引更新"},
            },
        )
        deleted += resp.get("data", {}).get("deleted", 0) or 0
    return deleted


def find_episode_for_session(
    base_url: str, app_id: str, project_id: str, user_id: str, sid: str, timeout: float = MAX_EPISODE_POLL_SECONDS
) -> str:
    """轮询 memory/get，直到按 session_id 能看到 episode，返回最新一个的 id。"""
    deadline = time.time() + timeout
    while True:
        # 先看最新的一页（新提取的条目排在最前），没有再翻全量
        resp = api(
            base_url,
            "POST",
            "/api/v2/memory/get",
            {
                "user_id": user_id,
                "app_id": app_id,
                "project_id": project_id,
                "memory_type": "episode",
                "page": 1,
                "page_size": 50,
                "sort_by": "timestamp",
                "sort_order": "desc",
            },
        )
        eps = [ep for ep in resp.get("data", {}).get("episodes", []) if ep.get("session_id") == sid]
        if not eps:
            eps = list_episodes(base_url, app_id, project_id, user_id).get(sid, [])
        if eps:
            return eps[-1]["id"]
        if time.time() > deadline:
            raise RuntimeError(f"flush 成功但 {int(timeout)}s 内没在 memory/get 里看到 session {sid}")
        time.sleep(2)


def add_entry(base_url: str, app_id: str, project_id: str, user_id: str, entry: dict) -> str:
    """写入一条并 flush，返回 episode id；失败抛 RuntimeError。"""
    sid = entry["session_id"]
    ts = int(time.time() * 1000)
    resp = api(
        base_url,
        "POST",
        "/api/v2/memory/add",
        {
            "session_id": sid,
            "app_id": app_id,
            "project_id": project_id,
            "messages": [
                {
                    "sender_id": user_id,
                    "sender_name": SENDER_NAME,
                    "role": "user",
                    "timestamp": ts,
                    "content": entry["content"],
                }
            ],
        },
    )
    if resp.get("data", {}).get("status") not in ("accumulated", "extracted"):
        raise RuntimeError(f"add 返回异常: {json.dumps(resp, ensure_ascii=False)[:300]}")
    flush = api(
        base_url,
        "POST",
        "/api/v2/memory/flush",
        {"session_id": sid, "app_id": app_id, "project_id": project_id},
    )
    if flush.get("data", {}).get("status") != "extracted":
        raise RuntimeError(f"flush 未提取: {json.dumps(flush, ensure_ascii=False)[:300]}")
    # 提取是异步落索引的，轮询 memory/get 直到按 session_id 能看到 episode
    return find_episode_for_session(base_url, app_id, project_id, user_id, sid)


# ── 状态文件 ─────────────────────────────────────────────────────────────────


def load_state(path: Path) -> dict:
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    return {"entries": {}}


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ── 主流程 ───────────────────────────────────────────────────────────────────


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="把项目 Markdown 文档索引进 EverOS 记忆（可重复跑）")
    parser.add_argument("--project", required=True, help="项目名（如 app），用于 session 前缀和条目说明")
    parser.add_argument("--repo", required=True, type=Path, help="项目仓库路径（只读，不会改它）")
    parser.add_argument("--project-id", required=True, help="EverOS project_id（约定为仓库名，如 app）")
    parser.add_argument("--app-id", default=DEFAULT_APP_ID, help=f"EverOS app_id（默认 {DEFAULT_APP_ID}）")
    parser.add_argument("--user-id", default=DEFAULT_USER_ID, help=f"EverOS user_id（默认 {DEFAULT_USER_ID}）")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help=f"EverOS 地址（默认 {DEFAULT_BASE_URL}）")
    parser.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS, help=f"每个分段最多多少字（默认 {DEFAULT_MAX_CHARS}）")
    parser.add_argument("--state-dir", type=Path, default=DEFAULT_STATE_DIR, help=f"状态目录（默认 {DEFAULT_STATE_DIR}）")
    parser.add_argument("--card", type=Path, default=None, help="项目卡路径（默认 AiHome 仓库 projects/<project>.md）")
    parser.add_argument("--no-card", action="store_true", help="不索引项目卡")
    parser.add_argument("--dry-run", action="store_true", help="只列出会新增 / 更新 / 删除哪些条目，不写 EverOS")
    parser.add_argument("--force", action="store_true", help="忽略 sha，全部重新提取")
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS, help=f"并发提取数（默认 {DEFAULT_WORKERS}）")
    args = parser.parse_args(argv)

    repo: Path = args.repo.resolve()
    if not repo.is_dir():
        print(f"仓库不存在: {repo}", file=sys.stderr)
        return 2
    aihome_root = Path(__file__).resolve().parent.parent
    card = args.card if args.card is not None else aihome_root / "projects" / f"{args.project}.md"
    if args.no_card:
        card = None

    slug = re.sub(r"[^a-zA-Z0-9_-]", "-", args.project) or "project"
    prefix = f"{slug}-docs-"
    state_path = args.state_dir / f"{args.app_id}-{args.project_id}.json"

    docs = discover_docs(repo, card)
    entries = build_entries(docs, repo, args.project, args.max_chars, card=card)
    print(f"项目 {args.project}：{len(docs)} 个文档 → {len(entries)} 条索引条目（scope {args.user_id}/{args.app_id}/{args.project_id}）")
    print(f"文档：")
    for d in docs:
        print(f"  - {d}")

    state = load_state(state_path)
    known: dict = state.get("entries", {})

    # 现有 episode（按 session_id 分组）
    grouped = list_episodes(args.base_url, args.app_id, args.project_id, args.user_id)
    existing_sessions = {sid: eps for sid, eps in grouped.items() if sid.startswith(prefix)}

    desired_ids = {e["session_id"] for e in entries}
    to_add: list[dict] = []
    to_delete: dict[str, list[str]] = {}  # session_id -> episode ids
    skipped = 0

    for e in entries:
        sid = e["session_id"]
        prev = known.get(sid)
        eps = existing_sessions.get(sid, [])
        ep_ids = [ep["id"] for ep in eps]
        unchanged = (
            not args.force
            and prev is not None
            and prev.get("sha256") == e["sha256"]
            and len(ep_ids) == 1
            and ep_ids[0] == prev.get("episode_id")
        )
        if unchanged:
            skipped += 1
            continue
        if ep_ids:
            to_delete[sid] = ep_ids
        to_add.append(e)

    # 文档里已经没有的旧 session（文档被删 / 改名 / 分段数变少）
    for sid, eps in existing_sessions.items():
        if sid not in desired_ids:
            to_delete[sid] = [ep["id"] for ep in eps]

    # 状态里有、EverOS 里已没有的旧记录直接清掉
    stale_state = [sid for sid in known if sid not in desired_ids and sid not in existing_sessions]
    for sid in stale_state:
        known.pop(sid, None)

    print(
        f"计划：新增/更新 {len(to_add)} 条，删除旧 episode {sum(len(v) for v in to_delete.values())} 个，"
        f"跳过 {skipped} 条"
    )
    if args.dry_run:
        for e in to_add:
            tag = "更新" if e["session_id"] in existing_sessions else "新增"
            print(f"  [{tag}] {e['session_id']} {e['source']} › {e['section']} ({e['part']}) {len(e['content'])} 字")
        for sid, ids in to_delete.items():
            if sid not in desired_ids:
                print(f"  [删除] {sid} ({len(ids)} 个 episode，文档已不在)")
        return 0

    failed = 0
    # 先删：内容变了的旧 episode + 已移除文档的 episode
    for sid, ids in to_delete.items():
        try:
            n = delete_episodes(args.base_url, args.app_id, args.project_id, args.user_id, ids)
            print(f"  [删除] {sid}：{n} 个", flush=True)
        except RuntimeError as exc:
            failed += 1
            print(f"  ! 删除 {sid} 失败: {exc}", file=sys.stderr, flush=True)

    lock = threading.Lock()
    done = 0

    def record(entry: dict, episode_id: str | None, error: str | None) -> None:
        nonlocal done
        with lock:
            done += 1
            tag = "更新" if entry["session_id"] in existing_sessions else "新增"
            if error is None:
                known[entry["session_id"]] = {
                    "source": entry["source"],
                    "source_display": entry["source_display"],
                    "section": entry["section"],
                    "part": entry["part"],
                    "sha256": entry["sha256"],
                    "episode_id": episode_id,
                    "indexed_at": now_iso(),
                }
                print(
                    f"  [{tag} {done}/{len(to_add)}] {entry['session_id']} {entry['source']} › "
                    f"{entry['section']} ({entry['part']}) → {episode_id}",
                    flush=True,
                )
            else:
                print(f"  ! [{done}/{len(to_add)}] {entry['session_id']} 失败: {error}", file=sys.stderr, flush=True)
            # 每完成一条都落盘，中途失败重跑不会重复写已成功的
            state.update(
                {
                    "project": args.project,
                    "repo": str(repo),
                    "app_id": args.app_id,
                    "project_id": args.project_id,
                    "user_id": args.user_id,
                    "updated_at": now_iso(),
                    "entries": known,
                }
            )
            save_state(state_path, state)

    def work(entry: dict) -> tuple[dict, str | None, str | None]:
        try:
            return entry, add_entry(args.base_url, args.app_id, args.project_id, args.user_id, entry), None
        except Exception as exc:  # noqa: BLE001 - 单条失败不影响其它条目
            return entry, None, str(exc)

    if to_add:
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
            futures = [pool.submit(work, e) for e in to_add]
            for fut in as_completed(futures):
                entry, ep_id, err = fut.result()
                if err is not None:
                    failed += 1
                record(entry, ep_id, err)

    # 最终核对
    final_grouped = list_episodes(args.base_url, args.app_id, args.project_id, args.user_id)
    final_sessions = [sid for sid in final_grouped if sid.startswith(prefix)]
    print(
        f"完成：EverOS 中本项目索引条目 {len(final_sessions)} 条；本次新增/更新 {len(to_add) - failed}，"
        f"跳过 {skipped}，失败 {failed}；state：{state_path}"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
