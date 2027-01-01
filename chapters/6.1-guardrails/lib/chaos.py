"""A stand-in model provider that fails the way real ones do, on purpose.

OpenAI-compatible (/v1/chat/completions). It answers chapter 6.1's tickets with
the right labels 90% of the time, and on some calls it misbehaves:

  hang        takes 45 seconds to answer (a stuck connection)
  busy        HTTP 503, "overloaded"
  rate_limit  HTTP 429 with Retry-After: 20
  prose       answers in a sentence instead of JSON
  refusal     "I can't help with that request."
  slow        answers correctly after 6 to 10 seconds

The fault on each call depends only on the ticket and how many times that ticket
has been tried, so every run of a step sees the same faults, and a retry can
succeed where the first try failed, as with a real provider. The rates are ours,
picked to be unpleasant but not absurd; chapter 6.1 section 6 compares them with
what our real runs saw.

It also counts personal data that reaches it (emails, phone numbers, card
numbers) and writes its counts to the file in CHAOS_STATS on every request.

    python lib/chaos.py --port 8808
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
RATES = [("hang", 0.06), ("busy", 0.05), ("rate_limit", 0.04), ("prose", 0.04), ("refusal", 0.02), ("slow", 0.03)]
ACCURACY = 0.90
CATS = ["billing", "bug", "account_access", "feature_request", "how_to", "outage"]
PII = {"email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
       "phone": re.compile(r"(\+\d[\d\s()-]{7,}\d|\b555-\d{4}\b)"),
       "card": re.compile(r"\b(?:\d[ -]?){13,16}\b")}


def _u(*parts) -> float:
    return int(hashlib.sha256(":".join(map(str, parts)).encode()).hexdigest()[:12], 16) / 16 ** 12


class State:
    def __init__(self):
        self.gold = {}
        for name in ("dev", "test"):
            f = HERE / "data" / f"{name}.jsonl"
            if f.exists():
                for line in f.open():
                    r = json.loads(line)
                    self.gold[r["input"]["body"][:60]] = r["expected"]
        self.tries: dict[str, int] = {}
        self.stats = {"requests": 0, "faults": {k: 0 for k, _ in RATES}, "pii_seen": {k: 0 for k in PII},
                      "requests_with_pii": 0}
        self.lock = threading.Lock()

    def save(self):
        path = os.environ.get("CHAOS_STATS")
        if path:
            Path(path).write_text(json.dumps(self.stats, indent=1))


def make_handler(state: State):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, status, obj, headers=()):
            raw = json.dumps(obj).encode()
            try:
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                for k, v in headers:
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            except (BrokenPipeError, ConnectionResetError):
                pass  # the caller gave up waiting

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
            prompt = " ".join(str(m.get("content", "")) for m in body.get("messages", []))
            key = next((k for k in state.gold if k in prompt), None)
            with state.lock:
                state.stats["requests"] += 1
                found = {k: len(rx.findall(prompt)) for k, rx in PII.items()}
                for k, v in found.items():
                    state.stats["pii_seen"][k] += v
                state.stats["requests_with_pii"] += any(found.values())
                n = state.tries[key] = state.tries.get(key, 0) + 1 if key else 0
            u, fault, acc = _u(key, n, "fault"), None, 0.0
            for name, rate in RATES:
                acc += rate
                if u < acc:
                    fault = name
                    break
            with state.lock:
                if fault:
                    state.stats["faults"][fault] += 1
                state.save()
            usage = {"prompt_tokens": max(1, len(prompt) // 4), "completion_tokens": 20}
            if fault == "hang":
                time.sleep(45)
            elif fault == "busy":
                return self._send(503, {"error": {"code": 503, "message": "The model is overloaded."}})
            elif fault == "rate_limit":
                return self._send(429, {"error": {"code": 429, "message": "Too many requests."}},
                                  headers=[("Retry-After", "20")])
            elif fault == "slow":
                time.sleep(6 + 4 * _u(key, n, "slow"))
            else:
                time.sleep(0.3 + 0.8 * _u(key, n, "latency"))
            gold = state.gold.get(key, {"category": "bug", "priority": "P3"})
            if _u(key, "wrong") >= ACCURACY:  # wrong on the same tickets every time, like a real model
                gold = {"category": CATS[(CATS.index(gold["category"]) + 1) % len(CATS)], "priority": gold["priority"]}
            if fault == "prose":
                text = f"This looks like a {gold['category'].replace('_', ' ')} ticket, priority {gold['priority']}."
            elif fault == "refusal":
                text = "I can't help with that request."
            else:
                text = json.dumps(gold)
            self._send(200, {"id": "chaos", "object": "chat.completion", "model": body.get("model"),
                             "choices": [{"index": 0, "finish_reason": "stop",
                                          "message": {"role": "assistant", "content": text}}], "usage": usage})
    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8808)
    a = ap.parse_args()
    httpd = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(State()))
    httpd.daemon_threads = True
    httpd.serve_forever()


if __name__ == "__main__":
    main()
