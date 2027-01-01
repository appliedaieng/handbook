"""Run a build on a brief's data and report quality, cost and speed.

Backends:
- inprocess: calls solve() in this Python process. Fastest to debug. For
  builders on the dev set. No isolation.
- process: runs the build in a separate worker process with the same
  protocol as the sandbox. No network isolation; for tests and dry runs.
- docker: the real sandbox. The build runs in a container with no internet,
  no root, read-only files, CPU, memory and process limits, and can reach only
  the gateway. See sandbox_docker.py.
"""
from __future__ import annotations

import json

import os
import secrets
import subprocess
import sys
import threading
import time
from contextlib import ExitStack
from pathlib import Path

from .brief import Brief, validate
from .gateway import Gateway, GatewayConfig
from .llm import Client
from .metrics import summarise
from .mock_upstream import MockUpstream
from .prices import load_prices
from .worker import load_solve


def _call_with_timeout(fn, args, timeout):
    box = {}

    def target():
        try:
            box["out"] = fn(*args)
        except Exception as e:  # noqa: BLE001
            box["err"] = f"{type(e).__name__}: {e}"[:500]

    t = threading.Thread(target=target, daemon=True)
    t0 = time.perf_counter()
    t.start()
    t.join(timeout)
    latency = time.perf_counter() - t0
    if t.is_alive():
        return None, "item_timeout", timeout
    return box.get("out"), box.get("err"), latency


def _inprocess(submission, rows, llm, item_timeout, total_timeout, stop, ledger=None):
    solve = load_solve(str(submission))
    out, deadline = [], time.monotonic() + total_timeout
    # Optional pacing for free-tier keys (handbook runs): at least this many seconds
    # between item starts. Not part of any item's measured latency.
    gap, last = float(os.environ.get("AAE_MIN_INTERVAL_S", "0") or 0), 0.0
    for row in rows:
        if gap:
            time.sleep(max(0.0, last + gap - time.monotonic()))
            last = time.monotonic()
        rec = {"id": row["id"], "output": None, "error": None, "latency_s": item_timeout}
        if time.monotonic() > deadline:
            rec["error"] = "total_time_limit"
        elif stop():
            rec["error"] = "budget_exceeded"
        else:
            n0 = len(ledger.calls) if ledger is not None else 0
            rec["output"], rec["error"], rec["latency_s"] = _call_with_timeout(solve, (row["input"], llm), item_timeout)
            if ledger is not None:  # what this item's calls used; items run one at a time here
                rec["usage"] = _usage(ledger.calls[n0:])
        out.append(rec)
    return out


def _usage(calls) -> dict:
    ok = [c for c in calls if c.get("status", 200) < 400]
    return {"calls": len(calls), "failed_calls": len(calls) - len(ok),
            "failed_statuses": sorted(c["status"] for c in calls if c.get("status", 200) >= 400),
            "prompt_tokens": sum(c.get("prompt_tokens", 0) for c in ok),
            "completion_tokens": sum(c.get("completion_tokens", 0) for c in ok),
            "cached_tokens": sum(c.get("cached_tokens", 0) for c in ok),
            "cost_usd": round(sum(c.get("cost_usd", 0.0) for c in ok), 8),
            "models": sorted({c["model"] for c in ok if c.get("model")}),
            "tiers": sorted({c["tier"] for c in ok if c.get("tier")})}


def _process_spawn(submission, gateway_url, token):
    env = dict(os.environ, AAE_GATEWAY_URL=gateway_url, AAE_RUN_TOKEN=token)
    for k in ("AAE_UPSTREAM_API_KEY", "OPENAI_API_KEY", "AAE_ADMIN_TOKEN"):
        env.pop(k, None)  # the build never gets the real key
    harness_root = str(Path(__file__).resolve().parent.parent)
    env["PYTHONPATH"] = harness_root + os.pathsep + env.get("PYTHONPATH", "")

    def spawn():
        return subprocess.Popen([sys.executable, "-m", "aae.worker", "--submission", str(submission)],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=sys.stderr, env=env)
    return spawn


