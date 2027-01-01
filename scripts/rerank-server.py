# /// script
# requires-python = ">=3.10"
# dependencies = ["fastembed"]
# ///
"""本地 rerank 服务：把 fastembed 的 ONNX cross-encoder 包成 OpenAI 兼容的 /v1/rerank。

EverOS 的 [rerank] provider="vllm" 会 POST {base_url}/rerank，body:
    {"model": "...", "query": "...", "documents": ["...", ...]}
期望返回:
    {"results": [{"index": 0, "relevance_score": 0.87}, ...]}

启动：uv run scripts/rerank-server.py --port 11435
"""

import argparse
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from fastembed.rerank.cross_encoder import TextCrossEncoder

MODEL = "BAAI/bge-reranker-v2-m3-int8"
CACHE_DIR = os.path.expanduser("~/.cache/fastembed-rerank")
_encoder = None
_lock = threading.Lock()


def get_encoder():
    global _encoder
    if _encoder is None:
        with _lock:
            if _encoder is None:
                _encoder = TextCrossEncoder(model_name=MODEL, cache_dir=CACHE_DIR)
    return _encoder


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"status": "ok", "model": MODEL})
        else:
            self._send(404, {"detail": "not found"})

    def do_POST(self):
        if not self.path.rstrip("/").endswith("/rerank"):
            self._send(404, {"detail": "not found"})
            return
        try:
            n = int(self.headers.get("content-length", 0))
            req = json.loads(self.rfile.read(n) or b"{}")
            query = req.get("query", "")
            docs = req.get("documents") or []
            if not docs:
                self._send(200, {"results": []})
                return
            scores = list(get_encoder().rerank(query, docs))
            results = [
                {"index": i, "relevance_score": float(s)} for i, s in enumerate(scores)
            ]
            results.sort(key=lambda r: r["relevance_score"], reverse=True)
            self._send(200, {"model": req.get("model", MODEL), "results": results})
        except Exception as e:  # noqa: BLE001
            self._send(500, {"detail": str(e)})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=11435)
    args = ap.parse_args()
    get_encoder()  # 预热，第一次请求不用等下载
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"rerank server on http://{args.host}:{args.port} model={MODEL}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
