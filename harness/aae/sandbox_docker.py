"""The real sandbox, on any machine with Docker.

For each run:
1. Build an image of the submission on top of the base image. Packages from
   requirements.txt are installed as prebuilt wheels only
   (`--only-binary=:all:`), so no package build code runs.
2. Create an internal Docker network. Internal networks have no route out.
3. Start the gateway container on the normal network (so it can reach the
   model provider) and join it to the internal network as `gateway`.
   The builder's API key goes only into this container.
4. Start the build in a container on the internal network only: no root, no
   Linux capabilities, read-only filesystem except a small /tmp, CPU, memory
   and process limits. It can reach `gateway` and nothing else.
5. Stream inputs one at a time (never the expected answers, never the file),
   time each answer from outside, and score here on the host.
6. Remove the containers and the network, and read the gateway's ledger.

Status: written to the design, not yet run end to end (the editors' build
machine had no Docker daemon). Test on the first server before Brief #0.
"""
from __future__ import annotations

import json
import os
import secrets
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from .protocol import run_items

BASE_IMAGE = "aae-sandbox:0.1"
REPO_ROOT = Path(__file__).resolve().parents[2]  # needs the repo checkout: pip install -e ./harness

DEFAULT_LIMITS = {"cpus": "2", "memory": "4g", "pids": "256", "tmp_size": "256m"}

SUBMISSION_DOCKERFILE = f"""FROM {BASE_IMAGE}
USER root
COPY submission/ /submission/
RUN if [ -f /submission/requirements.txt ]; then \\
      pip install --no-cache-dir --only-binary=:all: -r /submission/requirements.txt; fi \\
    && chmod -R a-w /submission
USER 65534:65534
"""


def _docker(*args, check=True, capture=True, env=None):
    return subprocess.run(["docker", *args], check=check, text=True, env=env,
                          stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.PIPE if capture else None)


def ensure_base_image() -> None:
    if _docker("image", "inspect", BASE_IMAGE, check=False).returncode != 0:
        _docker("build", "-t", BASE_IMAGE, "-f", str(REPO_ROOT / "harness" / "Dockerfile"), str(REPO_ROOT),
                capture=False)


