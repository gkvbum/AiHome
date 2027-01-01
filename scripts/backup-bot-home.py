#!/usr/bin/env python3
"""把 AiHome bot 的本机记录备份进 AiHome 仓库（或从仓库恢复）。

用法：
    python3 scripts/backup-bot-home.py            # 备份：bot home → 仓库 bot/aihome/
    python3 scripts/backup-bot-home.py --restore  # 恢复：仓库 bot/aihome/ → bot home
    python3 scripts/backup-bot-home.py --dry-run  # 只打印会同步哪些文件

备份的白名单（都在 ~/.orca/bots/aihome/ 下）：
    MEMORY.md, SOUL.md, gateway.json, .orca/bot-tools.json,
    memory/**, skills/**
不备份（Orca 自己维护或机器相关）：bot.json, AGENTS.md, CLAUDE.md, .agents, .claude
不备份密钥：这些文件里本来就不含密钥。
"""

import argparse
import os
import shutil
import sys

HOME = os.path.expanduser("~")
SRC = os.path.join(HOME, ".orca", "bots", "aihome")
HERE = os.path.dirname(os.path.abspath(__file__))
DST = os.path.normpath(os.path.join(HERE, "..", "bot", "aihome"))

FILES = ["MEMORY.md", "SOUL.md", "gateway.json", ".orca/bot-tools.json"]
DIRS = ["memory", "skills"]


def collect(root):
    """Return {relpath: abs_src} for whitelisted files under root."""
    out = {}
    for f in FILES:
        p = os.path.join(root, f)
        if os.path.isfile(p):
            out[f] = p
    for d in DIRS:
        base = os.path.join(root, d)
        if not os.path.isdir(base):
            continue
        for dirpath, _dirnames, filenames in os.walk(base):
            for fn in filenames:
                p = os.path.join(dirpath, fn)
                rel = os.path.relpath(p, root)
                out[rel] = p
    return out


def sync(src_root, dst_root, dry):
    src = collect(src_root)
    dst = collect(dst_root)
    changed = []
    # copy/overwrite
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
    # remove files gone from source
    for rel in sorted(dst):
        if rel not in src:
            changed.append(("delete", rel))
            if not dry:
                os.remove(os.path.join(dst_root, rel))
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--restore", action="store_true", help="仓库 → bot home")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.restore:
        src_root, dst_root = DST, SRC
    else:
        src_root, dst_root = SRC, DST

    if not os.path.isdir(src_root):
        sys.exit(f"源目录不存在: {src_root}")
    os.makedirs(dst_root, exist_ok=True)
    changed = sync(src_root, dst_root, args.dry_run)
    if not changed:
        print("没有变化")
        return
    for kind, rel in changed:
        print(f"{kind}: {rel}")
    print(f"共 {len(changed)} 个文件" + ("（dry-run，未写入）" if args.dry_run else ""))


if __name__ == "__main__":
    main()
