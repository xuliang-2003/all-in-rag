"""Private, single-user recipe server. No external requests on ordinary searches."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from urllib.parse import urlsplit

from photos import CACHE, HERE
from recipes import Kitchen
from bailian import Budget
from check_access import MODEL, config_error


def summary(d):
    return {k: d[k] for k in ("id", "name", "category", "stars")} | {"photo": bool(d["img"])}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, data, status=200, mime="application/json; charset=utf-8"):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "private, max-age=3600" if mime.startswith("image/") else "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/catalog":
            return self.send(dict(items=[summary(d) for d in kitchen.docs.values()],
                                  featured=kitchen.featured, chunks=len(kitchen.chunks),
                                  dense=kitchen.vectors is not None, ai=not config_error(),
                                  model=MODEL, notice=config_error(),
                                  left=budget.left))
        if path in ("/", "/style.css", "/app.js", "/art.svg"):
            file = HERE / ("index.html" if path == "/" else path[1:])
            return self.send(file.read_bytes(), mime=mimetypes.guess_type(file.name)[0] + "; charset=utf-8")
        doc = kitchen.docs.get(path.split("/")[-1])
        if doc and path == "/api/recipe/" + doc["id"]:
            return self.send(dict(summary(doc), parts=doc["parts"], path=doc["path"]))
        if doc and path == "/photo/" + doc["id"] and doc["img"]:
            return self.send(doc["img"].read_bytes(), mime=mimetypes.guess_type(doc["img"].name)[0])
        self.send({"error": "未找到"}, 404)

    def do_POST(self):
        if self.path not in ("/api/search", "/api/answer"):
            return self.send({}, 404)
        hosts = {"localhost", "127.0.0.1"}
        if os.getenv("CODESPACE_NAME"):
            hosts.add(os.environ["CODESPACE_NAME"] + "-8000." +
                      os.getenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev"))
        if (self.headers.get("X-Recipe-App") != "1"
                or self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"
                or self.headers.get("Host", "").split(":")[0] not in hosts):
            return self.send({"error": "仅允许从本应用发起请求"}, 403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 2048:
                raise ValueError()
            payload = json.loads(self.rfile.read(size))
            streaming = payload.get("stream", False)
            if not isinstance(streaming, bool):
                raise ValueError()
            if self.path == "/api/answer" and payload.get("provider") != "dashscope":
                return self.send({"error": "请刷新页面后再使用百炼。"}, 400)
            q = payload["question"].strip()
            if not q or len(q) > 160 or any(0xd800 <= ord(c) <= 0xdfff for c in q):
                raise ValueError()
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.send({"error": "问题请控制在 1 到 160 字以内"}, 400)
        mode, ids = kitchen.retrieve(q)
        if self.path == "/api/answer":
            docs = [kitchen.docs[i] for i in ids]
            if streaming:
                return self.stream_answer(q, docs, mode)
            return self.send(budget.answer(q, docs, mode))
        self.send(dict(mode=mode, ids=ids))

    def stream_answer(self, question, docs, mode):
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-store, no-transform")
        self.send_header("X-Accel-Buffering", "no")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Connection", "close")
        self.end_headers()

        def write(record):
            self.wfile.write((json.dumps(record, ensure_ascii=False) + "\n").encode())
            self.wfile.flush()

        try:
            result = budget.answer(question, docs, mode, lambda text: write({"delta": text}))
            if "answer" in result and not result["cached"]:
                del result["answer"]
            write(dict(result, done=True))
        except (BrokenPipeError, ConnectionResetError):
            pass


def serve():
    global kitchen, budget
    kitchen = Kitchen()
    budget = Budget()
    if (CACHE / "model_quantized.onnx").exists():
        try:
            from vectors import Vectors
            kitchen.vectors = Vectors(kitchen.chunks)
        except Exception as err:
            print("BM25 only:", type(err).__name__, flush=True)
    httpd = ThreadingHTTPServer(("127.0.0.1", 8000), Handler)
    print(f"Recipes {len(kitchen.docs)} | BGE {bool(kitchen.vectors)} | "
          f"Bailian {MODEL} configured {not config_error()} | http://127.0.0.1:8000", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    serve()