class DockerSandbox:
    def __init__(self, submission: Path, budget_usd: float, upstream_base_url: str = "",
                 prices_path: str | None = None, limits: dict | None = None, test_upstream: bool = False):
        self.test_upstream = test_upstream
        if not test_upstream:
            if not os.environ.get("AAE_UPSTREAM_API_KEY"):
                raise SystemExit("Set AAE_UPSTREAM_API_KEY (the key the gateway uses upstream).")
            if not upstream_base_url:
                raise SystemExit("Set AAE_UPSTREAM_BASE_URL (an OpenAI-compatible endpoint or a LiteLLM proxy).")
        self.submission = Path(submission)
        self.budget = budget_usd
        self.upstream = upstream_base_url
        self.prices_path = prices_path
        self.limits = {**DEFAULT_LIMITS, **(limits or {})}
        self.run_id = secrets.token_hex(6)
        self.net = f"aae-net-{self.run_id}"
        self.gw = f"aae-gw-{self.run_id}"
        self.image = f"aae-sub-{self.run_id}"
        self.ledger_dir = Path(tempfile.mkdtemp(prefix="aae-ledger-"))
        self.token = secrets.token_urlsafe(24)
        self.containers: list[str] = []

    # -- setup -------------------------------------------------------------
    def _build_submission(self) -> None:
        ctx = Path(tempfile.mkdtemp(prefix="aae-build-"))
        try:
            shutil.copytree(self.submission, ctx / "submission",
                            ignore=shutil.ignore_patterns(".git", "__pycache__", ".env*", "hidden"))
            (ctx / "Dockerfile").write_text(SUBMISSION_DOCKERFILE)
            _docker("build", "--pull=false", "-t", self.image, str(ctx), capture=False)
        finally:
            shutil.rmtree(ctx, ignore_errors=True)

    def _start_gateway(self) -> None:
        os.chmod(self.ledger_dir, 0o777)
        env = dict(os.environ, AAE_RUN_TOKEN=self.token, AAE_UPSTREAM_BASE_URL=self.upstream)
        if self.test_upstream:  # fake model inside the gateway container; no key, no cost
            env.update(AAE_UPSTREAM_BASE_URL="http://127.0.0.1:9000/v1", AAE_UPSTREAM_API_KEY="mock")
        args = ["run", "-d", "--name", self.gw, "--read-only", "--cap-drop", "ALL",
                "--security-opt", "no-new-privileges", "--memory", "512m", "--pids-limit", "128",
                "-e", "AAE_UPSTREAM_API_KEY", "-e", "AAE_UPSTREAM_BASE_URL", "-e", "AAE_RUN_TOKEN",
                "-v", f"{self.ledger_dir}:/ledger"]
        cmd = ["python", "-m", "aae", "gateway", "--host", "0.0.0.0", "--port", "8080",
               "--budget", str(self.budget), "--ledger", "/ledger/calls.jsonl"]
        if self.prices_path:
            args += ["-v", f"{Path(self.prices_path).resolve()}:/prices.json:ro"]
            cmd += ["--prices", "/prices.json"]
        if self.test_upstream:
            cmd = ["sh", "-c", "python -m aae mock-upstream --port 9000 & sleep 1; exec " + " ".join(cmd)]
        _docker(*args, BASE_IMAGE, *cmd, env=env)
        self.containers.append(self.gw)
        _docker("network", "connect", "--alias", "gateway", self.net, self.gw)
        for _ in range(50):
            ok = _docker("exec", self.gw, "python", "-c",
                         "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8080/healthz',timeout=1)",
                         check=False)
            if ok.returncode == 0:
                return
            time.sleep(0.2)
        raise RuntimeError("gateway container did not become healthy")

    def _spawn(self):
        name = f"aae-run-{self.run_id}-{secrets.token_hex(3)}"
        self.containers.append(name)
        lim = self.limits
        env = dict(os.environ, AAE_RUN_TOKEN=self.token, AAE_GATEWAY_URL="http://gateway:8080/v1")
        env.pop("AAE_UPSTREAM_API_KEY", None)
        p = subprocess.Popen(
            ["docker", "run", "--rm", "-i", "--name", name,
             "--network", self.net,
             "--read-only", "--tmpfs", f"/tmp:rw,noexec,nosuid,size={lim['tmp_size']}",
             "--cpus", str(lim["cpus"]), "--memory", lim["memory"], "--memory-swap", lim["memory"],
             "--pids-limit", str(lim["pids"]), "--cap-drop", "ALL",
             "--security-opt", "no-new-privileges", "--user", "65534:65534",
             "-e", "AAE_RUN_TOKEN", "-e", "AAE_GATEWAY_URL", "-e", "HOME=/tmp",
             self.image, "python", "-m", "aae.worker", "--submission", "/submission"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env)
        p.aae_cleanup = lambda: _docker("rm", "-f", name, check=False)
        return p

    # -- ledger ------------------------------------------------------------
    def _ledger(self) -> dict:
        path = self.ledger_dir / "calls.jsonl"
        calls = [json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []
        spend = sum(c.get("cost_usd", 0) for c in calls)
        return {"calls": len(calls), "spend_usd": round(spend, 6),
                "prompt_tokens": sum(c.get("prompt_tokens", 0) for c in calls),
                "completion_tokens": sum(c.get("completion_tokens", 0) for c in calls),
                "over_budget": spend >= self.budget or any(c.get("status") == 402 for c in calls),
                "errors": sum(1 for c in calls if c.get("status", 200) >= 400),
                "models": sorted({c["model"] for c in calls if c.get("model") and c.get("status", 200) < 400})}

    # -- run ---------------------------------------------------------------
    def run(self, inputs, item_timeout, total_timeout):
        ensure_base_image()
        try:
            self._build_submission()
            _docker("network", "create", "--internal", self.net)
            self._start_gateway()
            records = run_items(self._spawn, inputs, item_timeout, total_timeout,
                                stop=lambda: self._ledger()["over_budget"])
            return records, self._ledger()
        finally:
            for c in self.containers:
                _docker("rm", "-f", c, check=False)
            _docker("network", "rm", self.net, check=False)
            _docker("image", "rm", "-f", self.image, check=False)
            shutil.rmtree(self.ledger_dir, ignore_errors=True)
