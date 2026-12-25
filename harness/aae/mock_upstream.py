"""A fake OpenAI-compatible model server for tests and offline runs.

It answers every chat request with a fixed reply (default `{}`), and reports
token usage as characters / 4, so the gateway's cost maths can be checked
without spending money.
"""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class MockUpstream:
    def __init__(self, reply: str = "{}", delay_s: float = 0.0, fail_status: int | None = None,
                 host: str = "127.0.0.1", port: int = 0):
        self.reply, self.delay_s, self.fail_status = reply, delay_s, fail_status
        self.requests: list[dict] = []
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
                outer.requests.append({"auth": self.headers.get("Authorization"), "body": body})
                if outer.delay_s:
                    time.sleep(outer.delay_s)
                if outer.fail_status:
                    out, status = {"error": {"message": "mock failure"}}, outer.fail_status
                else:
                    prompt_chars = sum(len(str(m.get("content", ""))) for m in body.get("messages", []))
                    out, status = {
                        "id": "mock", "object": "chat.completion", "model": body.get("model"),
                        "choices": [{"index": 0, "finish_reason": "stop",
                                     "message": {"role": "assistant", "content": outer.reply}}],
                        "usage": {"prompt_tokens": max(1, prompt_chars // 4),
                                  "completion_tokens": max(1, len(outer.reply) // 4)},
                    }, 200
                raw = json.dumps(out).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.httpd = ThreadingHTTPServer((host, port), H)
        self.httpd.daemon_threads = True
        self._t = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.httpd.server_address[1]}/v1"

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()
