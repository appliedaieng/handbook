"""The metering gateway. Every model call from a build goes through it.

It does five things:
1. Lets in only the run's own token (the builder's real API key never enters
   the sandbox; the gateway holds it, and never writes it anywhere).
2. Allows only models with a price in prices.json (and, if set, only the
   profile's or provider's subset of them).
3. Measures exact cost from the upstream's `usage` numbers and writes every
   call to a ledger: run id, model, tokens, cost, latency, status.
4. Enforces per-run caps (see gateway_profiles.json): a hard budget, a call
   limit, and a ceiling on output tokens per call.
5. Never lets a run go over its budget, even with parallel calls: before a call
   is forwarded, its worst-case cost (estimated prompt + the output-token
   ceiling) is reserved against the budget. If that doesn't fit, the call is
   refused with HTTP 402 and the run stops. After the call, the reservation is
   replaced by the exact cost.

The upstream is any OpenAI-compatible endpoint: a provider directly, or a
LiteLLM proxy in front of several providers. Streaming is off in v0 so cost is
always measured.

Run alone (as in the docker backend):
    AAE_UPSTREAM_BASE_URL=... AAE_UPSTREAM_API_KEY=... AAE_RUN_TOKEN=... \
    AAE_ADMIN_TOKEN=... python -m aae gateway --port 8080 --budget 2.00 --ledger /ledger/calls.jsonl
"""
from __future__ import annotations

import collections
import json
import math
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .prices import cost_usd


@dataclass
class Ledger:
    path: str | None = None
    calls: list = field(default_factory=list)
    spend: float = 0.0
    reserved: float = 0.0
    in_flight: int = 0
    over_budget: bool = False
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def reserve(self, amount: float, budget: float, max_calls: int | None) -> str | None:
        """Hold `amount` against the budget for one call. Returns None if held,
        or the reason it can't be: "budget" or "calls"."""
        with self._lock:
            if max_calls is not None and len(self.calls) + self.in_flight >= max_calls:
                return "calls"
            if self.spend + self.reserved + amount > budget + 1e-12:
                return "budget"
            self.reserved += amount
            self.in_flight += 1
            return None

    def release(self, amount: float) -> None:
        with self._lock:
            self.reserved = max(0.0, self.reserved - amount)
            self.in_flight = max(0, self.in_flight - 1)

    def add(self, entry: dict) -> None:
        with self._lock:
            self.calls.append(entry)
            self.spend += entry.get("cost_usd", 0.0)
            if self.path:
                with open(self.path, "a") as f:
                    f.write(json.dumps(entry) + "\n")

    def summary(self) -> dict:
        with self._lock:
            return {
                "calls": len(self.calls),
                "spend_usd": round(self.spend, 6),
                "prompt_tokens": sum(c.get("prompt_tokens", 0) for c in self.calls),
                "completion_tokens": sum(c.get("completion_tokens", 0) for c in self.calls),
                "cached_tokens": sum(c.get("cached_tokens", 0) for c in self.calls),
                "tiers": {t: sum(1 for c in self.calls if c.get("tier") == t)
                          for t in sorted({c["tier"] for c in self.calls if c.get("tier")})},
                "over_budget": self.over_budget,
                "errors": sum(1 for c in self.calls if c.get("status", 200) >= 400),
                "error_statuses": {str(k): v for k, v in sorted(collections.Counter(
                    c["status"] for c in self.calls if c.get("status", 200) >= 400).items())},
                "models": sorted({c["model"] for c in self.calls if c.get("model") and c.get("status", 200) < 400}),
            }


@dataclass
class GatewayConfig:
    upstream_base_url: str
    upstream_api_key: str
    run_token: str
    prices: dict
    budget_usd: float = 2.0
    admin_token: str | None = None
    upstream_timeout: float = 120.0
    run_id: str = ""
    max_calls: int | None = None            # per run; None = no limit
    max_output_tokens: int = 4096           # ceiling per call; requests asking for more are lowered
    allowed_models: list[str] | None = None  # subset of prices; None = every priced model

    def model_price(self, model: str | None) -> dict | None:
        if model is None or model not in self.prices:
            return None
        if self.allowed_models is not None and model not in self.allowed_models:
            return None
        return self.prices[model]


