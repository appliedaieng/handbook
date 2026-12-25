"""Modal backend: the same sandbox as sandbox_docker.py, on Modal.

For each run:
1. Build one image: the harness, plus the submission and its wheels-only
   requirements.
2. Start the gateway in its own Modal Sandbox. Only this sandbox holds the
   builder's key (as a Modal secret made for this run). Its outbound traffic is
   limited to the upstream provider's host. It is reachable through an
   encrypted tunnel, and only with the run token.
3. Start the build in a second Modal Sandbox whose outbound policy allows the
   gateway's tunnel host and blocks everything else. CPU, memory and a time
   limit come from the brief.
4. Run `python -m aae.worker` in it and drive it with aae.protocol.run_items,
   exactly as the docker backend does: one input at a time, timed from outside,
   expected answers never sent.
5. Read the gateway's ledger, then terminate both sandboxes.

Needs MODAL_TOKEN_ID and MODAL_TOKEN_SECRET in the environment, and
`pip install modal`. `test_upstream=True` runs a fake model inside the gateway
sandbox, so a smoke test spends no model money.
"""
from __future__ import annotations

import json
import os
import secrets
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

from .protocol import run_items

HARNESS_DIR = Path(__file__).resolve().parents[1]
APP_NAME = "aae-sandbox"
DEFAULT_LIMITS = {"cpus": 1.0, "memory_mb": 2048}


class _Stdin:
    def __init__(self, w):
        self._w = w

    def write(self, data: bytes):
        self._w.write(data.decode() if isinstance(data, bytes) else data)

    def flush(self):
        self._w.drain()

    def close(self):
        try:
            self._w.write_eof()
            self._w.drain()
        except Exception:  # noqa: BLE001
            pass


class _Stdout:
    def __init__(self, r):
        self._r = r

    def __iter__(self):
        buf = ""
        for chunk in self._r:
            buf += chunk if isinstance(chunk, str) else chunk.decode(errors="replace")
            while "\n" in buf:
                line, buf = buf.split("\n", 1)
                yield (line + "\n").encode()
        if buf:
            yield buf.encode()


class _ModalWorker:
    """Looks enough like subprocess.Popen for aae.protocol."""

    def __init__(self, sandbox, proc):
        self.sb, self.proc = sandbox, proc
        self.stdin, self.stdout = _Stdin(proc.stdin), _Stdout(proc.stdout)

    def kill(self):
        try:
            self.sb.terminate()
        except Exception:  # noqa: BLE001
            pass

    def wait(self, timeout=None):
        return 0


