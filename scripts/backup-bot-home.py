#!/usr/bin/env python3
"""把 AiHome bot 的本机记录和 EverOS 记忆数据备份进 AiHome 仓库（或从仓库恢复）。

用法：
    python3 scripts/backup-bot-home.py            # 备份：本机 → 仓库
    python3 scripts/backup-bot-home.py --restore  # 恢复：仓库 → 本机
    python3 scripts/backup-bot-home.py --dry-run  # 只打印会同步哪些文件

备份内容：
  bot home → 仓库 bot/aihome/
      MEMORY.md, SOUL.md, gateway.json, .orca/bot-tools.json,
      memory/**, skills/**
      （不备份 Orca 自管的 bot.json, AGENTS.md, CLAUDE.md, .agents, .claude）
  EverOS 记忆数据 → 仓库 bot/everos/
      ~/.everos/aihome/**（episodes、user.md、atomic_facts、input_log）
      ~/.everos/doc-index/**（项目文档索引状态）
      （不备份 ~/.everos/everos.toml、ome.toml、.index、日志——配置含密钥，索引可重建）

已确认这些数据里不含网关 token。
"""

import argparse
import os
import shutil
import sys

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO_BOT = os.path.normpath(os.path.join(HERE, "..", "bot"))

BOT_NAMES = ["aihome", "lingdabot", "lingdaconsolebot", "lingdaworkbenchbot", "ddapkbot"]  # 每个 bot home → 仓库 bot/<name>/（新增项目 bot 时加进来）
EVEROS_SRC = os.path.join(HOME, ".everos")
EVEROS_DST = os.path.join(REPO_BOT, "everos")
EVEROS_DIRS = ["aihome", "doc-index"]

BOT_FILES = ["MEMORY.md", "SOUL.md", "gateway.json", ".orca/bot-tools.json"]
BOT_DIRS = ["memory", "skills"]


def collect_bot(root):
    """{relpath: abspath} for whitelisted bot-home files under root."""
    out = {}
    for f in BOT_FILES:
        p = os.path.join(root, f)
        if os.path.isfile(p):
            out[f] = p
    for d in BOT_DIRS:
        base = os.path.join(root, d)
        if not os.path.isdir(base):
            continue
        for dirpath, _dirnames, filenames in os.walk(base):
            for fn in filenames:
                p = os.path.join(dirpath, fn)
                out[os.path.relpath(p, root)] = p
    return out


def collect_everos(root):
    """{relpath: abspath} for EverOS memory data under root."""
    out = {}
    for d in EVEROS_DIRS:
        base = os.path.join(root, d)
        if not os.path.isdir(base):
            continue
        for dirpath, _dirnames, filenames in os.walk(base):
            for fn in filenames:
                p = os.path.join(dirpath, fn)
                out[os.path.relpath(p, root)] = p
    return out


def collect(root, kind):
    return collect_bot(root) if kind == "bot" else collect_everos(root)


def sync(src_root, dst_root, kind, dry):
    src = collect(src_root, kind)
    dst = collect(dst_root, kind)
    changed = []
    for rel, p in sorted(src.items()):
        target = os.path.join(dst_root, rel)
        if os.path.exists(target) and os.path.getsize(target) == os.path.getsize(p):
            with open(target, "rb") as a, open(p, "rb") as b:
                if a.read() == b.read():
                    continue
        changed.append(("update", rel))
        if not dry:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy2(p, target)
    for rel in sorted(dst):
        if rel not in src:
            changed.append(("delete", rel))
            if not dry:
                os.remove(os.path.join(dst_root, rel))
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--restore", action="store_true", help="仓库 → 本机")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    jobs = [(f"bot:{name}", os.path.join(HOME, ".orca", "bots", name), os.path.join(REPO_BOT, name), "bot")
            for name in BOT_NAMES]
    jobs.append(("everos", EVEROS_SRC, EVEROS_DST, "everos"))
    total = 0
    for kind, local_root, repo_root, collect_kind in jobs:
        src_root, dst_root = (repo_root, local_root) if args.restore else (local_root, repo_root)
        if not os.path.isdir(src_root):
            print(f"[{kind}] 源目录不存在，跳过: {src_root}")
            continue
        os.makedirs(dst_root, exist_ok=True)
        changed = sync(src_root, dst_root, collect_kind, args.dry_run)
        if not changed:
            print(f"[{kind}] 没有变化")
            continue
        for action, rel in changed:
            print(f"[{kind}] {action}: {rel}")
        total += len(changed)
    print(f"共 {total} 个文件" + ("（dry-run，未写入）" if args.dry_run else ""))


if __name__ == "__main__":
    main()
