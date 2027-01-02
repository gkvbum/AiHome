#!/usr/bin/env python3
"""项目知识库：LLM 拆文档 + 静态代码地图 + 模块 LLM 摘要，主分支变动时增量更新。

用法：
    python3 scripts/project-knowledge.py --project app init
    python3 scripts/project-knowledge.py --project app update
    python3 scripts/project-knowledge.py --project app update --check   # 有更新退出 0，无更新退出 1

设计见 docs/project-knowledge.md。只读项目仓库（git show 读指定 commit），不改仓库、不写密钥。
依赖：Python 标准库；LLM 走本机网关（ANTHROPIC_BASE_URL + ANTHROPIC_AUTH_TOKEN）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

HOME = Path.home()
AIHOME_ROOT = Path(__file__).resolve().parent.parent

EVEROS_BASE = "http://127.0.0.1:8000"
APP_ID = "aihome"
USER_ID = "owner"
STATE_DIR = HOME / ".everos" / "doc-index"
DEFAULT_MODEL = "claude-sonnet-5-6"
DEFAULT_MODULE_MODEL = "claude-haiku-5-5"
DEFAULT_WORKERS = 4
MAX_DOC_CHARS = 14000  # 单次 LLM 拆分最多送多少字，超出按行切块
SENDER_NAME = "项目知识库"
MAX_EPISODE_POLL_SECONDS = 60

ROOT_DOCS = ("README.md", "AGENTS.md", "CLAUDE.md", "PRODUCT.md", "DESIGN.md", "DEPLOY.md")
SRC_MODULE_GROUPS = ("features", "entities", "shared")
# 某些项目按 src/<组>/<名字> 分模块（如 lingdaConsole 的 pages、components）
PROJECT_MODULE_GROUPS = {"lingdaConsole": ("pages", "components"), "lingdaWorkbench": ("pages", "components")}


def module_groups(project: str) -> tuple[str, ...]:
    extra = PROJECT_MODULE_GROUPS.get(project, ())
    return SRC_MODULE_GROUPS + tuple(g for g in extra if g not in SRC_MODULE_GROUPS)
CODE_EXTS = (".ts", ".tsx", ".js", ".jsx", ".css", ".scss", ".json")


# ── 通用 ─────────────────────────────────────────────────────────────────────


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def short_hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def run_git(repo: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()[:300]}")
    return r.stdout


def detect_main_branch(repo: Path) -> str:
    """origin/HEAD 指向的远端分支；没有就依次试 origin/dev、origin/master。"""
    r = subprocess.run(
        ["git", "-C", str(repo), "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
        capture_output=True, text=True,
    )
    if r.returncode == 0 and r.stdout.strip():
        ref = r.stdout.strip()
        if "/" in ref:
            return ref.split("/", 1)[1]
    for b in ("dev", "master"):
        r = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", f"origin/{b}"],
                           capture_output=True, text=True)
        if r.returncode == 0:
            return b
    raise RuntimeError("找不到主分支（origin/HEAD、origin/dev、origin/master 都不存在）")


def tree_paths(repo: Path, sha_: str) -> list[str]:
    out = run_git(repo, "ls-tree", "-r", "--name-only", sha_)
    return [line for line in out.splitlines() if line.strip()]


def read_at(repo: Path, sha_: str, path: str) -> str:
    return run_git(repo, "show", f"{sha_}:{path}")


# ── LLM（本机网关，OpenAI 兼容） ──────────────────────────────────────────────


def llm_chat(messages: list[dict], model: str, max_tokens: int = 16000, timeout: float = 600.0) -> str:
    base = os.environ.get("ANTHROPIC_BASE_URL", "").rstrip("/")
    token = os.environ.get("ANTHROPIC_AUTH_TOKEN", "")
    if not base or not token:
        raise RuntimeError("缺少 ANTHROPIC_BASE_URL / ANTHROPIC_AUTH_TOKEN（本机网关）")
    url = base + "/v1/chat/completions"
    body = {"model": model, "messages": messages, "max_tokens": max_tokens}
    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"),
        headers={"content-type": "application/json", "Authorization": f"Bearer {token}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"LLM HTTP {exc.code}: {detail}") from exc
    return d["choices"][0]["message"]["content"]


def parse_json_array(text: str) -> list:
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-zA-Z]*\s*", "", t)
        t = re.sub(r"\s*```$", "", t)
    i, j = t.find("["), t.rfind("]")
    if i == -1 or j == -1 or j < i:
        raise ValueError(f"LLM 输出不是 JSON 数组: {t[:200]}")
    return json.loads(t[i : j + 1])


def parse_json_object(text: str) -> dict:
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-zA-Z]*\s*", "", t)
        t = re.sub(r"\s*```$", "", t)
    i, j = t.find("{"), t.rfind("}")
    if i == -1 or j == -1 or j < i:
        raise ValueError(f"LLM 输出不是 JSON 对象: {t[:200]}")
    return json.loads(t[i : j + 1])


# ── EverOS HTTP ──────────────────────────────────────────────────────────────


def everos(method: str, path: str, body: dict | None = None, timeout: float = 180.0) -> dict:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        EVEROS_BASE + path, data=data,
        headers={"Content-Type": "application/json"}, method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:400]
        raise RuntimeError(f"{method} {path} -> HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"{method} {path} -> 无法连接 {EVEROS_BASE}: {exc.reason}") from exc


def list_episodes(project_id: str) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    page = 1
    while True:
        resp = everos("POST", "/api/v2/memory/get", {
            "user_id": USER_ID, "app_id": APP_ID, "project_id": project_id,
            "memory_type": "episode", "page": page, "page_size": 100,
            "sort_by": "timestamp", "sort_order": "asc",
        })
        data = resp.get("data", {})
        eps = data.get("episodes", [])
        for ep in eps:
            grouped.setdefault(ep.get("session_id", ""), []).append(ep)
        total = data.get("total_count", 0)
        if not eps or page * 100 >= total:
            break
        page += 1
    return grouped


def delete_episodes(project_id: str, ids: list[str], note: str) -> int:
    deleted = 0
    for i in range(0, len(ids), 50):
        batch = ids[i : i + 50]
        resp = everos("POST", "/api/v2/memory/delete_by_ids", {
            "app_id": APP_ID, "project_id": project_id, "user_id": USER_ID,
            "memory_type": "episode", "memory_ids": batch,
            "reason": {"code": "outdated", "note": note},
        })
        deleted += resp.get("data", {}).get("deleted", 0) or 0
    return deleted


def find_episode_for_session(project_id: str, sid: str, timeout: float = MAX_EPISODE_POLL_SECONDS) -> str:
    deadline = time.time() + timeout
    while True:
        resp = everos("POST", "/api/v2/memory/get", {
            "user_id": USER_ID, "app_id": APP_ID, "project_id": project_id,
            "memory_type": "episode", "page": 1, "page_size": 50,
            "sort_by": "timestamp", "sort_order": "desc",
        })
        eps = [ep for ep in resp.get("data", {}).get("episodes", []) if ep.get("session_id") == sid]
        if eps:
            return eps[-1]["id"]
        if time.time() > deadline:
            raise RuntimeError(f"flush 成功但 {int(timeout)}s 内没看到 session {sid}")
        time.sleep(2)


def add_entry(project_id: str, sid: str, content: str) -> str:
    ts = int(time.time() * 1000)
    resp = everos("POST", "/api/v2/memory/add", {
        "session_id": sid, "app_id": APP_ID, "project_id": project_id,
        "messages": [{"sender_id": USER_ID, "sender_name": SENDER_NAME,
                      "role": "user", "timestamp": ts, "content": content}],
    })
    if resp.get("data", {}).get("status") not in ("accumulated", "extracted"):
        raise RuntimeError(f"add 返回异常: {json.dumps(resp, ensure_ascii=False)[:200]}")
    flush = everos("POST", "/api/v2/memory/flush",
                   {"session_id": sid, "app_id": APP_ID, "project_id": project_id})
    if flush.get("data", {}).get("status") != "extracted":
        raise RuntimeError(f"flush 未提取: {json.dumps(flush, ensure_ascii=False)[:200]}")
    return find_episode_for_session(project_id, sid)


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


# ── 文档拆分 ─────────────────────────────────────────────────────────────────


def is_doc_path(p: str) -> bool:
    if p in ROOT_DOCS:
        return True
    if p.startswith("docs/") and p.endswith(".md"):
        return True
    if p.startswith("src/") and p.endswith("/README.md"):
        return True
    if p.startswith("packages/") and p.endswith("/README.md"):
        return True
    return False


def dedupe_docs(repo: Path, docs: list[str]) -> list[str]:
    """软链接指向同一文件的文档只留一篇（如 AGENTS.md -> CLAUDE.md）。"""
    seen: set[str] = set()
    out: list[str] = []
    for p in docs:
        try:
            key = os.path.realpath(repo / p)
        except OSError:
            key = p
        if key in seen:
            continue
        seen.add(key)
        out.append(p)
    return out


def chunk_doc(text: str, limit: int = MAX_DOC_CHARS) -> list[str]:
    """整篇文档 <= limit 就一块；太长按行切块（尽量不切断代码块）。"""
    if len(text) <= limit:
        return [text]
    chunks, cur, cur_len, in_code = [], [], 0, False
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            in_code = not in_code
        if cur and cur_len + len(line) + 1 > limit and not in_code:
            chunks.append("\n".join(cur))
            cur, cur_len = [], 0
        cur.append(line)
        cur_len += len(line) + 1
    if cur:
        chunks.append("\n".join(cur))
    return chunks


SPLIT_SYSTEM = "你是项目知识库整理助手。只输出 JSON，不要解释，不要 Markdown 代码块。"


def split_prompt(project: str, source: str, text: str) -> str:
    return f"""请把下面这篇项目文档拆成若干条“知识条目”。每条聚焦一个主题；同一主题下的几条要点可以合并在一条里（statement 里用 1) 2) 分条）。