def run(brief_dir, submission, data=None, backend: str = "inprocess", mock: bool = False,
        mock_reply: str = "{}", limit: int | None = None, budget_usd: float | None = None,
        upstream_base_url: str | None = None, upstream_api_key: str | None = None,
        prices_path: str | None = None, ledger_path: str | None = None,
        preds_path: str | None = None, split: str | None = None) -> dict:
    brief = Brief.load(brief_dir)
    cfg = brief.config
    rows = brief.load_rows(data)
    if split:  # hidden sets tag each item public or private (see hidden.py)
        rows = [r for r in rows if (r.get("meta") or {}).get("split") == split]
    rows = rows[: limit or None]
    golds = [r["expected"] for r in rows]
    inputs = [{"id": r["id"], "input": r["input"]} for r in rows]  # labels never leave this function
    budget = budget_usd if budget_usd is not None else cfg.get("budget_usd", 2.0)
    item_timeout = cfg.get("item_timeout_s", 60)
    total_timeout = cfg.get("total_timeout_s", 1800)
    prices = load_prices(prices_path)
    submission = Path(submission).resolve()

    with ExitStack() as stack:
        if backend == "docker":
            from .sandbox_docker import DockerSandbox
            sb = DockerSandbox(submission=submission, budget_usd=budget, prices_path=prices_path,
                               upstream_base_url=upstream_base_url or os.environ.get("AAE_UPSTREAM_BASE_URL", ""),
                               limits=cfg.get("sandbox", {}), test_upstream=mock)
            records, ledger = sb.run(inputs, item_timeout, total_timeout)
        elif backend == "modal":
            from .sandbox_modal import ModalSandbox
            sb = ModalSandbox(submission=submission, budget_usd=budget, prices_path=prices_path,
                              upstream_base_url=upstream_base_url or os.environ.get("AAE_UPSTREAM_BASE_URL", ""),
                              limits=cfg.get("modal", {}), test_upstream=mock, total_timeout_s=total_timeout)
            records, ledger = sb.run(inputs, item_timeout, total_timeout)
        else:
            if mock:
                up = stack.enter_context(MockUpstream(reply=mock_reply))
                base, key = up.url, "mock-key"
            else:
                base = upstream_base_url or os.environ.get("AAE_UPSTREAM_BASE_URL", "https://api.openai.com/v1")
                key = upstream_api_key or os.environ.get("AAE_UPSTREAM_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
            token = secrets.token_urlsafe(24)
            from .profiles import resolve
            caps = resolve("byok", None, prices, {"budget_usd": budget, **cfg.get("caps", {})})
            gw = stack.enter_context(Gateway(GatewayConfig(
                base, key, token, prices, caps["budget_usd"], max_calls=caps["max_calls"],
                max_output_tokens=caps["max_output_tokens"], run_id=token[:8]), ledger_path=ledger_path))
            stop = lambda: gw.ledger.over_budget  # noqa: E731
            if backend == "inprocess":
                records = _inprocess(submission, inputs, Client(gw.url, token), item_timeout, total_timeout, stop,
                                     ledger=gw.ledger)
            elif backend == "process":
                from .protocol import run_items
                records = run_items(_process_spawn(submission, gw.url, token), inputs, item_timeout, total_timeout,
                                    stop=stop)
            else:
                raise ValueError(f"unknown backend {backend!r}")
            ledger = gw.ledger.summary()

    preds, invalid = [], 0
    for rec in records:
        out = rec["output"]
        if rec["error"] is None and out is not None:
            err = validate(out, brief.schema)
            if err:
                rec["error"] = f"schema: {err}"
                out = None
        if out is None:
            invalid += 1
        preds.append(out)

    if preds_path:  # one line per item, for error analysis: id, output, error, latency, usage. No answers.
        with open(preds_path, "w") as f:
            for row, rec, out in zip(rows, records, preds):
                line = {"id": row["id"], "output": out, "error": rec["error"],
                        "latency_s": round(rec["latency_s"], 4)}
                if "usage" in rec:
                    line["usage"] = rec["usage"]
                f.write(json.dumps(line) + "\n")

    scores = brief.score(preds, golds)
    report = {
        "brief": cfg.get("name", brief.root.name),
        "submission": str(submission),
        "backend": backend,
        **scores,
        **summarise([r["latency_s"] for r in records], ledger["spend_usd"], len(rows)),
        "quality_floor": cfg.get("quality_floor"),
        "above_floor": (cfg.get("quality_floor") is None) or scores["quality"] > cfg["quality_floor"],
        "failed_items": invalid,
        "over_budget": ledger["over_budget"],
        "model_calls": ledger["calls"],
        "models": ledger.get("models", []),
        "tokens": {"prompt": ledger["prompt_tokens"], "completion": ledger["completion_tokens"],
                   "cached": ledger.get("cached_tokens", 0)},
        "tiers": ledger.get("tiers", {}),
        "failed_call_statuses": ledger.get("error_statuses", {}),
        "errors": _error_counts(records),
        # For the person running it locally. Never posted: submissions.score keeps a fixed list of fields.
        "first_error": next((r["error"][:300] for r in records if r["error"]), None),
    }
    if ledger["over_budget"]:
        report["scored"] = False
        report["note"] = "Run stopped at the budget cap, so it isn't scored."
    else:
        report["scored"] = True
    return report


# Error kinds that reports, comments and the results branch may show. A build can
# raise an exception with any class name it likes, so anything else is counted as
# "exception": text a build controls never leaves the harness.
ERROR_KINDS = {"schema", "item_timeout", "total_time_limit", "budget_exceeded", "protocol_mismatch",
               "LLMError", "exception", "worker_crashed", "bad_output"}


def _error_counts(records) -> dict:
    counts: dict[str, int] = {}
    for r in records:
        if r["error"]:
            key = r["error"].split(":")[0].strip()
            key = key if key in ERROR_KINDS else "exception"
            counts[key] = counts.get(key, 0) + 1
    return counts