# Request fields the gateway passes on. Anything else (a provider's built-in web
# search, stored completions, several completions per call) is refused, because it
# could spend money or reach the network outside the caps.
CHAT_FIELDS = {"model", "messages", "temperature", "top_p", "max_tokens", "max_completion_tokens", "n", "stop",
               "seed", "response_format", "tools", "tool_choice", "parallel_tool_calls", "presence_penalty",
               "frequency_penalty", "reasoning_effort", "service_tier", "logprobs", "top_logprobs", "user", "stream"}


def estimate_prompt_tokens(body: dict) -> int:
    """A deliberately high estimate (characters / 3) used only to reserve budget.
    The real count from the provider replaces it after the call."""
    chars = len(json.dumps(body.get("messages", []), ensure_ascii=False))
    chars += len(json.dumps(body.get("tools", []), ensure_ascii=False)) if body.get("tools") else 0
    return math.ceil(chars / 3) + 16


def apply_output_ceiling(body: dict, price: dict, ceiling: int) -> tuple[dict, int]:
    """Lower (or set) the output-token limit to the run's ceiling. Returns the new
    body and the limit used for the worst-case cost."""
    field_name = price.get("max_tokens_param", "max_tokens")
    asked = body.get("max_completion_tokens", body.get("max_tokens"))
    try:
        asked = int(asked) if asked is not None else None
    except (TypeError, ValueError):
        asked = None
    limit = ceiling if asked is None or asked <= 0 else min(asked, ceiling)
    out = {k: v for k, v in body.items() if k not in ("max_tokens", "max_completion_tokens")}
    out[field_name] = limit
    return out, limit


def _scrub(obj, secret: str):
    """Remove the builder's key from anything sent back to the build (some
    providers echo part of a bad key in error messages)."""
    if not secret:
        return obj
    text = json.dumps(obj)
    for s_ in {secret, secret[-8:] if len(secret) > 12 else secret}:
        text = text.replace(s_, "[redacted]")
    return json.loads(text)


