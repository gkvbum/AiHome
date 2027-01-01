#!/usr/bin/env python3
"""把 Raven / EverOS 的网关配置同步到 Orca 当前使用的网关。

用法：
    python3 scripts/sync-gateway.py            # 读取 env，同步配置
    python3 scripts/sync-gateway.py --dry-run  # 只打印将要写入的值（key 打码）

网关地址来源（优先级从高到低）：
    1. gateway.json 里的 "base_url"（手动固定）
    2. 环境变量 ANTHROPIC_BASE_URL（Orca 注入）
    3. 环境变量 GATEWAY_BASE_URL（自定义）

OpenAI 兼容地址 = 网关地址 + suffix（默认 /v1，除非地址已经以 /v1 结尾）。
API key 永远来自环境变量（默认 ANTHROPIC_AUTH_TOKEN），不写进 gateway.json。
模型名来自 gateway.json 的 "model"（默认 claude-haiku-5-5）。

写入位置：
    ~/.everos/everos.toml  的 [llm] 段（model / api_key / base_url）
    ~/.raven/config.json   providers.custom（apiKey / apiBase / protocol=chat）
"""

import argparse
import json
import os
import re
import sys

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_CANDIDATES = [
    os.path.join(HERE, "..", "gateway.json"),
    os.path.join(HOME, ".orca", "bots", "aihome", "gateway.json"),
]
EVEROS_TOML = os.path.join(HOME, ".everos", "everos.toml")
RAVEN_JSON = os.path.join(HOME, ".raven", "config.json")

DEFAULT_CONFIG = {
    "base_url": None,
    "api_key_env": "ANTHROPIC_AUTH_TOKEN",
    "model": "claude-haiku-5-5",
    "openai_suffix": "/v1",
}


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    for p in CONFIG_CANDIDATES:
        p = os.path.normpath(p)
        if os.path.exists(p):
            with open(p) as f:
                cfg.update(json.load(f))
            cfg["_from"] = p
            break
    return cfg


def resolve(cfg):
    base = (cfg.get("base_url") or os.environ.get("ANTHROPIC_BASE_URL")
            or os.environ.get("GATEWAY_BASE_URL") or "").rstrip("/")
    if not base:
        sys.exit("没有网关地址：设置 ANTHROPIC_BASE_URL，或在 gateway.json 里写 base_url")
    token = os.environ.get(cfg.get("api_key_env") or "ANTHROPIC_AUTH_TOKEN", "")
    if not token:
        sys.exit(f"环境变量 {cfg.get('api_key_env')} 没有设置")
    suffix = cfg.get("openai_suffix") or "/v1"
    openai_base = base if base.endswith("/v1") else base + suffix
    return base, openai_base, token


def patch_everos(path, model, token, openai_base):
    with open(path) as f:
        s = f.read()
    i = s.index("\n[llm]\n")
    j = s.find("\n[", i + 1)
    sec = s[i:j]
    sec = re.sub(r'^model = .*$', f'model = "{model}"', sec, count=1, flags=re.M)
    sec = re.sub(r'^api_key = .*$', f'api_key = "{token}"', sec, count=1, flags=re.M)
    sec = re.sub(r'^base_url = .*$', f'base_url = "{openai_base}"', sec, count=1, flags=re.M)
    s = s[:i] + sec + s[j:]
    with open(path, "w") as f:
        f.write(s)
    os.chmod(path, 0o600)


def patch_raven(path, token, openai_base):
    with open(path) as f:
        d = json.load(f)
    custom = d.setdefault("providers", {}).setdefault("custom", {})
    custom["apiKey"] = token
    custom["apiBase"] = openai_base
    custom.setdefault("protocol", "chat")
    with open(path, "w") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    os.chmod(path, 0o600)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--base-url", help="临时指定网关地址（覆盖 env / gateway.json）")
    args = ap.parse_args()

    cfg = load_config()
    if args.base_url:
        cfg["base_url"] = args.base_url
    base, openai_base, token = resolve(cfg)
    masked = token[:4] + "…" + token[-4:] if len(token) > 8 else "***"
    print(f"网关地址: {base}  (来源: {'--base-url' if args.base_url else cfg.get('base_url') and 'gateway.json' or 'env'})")
    print(f"OpenAI 兼容地址: {openai_base}")
    print(f"模型: {cfg['model']}")
    print(f"API key: {masked}  (来自 ${cfg.get('api_key_env')})")
    if cfg.get("_from"):
        print(f"配置文件: {cfg['_from']}")

    if args.dry_run:
        return
    patch_everos(EVEROS_TOML, cfg["model"], token, openai_base)
    patch_raven(RAVEN_JSON, token, openai_base)
    print("已更新:", EVEROS_TOML, "和", RAVEN_JSON)
    print("如果服务已在运行，重启它们才会生效：everos server start / raven")


if __name__ == "__main__":
    main()
