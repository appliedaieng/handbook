"""Host side of the worker protocol, shared by every sandbox backend.

The host sends inputs one at a time and times each answer itself, so latency
can't be faked by the build. If an item takes longer than the per-item limit,
the worker is killed and a fresh one starts for the next item. The whole run
stops at the total time limit.
"""
from __future__ import annotations

import json
import queue
import subprocess
import threading
import time
from typing import Callable

Spawn = Callable[[], subprocess.Popen]


class _Worker:
    def __init__(self, spawn: Spawn, ready_timeout: float):
        self.p = spawn()
        self.q: queue.Queue = queue.Queue()
        threading.Thread(target=self._pump, daemon=True).start()
        line = self._get(ready_timeout)
        if line is None or not json.loads(line).get("ready"):
            self.kill()
            raise RuntimeError("worker did not start (check stderr: import error or missing solve())")

    def _pump(self):
        for raw in self.p.stdout:
            self.q.put(raw.decode(errors="replace"))
        self.q.put(None)

    def _get(self, timeout: float) -> str | None:
        try:
            return self.q.get(timeout=timeout)
        except queue.Empty:
            return None

    def ask(self, msg: dict, timeout: float) -> tuple[dict | None, float]:
        t0 = time.perf_counter()
        try:
            self.p.stdin.write((json.dumps(msg) + "\n").encode())
            self.p.stdin.flush()
        except (BrokenPipeError, OSError):
            return None, time.perf_counter() - t0
        line = self._get(timeout)
        latency = time.perf_counter() - t0
        if not line:
            return None, latency
        try:
            return json.loads(line), latency
        except json.JSONDecodeError:
            return {"id": None, "error": "bad_protocol_line"}, latency

    def kill(self):
        try:
            self.p.kill()
            self.p.wait(timeout=10)
        except Exception:  # noqa: BLE001
            pass
        cleanup = getattr(self.p, "aae_cleanup", None)  # e.g. `docker rm -f` for the sandbox backend
        if cleanup:
            cleanup()


def run_items(spawn: Spawn, rows: list[dict], item_timeout: float = 60, total_timeout: float = 1800,
              ready_timeout: float = 120, stop: Callable[[], bool] = lambda: False) -> list[dict]:
    """Returns one record per row: {"id", "output", "error", "latency_s"}."""
    results, worker = [], None
    deadline = time.monotonic() + total_timeout
    try:
        for row in rows:
            rec = {"id": row["id"], "output": None, "error": None, "latency_s": item_timeout}
            if time.monotonic() > deadline:
                rec["error"] = "total_time_limit"
            elif stop():
                rec["error"] = "budget_exceeded"
            else:
                if worker is None:
                    worker = _Worker(spawn, ready_timeout)
                reply, latency = worker.ask({"id": row["id"], "input": row["input"]},
                                            min(item_timeout, max(0.1, deadline - time.monotonic())))
                if reply is None:
                    rec["error"] = "item_timeout"
                    worker.kill()
                    worker = None
                else:
                    rec["latency_s"] = latency
                    if reply.get("id") != row["id"]:
                        rec["error"] = "protocol_mismatch"
                    elif "error" in reply:
                        rec["error"] = reply["error"]
                    else:
                        rec["output"] = reply.get("output")
            results.append(rec)
    finally:
        if worker is not None:
            try:
                worker.p.stdin.close()
            except Exception:  # noqa: BLE001
                pass
            worker.kill()
    return results