要求：
- type：rule（规则/约定）、command（命令）、step（步骤）、fact（事实/结构）、decision（决定/原因）、pitfall（坑/注意）之一
- title：简短标题（不超过 20 字）
- statement：能独立回答问题的陈述，保留原文里的命令、路径、编号、规则原文，不要编造
- scope：涉及的目录或模块（数组，如 ["src/features"]），没有就 []
- tags：2-5 个关键词
- quote：原文摘录（1-2 句）
只输出 JSON 数组：[{{"type":"...","title":"...","statement":"...","scope":[],"tags":[],"quote":"..."}}]

项目：{project}
文档：{source}
文档正文：
<<<
{text}
>>>"""


def split_doc(project: str, source: str, text: str, model: str) -> list[dict]:
    entries: list[dict] = []
    for chunk in chunk_doc(text):
        reply = llm_chat(
            [{"role": "system", "content": SPLIT_SYSTEM},
             {"role": "user", "content": split_prompt(project, source, chunk)}],
            model=model, max_tokens=16000,
        )
        try:
            items = parse_json_array(reply)
        except Exception as exc:  # noqa: BLE001
            # 常见原因：字符串里有未转义的引号或换行。让模型重发一次合法 JSON。
            print(f"  ! {source} 拆分结果解析失败，重试一次: {exc}", file=sys.stderr)
            try:
                retry = llm_chat(
                    [{"role": "system", "content": SPLIT_SYSTEM},
                     {"role": "user", "content": split_prompt(project, source, chunk)},
                     {"role": "assistant", "content": reply[:2000]},
                     {"role": "user", "content": f"上一条输出不是合法 JSON（{exc}）。请重新只输出一个合法的 JSON 数组，字符串里的双引号要转义、不能有裸换行。"}],
                    model=model, max_tokens=16000,
                )
                items = parse_json_array(retry)
            except Exception as exc2:  # noqa: BLE001
                print(f"  ! {source} 拆分结果重试仍失败: {exc2}", file=sys.stderr)
                continue
        for it in items:
            if isinstance(it, dict) and it.get("statement"):
                entries.append(it)
    return entries


def doc_entry_content(project: str, source_display: str, commit: str, e: dict, note: str = "") -> str:
    scope = ", ".join(str(x) for x in (e.get("scope") or []))
    tags = ", ".join(str(x) for x in (e.get("tags") or []))
    quote = str(e.get("quote") or "").strip()
    lines = [
        f"【项目知识】项目：{project}；类型：{e.get('type') or 'fact'}；主题：{e.get('title') or ''}；"
        f"来源：{source_display}；commit：{commit}",
        str(e.get("statement") or "").strip(),
    ]
    if scope or tags:
        lines.append(f"范围：{scope}；标签：{tags}")
    if quote:
        lines.append(f"原文：{quote}")
    if note:
        lines.append(note)
    return "\n".join(x for x in lines if x)


# ── 代码地图 / 模块摘要 ──────────────────────────────────────────────────────


def module_of(path: str, groups: tuple[str, ...] = SRC_MODULE_GROUPS) -> str | None:
    parts = path.split("/")
    if parts[0] == "src":
        if len(parts) < 3:
            return None  # src 根下的文件（main.tsx 等）不属于模块
        if parts[1] in groups:
            return "/".join(parts[:3]) if len(parts) >= 4 else None
        return "/".join(parts[:2])
    if parts[:5] == ["android", "app", "src", "main", "java"] and path.endswith((".java", ".kt")):
        # Android：每个 Java/Kotlin 包（目录）算一个模块
        return "/".join(parts[:-1]) if len(parts) >= 7 else None
    if parts[0] == "packages" and parts[2:3] == ["src"]:
        # packages/<pkg>/src/<dir>；packages/<pkg>/src/modules/<name> 单独成模块
        if parts[3:4] == ["modules"] and len(parts) >= 6:
            return "/".join(parts[:5])
        if len(parts) >= 5:
            return "/".join(parts[:4])
        return None
    return None


def list_modules(paths: list[str], groups: tuple[str, ...] = SRC_MODULE_GROUPS) -> list[str]:
    mods = set()
    for p in paths:
        if not p.endswith((".ts", ".tsx", ".js", ".jsx", ".java", ".kt")):
            continue
        if ".test." in p or ".spec." in p or p.endswith("vite-env.d.ts"):
            continue
        m = module_of(p, groups)
        if m and not m.endswith(("/test", "/mocks")):
            mods.add(m)
    return sorted(mods)


def build_code_map(project: str, sha_: str, paths: list[str], read) -> str:
    top: dict[str, int] = {}
    for p in paths:
        top.setdefault(p.split("/")[0], 0)
        top[p.split("/")[0]] += 1
    mg = module_groups(project)
    mods = list_modules(paths, mg)
    groups: dict[str, list[str]] = {}
    for m in mods:
        parts = m.split("/")
        if len(parts) == 3 and parts[1] in mg:
            groups.setdefault(parts[1], []).append(parts[2])
    lines = [f"【项目知识·代码地图】项目：{project}；commit：{sha_}"]
    lines.append("顶层：" + "；".join(f"{k}({v})" for k, v in sorted(top.items())))
    for g in mg:
        if g in groups:
            lines.append(f"src/{g}（{len(groups[g])}）：" + "、".join(sorted(groups[g])))
    other = [m for m in mods if m.count("/") == 1]
    if other:
        lines.append("src 其他模块：" + "、".join(other))
    try:
        pkg = json.loads(read("package.json"))
        scripts = pkg.get("scripts") or {}
        lines.append("package scripts：" + "；".join(f"{k}={v}" for k, v in scripts.items()))
        deps = pkg.get("dependencies") or {}
        if deps:
            lines.append("dependencies：" + "、".join(sorted(deps.keys())))
    except Exception:  # noqa: BLE001
        pass
    entries = [p for p in paths if p in ("src/main.tsx", "src/main.ts", "src/index.tsx", "index.html")
               or p.startswith("src/routes/") and p.endswith((".ts", ".tsx"))]
    if entries:
        lines.append("入口/路由：" + "、".join(entries))
    return "\n".join(lines)


EXPORT_RE = re.compile(r"export\s+(?:async\s+)?(?:function|const|class|type|interface|enum)\s+([A-Za-z_$][\w$]*)"
                       r"|public\s+(?:(?:final|abstract|static)\s+)*(?:class|interface|enum|record)\s+([A-Za-z_$][\w$]*)")


def module_summary_input(paths: list[str], module: str, read) -> str:
    files = [p for p in paths if p.startswith(module + "/")]
    readme = ""
    if f"{module}/README.md" in files:
        try:
            readme = read(f"{module}/README.md")[:8000]
        except Exception:  # noqa: BLE001
            readme = ""
    code_files = [p for p in files if p.endswith((".ts", ".tsx", ".js", ".jsx", ".java", ".kt"))]
    exports: list[str] = []
    for p in code_files[:80]:
        try:
            t = read(p)
        except Exception:  # noqa: BLE001
            continue
        for m in EXPORT_RE.finditer(t):
            exports.append(m.group(1) or m.group(2))
    seen, uniq = set(), []
    for x in exports:
        if x not in seen:
            seen.add(x)
            uniq.append(x)
    parts = [f"模块：{module}", f"文件（{len(files)}）：" + ", ".join(p[len(module) + 1:] for p in files[:80])]
    if uniq:
        parts.append("导出符号：" + ", ".join(uniq[:80]))
    if readme:
        parts.append("README：\n<<<\n" + readme + "\n>>>")
    return "\n".join(parts)


MODULE_SYSTEM = "你是项目知识库整理助手。只输出 JSON，不要解释，不要 Markdown 代码块。"


def module_prompt(project: str, module: str, info: str) -> str:
    return f"""下面是项目 {project} 的模块 {module} 的 README、文件列表和导出符号。请写模块摘要，只输出 JSON：
{{"summary":"这个模块是干什么的（不超过 120 字）","key_files":["关键文件（相对模块路径，最多 5 个）"],"how_to_change":"改这个模块时怎么做（不超过 80 字）","cautions":"注意点或依赖（不超过 80 字）"}}