class ModalSandbox:
    def __init__(self, submission: Path, budget_usd: float, upstream_base_url: str = "",
                 prices_path: str | None = None, limits: dict | None = None, test_upstream: bool = False,
                 total_timeout_s: int = 1800):
        import modal  # imported here so the rest of the harness needs no packages

        self.modal = modal
        if not test_upstream:
            if not os.environ.get("AAE_UPSTREAM_API_KEY"):
                raise SystemExit("Set AAE_UPSTREAM_API_KEY (the key the gateway uses upstream).")
            if not upstream_base_url:
                raise SystemExit("Set AAE_UPSTREAM_BASE_URL.")
        self.submission = Path(submission)
        self.budget = budget_usd
        self.upstream = upstream_base_url
        self.prices_path = prices_path
        self.test_upstream = test_upstream
        self.limits = {**DEFAULT_LIMITS, **(limits or {})}
        self.total_timeout_s = int(total_timeout_s)
        self.token = secrets.token_urlsafe(24)
        self.admin = secrets.token_urlsafe(24)
        self.gw = None
        self.gw_url = None
        self.workers: list = []

    # -- images --------------------------------------------------------------
    def _base_image(self):
        m = self.modal
        return (m.Image.debian_slim(python_version="3.12")
                .add_local_dir(HARNESS_DIR, "/opt/aae", copy=True, ignore=["**/__pycache__", "tests"])
                .run_commands("pip install --no-cache-dir /opt/aae"))

    def _submission_image(self):
        img = self._base_image().add_local_dir(
            self.submission, "/submission", copy=True, ignore=["**/__pycache__", ".git", ".env*", "hidden"])
        if (self.submission / "requirements.txt").exists():
            img = img.run_commands(
                "pip install --no-cache-dir --only-binary=:all: -r /submission/requirements.txt")
        return img

    # -- gateway -------------------------------------------------------------
    def _start_gateway(self, app):
        m = self.modal
        port = 8080
        env = {"AAE_RUN_TOKEN": self.token, "AAE_ADMIN_TOKEN": self.admin}
        gw_cmd = (f"python -m aae gateway --host 0.0.0.0 --port {port} --budget {self.budget} "
                  f"--ledger /tmp/calls.jsonl")
        if self.prices_path:
            gw_cmd += " --prices /opt/prices.json"
        image = self._base_image()
        if self.prices_path:
            image = image.add_local_file(self.prices_path, "/opt/prices.json", copy=True)
        if self.test_upstream:
            env.update(AAE_UPSTREAM_BASE_URL="http://127.0.0.1:9000/v1", AAE_UPSTREAM_API_KEY="mock")
            cmd = ["sh", "-c", f"python -m aae mock-upstream --port 9000 & sleep 1; exec {gw_cmd}"]
            policy = m.OutboundPolicy(routes=[m.OutboundRoute.any().block()])
        else:
            env.update(AAE_UPSTREAM_BASE_URL=self.upstream,
                       AAE_UPSTREAM_API_KEY=os.environ["AAE_UPSTREAM_API_KEY"])
            cmd = ["sh", "-c", f"exec {gw_cmd}"]
            host = urlparse(self.upstream).hostname
            policy = m.OutboundPolicy(routes=[m.OutboundRoute.tls(domains=[host]),
                                              m.OutboundRoute.any().block()])
        self.gw = m.Sandbox.create(
            *cmd, app=app, image=image, secrets=[m.Secret.from_dict(env)],
            encrypted_ports=[port], readiness_probe=m.Probe.with_tcp(port),
            outbound_policy=policy, cpu=0.5, memory=512, timeout=self.total_timeout_s + 600)
        self.gw.wait_until_ready()
        self.gw_url = self.gw.tunnels()[port].url.rstrip("/")
        for _ in range(60):
            try:
                urllib.request.urlopen(self.gw_url + "/healthz", timeout=5)
                return
            except Exception:  # noqa: BLE001
                time.sleep(1)
        raise RuntimeError("gateway sandbox did not become healthy")

    def _usage(self) -> dict:
        req = urllib.request.Request(self.gw_url + "/_aae/usage")
        req.add_header("Authorization", f"Bearer {self.admin}")
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read())

    # -- worker --------------------------------------------------------------
    def _spawn_factory(self, app, image):
        m = self.modal
        gw_host = urlparse(self.gw_url).hostname

        def spawn():
            sb = m.Sandbox.create(
                "sleep", "infinity", app=app, image=image,
                secrets=[m.Secret.from_dict({"AAE_RUN_TOKEN": self.token,
                                             "AAE_GATEWAY_URL": self.gw_url + "/v1"})],
                outbound_policy=m.OutboundPolicy(routes=[m.OutboundRoute.tls(domains=[gw_host]),
                                                         m.OutboundRoute.any().block()]),
                cpu=float(self.limits["cpus"]), memory=int(self.limits["memory_mb"]),
                timeout=self.total_timeout_s + 300)
            self.workers.append(sb)
            proc = sb.exec("python", "-m", "aae.worker", "--submission", "/submission",
                           text=True, bufsize=1)
            return _ModalWorker(sb, proc)
        return spawn

    # -- run -----------------------------------------------------------------
    def run(self, inputs, item_timeout, total_timeout):
        m = self.modal
        app = m.App.lookup(APP_NAME, create_if_missing=True)
        try:
            self._start_gateway(app)
            image = self._submission_image()
            records = run_items(self._spawn_factory(app, image), inputs, item_timeout, total_timeout,
                                ready_timeout=600, stop=lambda: self._usage()["over_budget"])
            return records, self._usage()
        finally:
            for sb in self.workers + ([self.gw] if self.gw else []):
                try:
                    sb.terminate()
                except Exception:  # noqa: BLE001
                    pass
