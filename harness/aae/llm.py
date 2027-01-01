"""A small OpenAI-compatible client. This is the `llm` passed to `solve()`.

It is the same object locally and on the hidden set, so a build behaves the
same in both places. Extra keyword arguments go straight into the request body
(`temperature`, `response_format`, `tools`, `max_tokens` and so on).

If you'd rather use another SDK, point it at `llm.base_url` with
`llm.api_key`. Every call must go through the gateway either way.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from types import SimpleNamespace


def _ns(x):
    if isinstance(x, dict):
        return SimpleNamespace(**{k: _ns(v) for k, v in x.items()})
    if isinstance(x, list):
        return [_ns(v) for v in x]
    return x


class LLMError(RuntimeError):
    def __init__(self, status: int, body: str):
        super().__init__(f"gateway returned {status}: {body[:300]}")
        self.status = status
        self.body = body


class _Completions:
    def __init__(self, client: "Client"):
        self._c = client

    def create(self, *, model: str, messages: list, **kwargs):
        body = {"model": model, "messages": messages, **kwargs}
        return _ns(self._c._post("/chat/completions", body))


class _Chat:
    def __init__(self, client):
        self.completions = _Completions(client)


class _Embeddings:
    def __init__(self, client):
        self._c = client

    def create(self, *, model: str, input, **kwargs):
        """input: a string or a list of up to 100 strings. Returns .data[i].embedding."""
        return _ns(self._c._post("/embeddings", {"model": model, "input": input, **kwargs}))


class _Models:
    def __init__(self, client):
        self._c = client

    def list(self):
        return _ns(self._c._get("/models"))


def _retry_after(err: urllib.error.HTTPError, body: str, attempt: int) -> float:
    """Seconds to wait before retrying a provider rate limit: Retry-After, Google's
    retryDelay, or exponential backoff."""
    try:
        return float(err.headers.get("Retry-After"))
    except (TypeError, ValueError):
        pass
    m = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body)
    return float(m.group(1)) if m else 2.0 * 2 ** attempt


class Client:
    """OpenAI-style client for the gateway. Retries a provider's rate limit (429
    or 503 passed through from upstream) a few times; never retries the gateway's
    own budget or call limits."""

    def __init__(self, base_url: str, api_key: str, timeout: float = 120, max_retries: int = 4,
                 max_wait_s: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.max_wait_s = max_wait_s
        self.chat = _Chat(self)
        self.embeddings = _Embeddings(self)
        self.models = _Models(self)

    def _request(self, method: str, path: str, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base_url + path, data=data, method=method)
        req.add_header("Authorization", f"Bearer {self.api_key}")
        req.add_header("Content-Type", "application/json")
        for attempt in range(self.max_retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.loads(r.read())
            except urllib.error.HTTPError as e:
                text = e.read().decode(errors="replace")
                ours = any(c in text for c in ('"call_limit"', '"budget_exceeded"', '"over_budget"'))
                if e.code in (429, 503) and not ours and attempt < self.max_retries:
                    time.sleep(min(_retry_after(e, text, attempt), self.max_wait_s))
                    continue
                raise LLMError(e.code, text) from None

    def _post(self, path, body):
        return self._request("POST", path, body)

    def _get(self, path):
        return self._request("GET", path)