{info}"""


def summarize_module(project: str, module: str, info: str, model: str) -> dict:
    """调 LLM 写模块摘要；JSON 不合法时重试一次。"""
    msgs = [{"role": "system", "content": MODULE_SYSTEM},
            {"role": "user", "content": module_prompt(project, module, info)}]
    reply = llm_chat(msgs, model=model, max_tokens=2000)
    try:
        return parse_json_object(reply)
    except Exception as exc:  # noqa: BLE001
        retry = llm_chat(msgs + [{"role": "assistant", "content": reply[:1500]},
                                 {"role": "user", "content": f"上一条输出不是合法 JSON（{exc}）。请重新只输出一个合法的 JSON 对象，字符串里的双引号要转义、不能有裸换行。"}],
                         model=model, max_tokens=2000)
        return parse_json_object(retry)


def module_entry_content(project: str, module: str, commit: str, d: dict) -> str:
    lines = [f"【项目知识·模块】项目：{project}；模块：{module}；commit：{commit}",
             str(d.get("summary") or "").strip()]
    kf = d.get("key_files") or []
    if kf:
        lines.append("关键文件：" + "、".join(str(x) for x in kf))
    if d.get("how_to_change"):
        lines.append("怎么改：" + str(d["how_to_change"]).strip())
    if d.get("cautions"):
        lines.append("注意：" + str(d["cautions"]).strip())
    return "\n".join(x for x in lines if x)


# ── 写入（并发） ─────────────────────────────────────────────────────────────


class Writer:
    """把 (session_id, content, meta) 并发写进 EverOS，逐条更新 state。"""

    def __init__(self, state: dict, state_path: Path, project_id: str, workers: int, dry_run: bool):
        self.state = state
        self.state_path = state_path
        self.project_id = project_id
        self.workers = max(1, workers)
        self.dry_run = dry_run
        self.lock = threading.Lock()
        self.failed = 0
        self.done = 0

    def _record(self, sid: str, meta: dict, episode_id: str | None, err: str | None) -> None:
        with self.lock:
            self.done += 1
            if err is None:
                entry = dict(meta)
                entry["episode_id"] = episode_id
                entry["indexed_at"] = now_iso()
                self.state.setdefault("entries", {})[sid] = entry
                print(f"  [{self.done}] {sid} → {episode_id}  ({meta.get('section', '')})", flush=True)
            else:
                self.failed += 1
                print(f"  ! [{self.done}] {sid} 失败: {err}", file=sys.stderr, flush=True)
            self.state["updated_at"] = now_iso()
            save_state(self.state_path, self.state)

    def write_all(self, items: list[tuple[str, str, dict]]) -> None:
        if self.dry_run:
            for sid, _, meta in items:
                print(f"  [dry-run] {sid} {meta.get('section', '')}")
            return

        def work(item):
            sid, content, meta = item
            try:
                return item, add_entry(self.project_id, sid, content), None
            except Exception as exc:  # noqa: BLE001
                return item, None, str(exc)

        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            for fut in as_completed([pool.submit(work, it) for it in items]):
                (sid, _, meta), ep, err = fut.result()
                self._record(sid, meta, ep, err)


def remove_entries(state: dict, state_path: Path, project_id: str, sids: list[str], note: str) -> None:
    entries = state.get("entries", {})
    ids = [entries[s].get("episode_id") for s in sids if s in entries and entries[s].get("episode_id")]
    if ids:
        n = delete_episodes(project_id, ids, note)
        print(f"  删除 {len(ids)} 个旧 episode（{n} 个成功）")
    for s in sids:
        entries.pop(s, None)
    state["updated_at"] = now_iso()
    save_state(state_path, state)


# ── 命令 ─────────────────────────────────────────────────────────────────────


def cmd_init(args) -> int:
    repo = Path(args.repo).resolve()
    project = args.project
    project_id = args.project_id or project
    state_path = args.state_dir / f"{APP_ID}-{project_id}.json"
    state = load_state(state_path)

    branch = detect_main_branch(repo)
    sha_ = run_git(repo, "rev-parse", f"origin/{branch}").strip() or run_git(repo, "rev-parse", "HEAD").strip()
    paths = tree_paths(repo, sha_)
    docs = dedupe_docs(repo, [p for p in paths if is_doc_path(p)])
    card = AIHOME_ROOT / "projects" / f"{project}.md"
    has_card = card.is_file()
    modules = list_modules(paths, module_groups(project))
    print(f"项目 {project}：分支 {branch} @ {sha_[:7]}；文档 {len(docs)} 篇（项目卡 {'有' if has_card else '无'}），模块 {len(modules)} 个")
    if args.dry_run:
        print("文档：", docs)
        print("模块：", modules)
        return 0

    def read(p: str) -> str:
        return read_at(repo, sha_, p)

    # 1) 删掉旧的文档索引（<project>-docs-*）和旧的 kb 条目
    old = [s for s in list(state.get("entries", {})) if s.startswith(f"{project}-docs-") or s.startswith(f"{project}-kb-")]
    if old:
        print(f"清理旧条目 {len(old)} 个…")
        remove_entries(state, state_path, project_id, old, "项目知识库重建")
    # EverOS 里还有但 state 里没有的旧 docs 条目
    grouped = list_episodes(project_id)
    orphan_ids = [ep["id"] for sid, eps in grouped.items() if sid.startswith(f"{project}-docs-") for ep in eps]
    if orphan_ids:
        n = delete_episodes(project_id, orphan_ids, "项目知识库重建")
        print(f"  删除 EverOS 里遗留的旧文档索引 {len(orphan_ids)} 个（{n} 个成功）")

    writer = Writer(state, state_path, project_id, args.workers, args.dry_run)

    # 2) 文档：LLM 整篇拆
    print("拆分文档（LLM）…")
    doc_items: list[tuple[str, str, dict]] = []
    for d in docs:
        try:
            text = read(d)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! 读不了 {d}: {exc}", file=sys.stderr)
            continue
        note = "注意：该文档属于历史归档，不作为当前规范。" if "归档" in Path(d).parts else ""
        try:
            entries = split_doc(project, d, text, args.model)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! 拆分 {d} 失败: {exc}", file=sys.stderr)
            continue
        print(f"  {d}: {len(entries)} 条")
        for e in entries:
            title = str(e.get("title") or "").strip()
            sid = f"{project}-kb-doc-{short_hash(d + '|' + title)}"
            content = doc_entry_content(project, d, sha_[:7], e, note)
            doc_items.append((sid, content, {"kind": "doc", "source": d, "source_display": d,
                                              "section": title or "文档知识", "sha256": sha(content), "commit": sha_[:7]}))
    if has_card:
        text = card.read_text(encoding="utf-8")
        try:
            entries = split_doc(project, f"projects/{project}.md", text, args.model)
            print(f"  项目卡: {len(entries)} 条")
            for e in entries:
                title = str(e.get("title") or "").strip()
                sid = f"{project}-kb-doc-{short_hash('card|' + title)}"
                content = doc_entry_content(project, f"projects/{project}.md（AiHome 仓库）", sha_[:7], e)
                doc_items.append((sid, content, {"kind": "doc", "source": f"projects/{project}.md",
                                                  "source_display": str(card), "section": title or "项目卡",
                                                  "sha256": sha(content), "commit": sha_[:7]}))
        except Exception as exc:  # noqa: BLE001
            print(f"  ! 拆分项目卡失败: {exc}", file=sys.stderr)
    writer.write_all(doc_items)

    # 3) 代码地图（静态）
    code_map = build_code_map(project, sha_[:7], paths, read)
    writer.write_all([(f"{project}-kb-code-map", code_map,
                       {"kind": "code_map", "source": "（代码地图）", "source_display": "（代码地图）",
                        "section": "代码地图", "sha256": sha(code_map), "commit": sha_[:7]})])

    # 4) 模块摘要（LLM）
    print(f"模块摘要（{len(modules)} 个模块）…")
    mod_items: list[tuple[str, str, dict]] = []
    for m in modules:
        info = module_summary_input(paths, m, read)
        try:
            d = summarize_module(project, m, info, args.module_model)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! 模块 {m} 摘要失败: {exc}", file=sys.stderr)
            continue
        sid = f"{project}-kb-mod-{short_hash(m)}"
        content = module_entry_content(project, m, sha_[:7], d)
        mod_items.append((sid, content, {"kind": "module", "source": m, "source_display": m,
                                          "section": "模块摘要", "sha256": sha(content), "commit": sha_[:7]}))
    writer.write_all(mod_items)

    state.update({"project": project, "repo": str(repo), "app_id": APP_ID, "project_id": project_id,
                  "user_id": USER_ID, "branch": branch, "last_commit": sha_, "updated_at": now_iso()})
    save_state(state_path, state)
    print(f"完成：state {state_path}；失败 {writer.failed} 条")
    return 1 if writer.failed else 0


def cmd_update(args) -> int:
    repo = Path(args.repo).resolve()
    project = args.project
    project_id = args.project_id or project
    state_path = args.state_dir / f"{APP_ID}-{project_id}.json"
    state = load_state(state_path)
    last = state.get("last_commit")
    if not last:
        print("状态里没有 last_commit，先跑 init", file=sys.stderr)
        return 2
    branch = state.get("branch") or detect_main_branch(repo)
    # 拉最新远端引用（失败不致命，用本地已有的 origin/<branch>）
    r = subprocess.run(["git", "-C", str(repo), "fetch", "--quiet", "origin", branch],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(f"warn: git fetch 失败（用本地 origin/{branch}）: {r.stderr.strip()[:200]}", file=sys.stderr)
    new = run_git(repo, "rev-parse", f"origin/{branch}").strip()
    if new == last:
        if args.check:
            return 1
        print(f"无更新（{branch} @ {last[:7]}）")
        return 0
    changed = [p for p in run_git(repo, "diff", "--name-only", f"{last}..{new}").splitlines() if p.strip()]
    print(f"主分支 {branch} 有更新：{last[:7]} → {new[:7]}，{len(changed)} 个文件变化")
    if args.check:
        return 0
    if args.dry_run:
        print("\n".join(changed[:100]))
        return 0

    paths = tree_paths(repo, new)

    def read(p: str) -> str:
        return read_at(repo, new, p)

    entries = state.get("entries", {})
    writer = Writer(state, state_path, project_id, args.workers, args.dry_run)

    # 文档：变了的重拆；删了的清掉
    docs = dedupe_docs(repo, [p for p in paths if is_doc_path(p)])
    changed_docs = [p for p in changed if p in docs]
    removed_docs = [p for p in changed if not p in docs and any(
        entries.get(s, {}).get("source") == p and entries.get(s, {}).get("kind") == "doc" for s in entries)]
    for p in removed_docs:
        sids = [s for s in entries if entries[s].get("source") == p and entries[s].get("kind") == "doc"]
        remove_entries(state, state_path, project_id, sids, "文档已删除")
    for d in changed_docs:
        sids = [s for s in entries if entries[s].get("source") == d and entries[s].get("kind") == "doc"]
        remove_entries(state, state_path, project_id, sids, "文档已更新")
        try:
            text = read(d)
            items = split_doc(project, d, text, args.model)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! 拆分 {d} 失败: {exc}", file=sys.stderr)
            continue
        note = "注意：该文档属于历史归档，不作为当前规范。" if "归档" in Path(d).parts else ""
        batch = []
        for e in items:
            title = str(e.get("title") or "").strip()
            sid = f"{project}-kb-doc-{short_hash(d + '|' + title)}"
            content = doc_entry_content(project, d, new[:7], e, note)
            batch.append((sid, content, {"kind": "doc", "source": d, "source_display": d,
                                          "section": title or "文档知识", "sha256": sha(content), "commit": new[:7]}))
        print(f"  重拆 {d}: {len(batch)} 条")
        writer.write_all(batch)

    # 代码：受影响的模块重写摘要；代码地图重写
    code_changed = [p for p in changed if not is_doc_path(p)]
    if code_changed:
        mg = module_groups(project)
        mods = sorted({m for m in (module_of(p, mg) for p in code_changed) if m})
        print(f"  代码变化 → 模块 {mods}")
        code_map = build_code_map(project, new[:7], paths, read)
        writer.write_all([(f"{project}-kb-code-map", code_map,
                           {"kind": "code_map", "source": "（代码地图）", "source_display": "（代码地图）",
                            "section": "代码地图", "sha256": sha(code_map), "commit": new[:7]})])
        for m in mods:
            info = module_summary_input(paths, m, read)
            try:
                d = summarize_module(project, m, info, args.module_model)
            except Exception as exc:  # noqa: BLE001
                print(f"  ! 模块 {m} 摘要失败: {exc}", file=sys.stderr)
                continue
            sid = f"{project}-kb-mod-{short_hash(m)}"
            content = module_entry_content(project, m, new[:7], d)
            writer.write_all([(sid, content, {"kind": "module", "source": m, "source_display": m,
                                               "section": "模块摘要", "sha256": sha(content), "commit": new[:7]})])

    state["last_commit"] = new
    state["updated_at"] = now_iso()
    save_state(state_path, state)
    print(f"完成：{branch} @ {new[:7]}；失败 {writer.failed} 条")
    return 1 if writer.failed else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="项目知识库：init / update")
    ap.add_argument("cmd", choices=["init", "update"], help="init=初始化，update=主分支增量更新")
    ap.add_argument("--project", required=True)
    ap.add_argument("--repo", default=None, help="项目仓库路径（默认 /Users/kvbu/workspace/<project>）")
    ap.add_argument("--project-id", default=None, help="EverOS project_id（默认 = --project）")
    ap.add_argument("--state-dir", type=Path, default=STATE_DIR)
    ap.add_argument("--model", default=DEFAULT_MODEL, help="拆分文档用的模型")
    ap.add_argument("--module-model", default=DEFAULT_MODULE_MODEL, help="模块摘要用的模型")
    ap.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true", help="只检查是否有更新（update 用）：有更新退出 0，无更新退出 1")
    args = ap.parse_args(argv)
    args.repo = args.repo or str(HOME / "workspace" / args.project)
    if args.cmd == "init":
        return cmd_init(args)
    return cmd_update(args)


if __name__ == "__main__":
    sys.exit(main())