def _make_handler(cfg: GatewayConfig, ledger: Ledger):
    class Handler(BaseHTTPRequestHandler):
        server_version = "aae-gateway/0.1"

        def log_message(self, *a):  # keep stdout clean
            pass

        def _send(self, status: int, obj) -> None:
            body = json.dumps(obj).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _token(self) -> str:
            h = self.headers.get("Authorization", "")
            return h[7:] if h.startswith("Bearer ") else ""

        def _err(self, status, code, msg):
            self._send(status, {"error": {"code": code, "message": msg}})

        def do_GET(self):
            if self.path.rstrip("/") == "/v1/models":
                if self._token() != cfg.run_token:
                    return self._err(401, "unauthorized", "bad run token")
                return self._send(200, {"object": "list", "data": [
                    {"id": m, "object": "model", "price_per_1m": {"input": p["input"], "output": p["output"]}}
                    for m, p in sorted(cfg.prices.items()) if cfg.model_price(m) is not None],
                    "caps": {"budget_usd": cfg.budget_usd, "max_calls": cfg.max_calls,
                             "max_output_tokens": cfg.max_output_tokens}})
            if self.path.rstrip("/") == "/_aae/usage":
                if not cfg.admin_token or self._token() != cfg.admin_token:
                    return self._err(401, "unauthorized", "admin only")
                return self._send(200, ledger.summary())
            if self.path.rstrip("/") == "/healthz":
                return self._send(200, {"ok": True})
            self._err(404, "not_found", self.path)

        def _embeddings(self):
            """Embeddings: input tokens only, priced at the model's input price."""
            if self._token() != cfg.run_token:
                return self._err(401, "unauthorized", "bad run token")
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if n > 2_000_000:
                    return self._err(413, "too_large", "request over 2 MB")
                body = json.loads(self.rfile.read(n) or b"{}")
            except (ValueError, json.JSONDecodeError):
                return self._err(400, "bad_json", "body is not JSON")
            model = body.get("model")
            price = cfg.model_price(model)
            if price is None or price.get("kind") != "embedding":
                return self._err(400, "model_not_allowed", f"{model!r} is not on the gateway's embedding model list")
            texts = body.get("input")
            texts = [texts] if isinstance(texts, str) else texts
            if not isinstance(texts, list) or not all(isinstance(t, str) for t in texts) or not texts:
                return self._err(400, "bad_input", "input must be a string or a list of strings")
            if len(texts) > 100:
                return self._err(400, "too_many_inputs", "at most 100 texts per call")
            if ledger.over_budget or ledger.spend >= cfg.budget_usd:
                ledger.over_budget = True
                return self._err(402, "budget_exceeded", f"run budget of ${cfg.budget_usd:.2f} used up")
            est = math.ceil(sum(len(t) for t in texts) / 3) + 8 * len(texts)
            worst = cost_usd(price, est, 0)
            why = ledger.reserve(worst, cfg.budget_usd, cfg.max_calls)
            if why == "calls":
                return self._err(429, "call_limit", f"run limit of {cfg.max_calls} model calls reached")
            if why == "budget":
                ledger.over_budget = True
                return self._err(402, "budget_exceeded", "this call could cost more than is left of the run budget")
            status, resp, latency = 502, {"error": {"code": "upstream_unreachable"}}, 0.0
            try:
                req = urllib.request.Request(
                    cfg.upstream_base_url.rstrip("/") + "/embeddings",
                    data=json.dumps(dict(body, model=price.get("upstream", model), input=texts)).encode(),
                    method="POST")
                req.add_header("Authorization", f"Bearer {cfg.upstream_api_key}")
                req.add_header("Content-Type", "application/json")
                t0 = time.perf_counter()
                try:
                    with urllib.request.urlopen(req, timeout=cfg.upstream_timeout) as r:
                        status, raw = r.status, r.read()
                except urllib.error.HTTPError as e:
                    status, raw = e.code, e.read()
                except (urllib.error.URLError, TimeoutError, OSError) as e:
                    status, raw = 502, json.dumps({"error": {"code": "upstream_unreachable",
                                                             "message": type(e).__name__}}).encode()
                latency = time.perf_counter() - t0
                try:
                    resp = json.loads(raw)
                except json.JSONDecodeError:
                    resp = {"error": {"code": "bad_upstream_json"}}
                if isinstance(resp, list):
                    resp = resp[0] if resp and isinstance(resp[0], dict) else {"error": {"code": "bad_upstream_json"}}
                if not isinstance(resp, dict):
                    resp = {"error": {"code": "bad_upstream_json"}}
                usage = resp.get("usage") or {}
                pt = int(usage.get("prompt_tokens", usage.get("total_tokens", 0)) or 0)
                cost = cost_usd(price, pt, 0) if status < 400 else 0.0
                ledger.add({"ts": time.time(), "run_id": cfg.run_id, "model": model, "status": status,
                            "prompt_tokens": pt, "completion_tokens": 0, "cached_tokens": 0, "tier": None,
                            "cost_usd": cost, "reserved_usd": round(worst, 6), "latency_s": round(latency, 4),
                            "kind": "embedding", "texts": len(texts)})
            finally:
                ledger.release(worst)
            if ledger.spend >= cfg.budget_usd:
                ledger.over_budget = True
            if status >= 400:
                resp = _scrub(resp, cfg.upstream_api_key)
            self._send(status, resp)

        def do_POST(self):
            if self.path.rstrip("/") == "/v1/embeddings":
                return self._embeddings()
            if self.path.rstrip("/") != "/v1/chat/completions":
                return self._err(404, "not_found", "only /v1/chat/completions and /v1/embeddings")
            if self._token() != cfg.run_token:
                return self._err(401, "unauthorized", "bad run token")
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if n > 2_000_000:
                    return self._err(413, "too_large", "request over 2 MB")
                body = json.loads(self.rfile.read(n) or b"{}")
            except (ValueError, json.JSONDecodeError):
                return self._err(400, "bad_json", "body is not JSON")
            if body.get("stream"):
                return self._err(400, "stream_not_supported", "streaming is off so cost can be measured")
            extra = sorted(set(body) - CHAT_FIELDS)
            if extra:
                return self._err(400, "field_not_allowed",
                                 f"the gateway doesn't pass these request fields: {', '.join(extra)}")
            if body.get("n", 1) != 1:
                return self._err(400, "n_not_allowed", "one completion per call (n = 1), so the cap holds")
            if any(not isinstance(t, dict) or t.get("type") != "function" for t in body.get("tools") or []):
                return self._err(400, "tool_not_allowed", "only function tools; provider built-in tools are off")
            model = body.get("model")
            price = cfg.model_price(model)
            if price is None or price.get("kind") == "embedding":
                return self._err(400, "model_not_allowed", f"{model!r} is not on the gateway's chat model list")
            if ledger.over_budget or ledger.spend >= cfg.budget_usd:
                ledger.over_budget = True
                return self._err(402, "budget_exceeded", f"run budget of ${cfg.budget_usd:.2f} used up")

            body, out_limit = apply_output_ceiling(body, price, cfg.max_output_tokens)
            prompt_est = estimate_prompt_tokens(body)
            max_prompt = price.get("max_prompt_tokens")
            if max_prompt and prompt_est > max_prompt * 1.34:  # estimate is ~1.33x high on purpose
                return self._err(400, "prompt_too_long",
                                 f"prompt is over this model's {max_prompt:,}-token limit on the gateway")
            worst = cost_usd(price, prompt_est, out_limit)
            why = ledger.reserve(worst, cfg.budget_usd, cfg.max_calls)
            if why == "calls":
                return self._err(429, "call_limit", f"run limit of {cfg.max_calls} model calls reached")
            if why == "budget":
                ledger.over_budget = True
                return self._err(402, "budget_exceeded",
                                 f"this call could cost up to ${worst:.4f}, more than is left of the "
                                 f"${cfg.budget_usd:.2f} run budget")

            try:
                upstream_body = dict(body, model=price.get("upstream", model))
                req = urllib.request.Request(
                    cfg.upstream_base_url.rstrip("/") + "/chat/completions",
                    data=json.dumps(upstream_body).encode(), method="POST")
                req.add_header("Authorization", f"Bearer {cfg.upstream_api_key}")
                req.add_header("Content-Type", "application/json")
                t0 = time.perf_counter()
                try:
                    with urllib.request.urlopen(req, timeout=cfg.upstream_timeout) as r:
                        status, raw = r.status, r.read()
                except urllib.error.HTTPError as e:
                    status, raw = e.code, e.read()
                except (urllib.error.URLError, TimeoutError) as e:
                    ledger.add({"ts": time.time(), "run_id": cfg.run_id, "model": model, "status": 502,
                                "cost_usd": 0.0, "latency_s": round(time.perf_counter() - t0, 4),
                                "error": type(e).__name__})
                    return self._err(502, "upstream_unreachable", type(e).__name__)
                latency = time.perf_counter() - t0
                try:
                    resp = json.loads(raw)
                except json.JSONDecodeError:
                    resp = {"error": {"code": "bad_upstream_json", "message": raw[:200].decode(errors="replace")}}
                if isinstance(resp, list):  # Google sends errors as a one-item list
                    resp = resp[0] if resp and isinstance(resp[0], dict) else {"error": {"code": "bad_upstream_json"}}
                if not isinstance(resp, dict):
                    resp = {"error": {"code": "bad_upstream_json"}}
                usage = resp.get("usage") or {}
                pt, ct = int(usage.get("prompt_tokens", 0) or 0), int(usage.get("completion_tokens", 0) or 0)
                details = usage.get("prompt_tokens_details") or {}
                cached = int(details.get("cached_tokens", 0) or 0) if isinstance(details, dict) else 0
                cost = cost_usd(price, pt, ct, cached) if status < 400 else 0.0
                # A provider's cheaper tier (Gemini's "flex": half price, slower) counts only
                # when the reply says that tier served it, never because it was asked for.
                tier = resp.get("service_tier") if isinstance(resp.get("service_tier"), str) else None
                cost *= (price.get("tiers") or {}).get(tier, 1.0)
                ledger.add({"ts": time.time(), "run_id": cfg.run_id, "model": model, "status": status,
                            "prompt_tokens": pt, "completion_tokens": ct, "cached_tokens": cached,
                            "tier": tier, "cost_usd": cost,
                            "reserved_usd": round(worst, 6), "latency_s": round(latency, 4)})
            finally:
                ledger.release(worst)
            if ledger.spend >= cfg.budget_usd:
                ledger.over_budget = True
            if status >= 400 and isinstance(resp, dict):
                resp = _scrub(resp, cfg.upstream_api_key)
            self._send(status, resp)

    return Handler


class Gateway:
    """Run the gateway in a background thread (local runs and tests)."""

    def __init__(self, cfg: GatewayConfig, host: str = "127.0.0.1", port: int = 0, ledger_path: str | None = None):
        self.cfg = cfg
        self.ledger = Ledger(path=ledger_path)
        self.httpd = ThreadingHTTPServer((host, port), _make_handler(cfg, self.ledger))
        self.httpd.daemon_threads = True
        self._t = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        host, port = self.httpd.server_address[:2]
        return f"http://{host}:{port}/v1"

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()

    def serve_forever(self):
        self.httpd.serve_forever()
