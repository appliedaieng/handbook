"""Submissions v1: a GitHub issue in, a score out. No server, $0.

A builder opens a "Submit a build" issue on this repo (an issue form). The
score-submission workflow then:

1. parses and checks the issue (brief open, public repo link, full commit hash,
   league, provider, a sealed key made for this builder and brief);
2. checks the daily limit: 3 scored runs per builder per brief per UTC day;
3. clones the builder's repo at that commit;
4. makes the hidden set inside the job from the brief's secret seed;
5. opens the sealed key, runs the build in the Docker sandbox on the PUBLIC
   split only, and never prints items, answers or the build's output;
6. appends the result to the results branch and replies on the issue.

The private split is scored once, at close, for each builder's chosen build
(close_brief). The GitHub account that opens the issue is the builder's
identity: one account per GitHub login.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

DAILY_LIMIT = 3
MAX_REPO_MB = 50
PROVIDERS = ("openai", "anthropic", "google")
LEAGUES = ("starter", "pro")

# Issue-form labels (.github/ISSUE_TEMPLATE/submit.yml) -> field names.
LABELS = {
    "brief": "brief",
    "league": "league",
    "public github repository": "repo",
    "commit": "commit",
    "model provider": "provider",
    "sealed api key": "sealed_key",
    "pick this build for the final ranking": "chosen",
    "show my github name on the leaderboard": "show_name",
}

REPO_RE = re.compile(r"^https://github\.com/([A-Za-z0-9-]{1,39})/([A-Za-z0-9._-]{1,100}?)(\.git)?/?$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class Rejected(Exception):
    """The submission can't be scored; the message is safe to post on the issue."""


def parse_issue(body: str) -> dict:
    """GitHub renders issue forms as '### Label' headings followed by the answer."""
    out, label = {}, None
    for line in (body or "").splitlines():
        m = re.match(r"^###\s+(.+?)\s*$", line)
        if m:
            label = m.group(1).strip().lower()
            continue
        if line.strip().startswith("```"):  # textareas with render: are fenced
            continue
        if label in LABELS and line.strip():
            key = LABELS[label]
            text = line.strip()
            if key in ("chosen", "show_name"):
                out[key] = out.get(key, False) or text.startswith("- [x]") or text.startswith("- [X]")
            elif key not in out and text != "_No response_":
                out[key] = text
    return out


def briefs_by_name(root: Path) -> dict:
    found = {}
    for cfg in sorted(Path(root).glob("*/brief.json")):
        data = json.loads(cfg.read_text())
        found[data["name"]] = {**data, "dir": cfg.parent}
    return found


def validate(sub: dict, author: str, briefs: dict, now: datetime) -> dict:
    brief = briefs.get(sub.get("brief", ""))
    if not brief:
        raise Rejected("That brief isn't on our list.")
    if not (brief["opens"] <= now.strftime("%Y-%m-%dT%H:%M:%SZ") <= brief["closes"]):
        raise Rejected(f"{brief['name']} is open from {brief['opens']} to {brief['closes']} (UTC).")
    if sub.get("league") not in LEAGUES:
        raise Rejected("League must be starter or pro.")
    if not REPO_RE.match(sub.get("repo", "")):
        raise Rejected("The repository must be a public https://github.com/<owner>/<name> link.")
    if not SHA_RE.match(sub.get("commit", "").lower()):
        raise Rejected("The commit must be the full 40-character hash (git rev-parse HEAD).")
    if sub.get("provider") not in PROVIDERS:
        raise Rejected("Model provider must be openai, anthropic or google.")
    if not str(sub.get("sealed_key", "")).startswith("aae2."):
        raise Rejected("Seal your API key on the site's Submit page and paste the sealed text.")
    return {**sub, "commit": sub["commit"].lower(), "builder": author.lower(), "brief_dir": brief["dir"],
            "brief_key": brief["key"], "brief_name": brief["name"],
            "chosen": bool(sub.get("chosen")), "show_name": bool(sub.get("show_name"))}


def scored_today(results: list[dict], builder: str, brief_key: str, now: datetime) -> int:
    day = now.strftime("%Y-%m-%d")
    return sum(1 for r in results if r.get("builder") == builder and r.get("brief_key") == brief_key
               and r.get("status") == "scored" and str(r.get("submitted_at", "")).startswith(day))


_SECRETS: dict[str, str] = {}


def _secret(name: str, required: bool = True) -> str:
    """Read a secret once and take it out of os.environ, so no process started
    afterwards (git, docker, a build) inherits it. It stays in this process only."""
    if name in os.environ:  # a value set since the last read wins
        _SECRETS[name] = os.environ.pop(name)
    if required and name not in _SECRETS:
        raise KeyError(name)
    return _SECRETS.get(name, "")


def clone(repo: str, commit: str, dest: Path) -> Path:
    """Shallow-fetch one commit, check the size, drop .git. Never runs repo code."""
    dest.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    run = lambda *a: subprocess.run(["git", "-C", str(dest), *a], check=True, env=env,  # noqa: E731
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    try:
        run("init", "-q")
        run("remote", "add", "origin", repo)
        run("-c", "protocol.file.allow=never", "fetch", "--depth", "1", "origin", commit)
        run("-c", "core.symlinks=false", "checkout", "-q", "FETCH_HEAD")
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        raise Rejected("We couldn't fetch that commit. Is the repository public, and the hash pushed?") from None
    shutil.rmtree(dest / ".git", ignore_errors=True)
    size = sum(p.stat().st_size for p in dest.rglob("*") if p.is_file() and not p.is_symlink())
    if size > MAX_REPO_MB * 1024 * 1024:
        raise Rejected(f"The repository is over {MAX_REPO_MB} MB. Keep data and models out of the submission.")
    for p in dest.rglob("*"):
        if p.is_symlink():
            p.unlink()
    if not (dest / "solution.py").exists():
        raise Rejected("solution.py must be at the top of the repository.")
    return dest


def score(sub: dict, hidden_path: Path, split: str, backend: str = "docker") -> dict:
    """Run one build on one split of the hidden set. The opened key lives only in
    this process's environment, where the gateway container reads it."""
    from .keyvault import aad_for, open_sealed
    from .profiles import load_profiles
    from .runner import run
    try:
        key = open_sealed(_secret("AAE_VAULT_PRIVATE_KEY"), sub["sealed_key"],
                          aad_for(sub["builder"], sub["brief_key"]))
    except ValueError:
        raise Rejected("That sealed key wasn't made for this GitHub account and this brief. "
                       "Seal it again on the Submit page with your GitHub username.") from None
    base = load_profiles()["providers"][sub["provider"]]["base_url"]
    os.environ["AAE_UPSTREAM_API_KEY"] = key
    try:
        rep = run(sub["brief_dir"], sub["submission_dir"], data=str(hidden_path), backend=backend,
                  upstream_base_url=base, upstream_api_key=key, split=split)
    finally:
        os.environ.pop("AAE_UPSTREAM_API_KEY", None)
        del key
    keep = ("quality", "cost_usd", "cost_per_1k_usd", "p50_latency_s", "p95_latency_s", "items",
            "failed_items", "model_calls", "models", "over_budget", "scored", "above_floor", "errors")
    return {k: rep.get(k) for k in keep}


def comment(sub: dict, result: dict, left_today: int) -> str:
    if not result.get("scored"):
        return (f"**Not scored:** the run reached the ${sub.get('budget', 0):.2f} spending cap and stopped. "
                f"It doesn't count toward today's limit.")
    models = ", ".join(result.get("models") or []) or "none"
    lines = [
        f"**Scored on the public split** ({result['items']} items) of {sub['brief_name']}.",
        "",
        "| Quality | Cost per 1,000 | p95 latency | Model calls | Models |",
        "|---|---|---|---|---|",
        f"| {result['quality']:.2f} | ${result['cost_per_1k_usd']:.4f} | {result['p95_latency_s']:.2f} s | "
        f"{result['model_calls']} | {models} |",
        "",
    ]
    if result.get("failed_items"):
        lines.append(f"{result['failed_items']} items failed or returned invalid output: "
                     f"{', '.join(f'{k} ({v})' for k, v in (result.get('errors') or {}).items())}.")
    if not result.get("above_floor", True):
        lines.append("This build is below the quality floor, so it isn't ranked yet.")
    lines.append(f"Scored runs left today (UTC): {left_today}. The final ranking uses the private split at close.")
    return "\n".join(lines)


def handle(body: str, author: str, issue: int, briefs_root: Path, results_path: Path,
           now: datetime | None = None, backend: str = "docker") -> tuple[str, dict | None]:
    """The whole flow for one issue. Returns (comment, result row or None)."""
    now = now or datetime.now(timezone.utc)
    results = [json.loads(l) for l in results_path.read_text().splitlines() if l.strip()] \
        if results_path.exists() else []
    try:
        sub = validate(parse_issue(body), author, briefs_by_name(briefs_root), now)
        used = scored_today(results, sub["builder"], sub["brief_key"], now)
        if used >= DAILY_LIMIT:
            raise Rejected(f"You've used today's {DAILY_LIMIT} scored runs for this brief. "
                           "The limit resets at 00:00 UTC.")
        brief_cfg = json.loads((Path(sub["brief_dir"]) / "brief.json").read_text())
        sub["budget"] = brief_cfg.get("budget_usd", 2.0)
        for name in ("AAE_VAULT_PRIVATE_KEY", "AAE_SECRET_SEED"):  # out of the environment before git or a build runs
            _secret(name, required=False)
        work = Path(tempfile.mkdtemp(prefix="aae-sub-"))
        try:
            sub["submission_dir"] = clone(sub["repo"], sub["commit"], work / "submission")
            from .hidden import make_hidden
            seed = _secret("AAE_SECRET_SEED", required=False)
            if not seed:
                raise RuntimeError("scoring isn't set up for this brief yet (no secret seed)")
            hidden = work / "hidden.jsonl"
            make_hidden(sub["brief_dir"], seed, 300, hidden, vault_private_key=_secret("AAE_VAULT_PRIVATE_KEY", required=False))
            result = score(sub, hidden, "public", backend=backend)
        finally:
            shutil.rmtree(work, ignore_errors=True)
    except Rejected as e:
        return f"**Not scored:** {e}", None
    row = {"issue": issue, "builder": sub["builder"], "brief_key": sub["brief_key"], "league": sub["league"],
           "repo": sub["repo"], "commit": sub["commit"], "provider": sub["provider"],
           "chosen": sub["chosen"], "show_name": sub["show_name"],
           "submitted_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "status": "scored" if result.get("scored") else "over_budget",
           "split": "public", **result}
    left = DAILY_LIMIT - used - (1 if row["status"] == "scored" else 0)
    return comment(sub, result, left), row


def brief_key_of(body: str, briefs_root: Path) -> str:
    """The brief key an issue names, or NONE. Only keys from brief.json files come out,
    so the result is safe to use in a secret's name."""
    brief = briefs_by_name(briefs_root).get(parse_issue(body).get("brief", ""))
    key = (brief or {}).get("key", "")
    return key if re.fullmatch(r"BRIEF_[0-9]{2}", key) else "NONE"


def picks_for_close(results: list[dict], brief_key: str) -> list[dict]:
    """One build per builder for the final ranking: the latest scored build they
    picked, or their latest scored build if they picked none."""
    best: dict[str, dict] = {}
    for r in results:
        if r.get("brief_key") != brief_key or r.get("status") != "scored" or r.get("split") != "public":
            continue
        cur = best.get(r["builder"])
        rank = (bool(r.get("chosen")), r["submitted_at"], r["issue"])
        if cur is None or rank > (bool(cur.get("chosen")), cur["submitted_at"], cur["issue"]):
            best[r["builder"]] = r
    return [best[b] for b in sorted(best)]


def close_brief(results_path: Path, bodies_dir: Path, brief_key: str, briefs_root: Path,
                backend: str = "docker", now: datetime | None = None) -> list[dict]:
    """Score each builder's pick on the PRIVATE split. bodies_dir/<issue>.md holds
    each picked issue's body (the close workflow fetches them). Returns new rows."""
    now = now or datetime.now(timezone.utc)
    results = [json.loads(l) for l in results_path.read_text().splitlines() if l.strip()]
    brief = next(b for b in briefs_by_name(briefs_root).values() if b["key"] == brief_key)
    seed = _secret("AAE_SECRET_SEED")
    _secret("AAE_VAULT_PRIVATE_KEY", required=False)
    rows = []
    for pick in picks_for_close(results, brief_key):
        body = (bodies_dir / f"{pick['issue']}.md").read_text()
        sub = {**pick, "sealed_key": parse_issue(body).get("sealed_key", ""), "brief_dir": brief["dir"],
               "brief_name": brief["name"], "budget": brief.get("budget_usd", 2.0)}
        work = Path(tempfile.mkdtemp(prefix="aae-close-"))
        try:
            sub["submission_dir"] = clone(pick["repo"], pick["commit"], work / "submission")
            from .hidden import make_hidden
            hidden = work / "hidden.jsonl"
            make_hidden(brief["dir"], seed, 300, hidden, vault_private_key=_secret("AAE_VAULT_PRIVATE_KEY", required=False))
            result = score(sub, hidden, "private", backend=backend)
            status = "scored" if result.get("scored") else "over_budget"
        except Rejected as e:
            result, status = {"error": str(e)}, "not_scored"
        finally:
            shutil.rmtree(work, ignore_errors=True)
        rows.append({k: pick[k] for k in ("issue", "builder", "brief_key", "league", "repo", "commit",
                                           "provider", "chosen", "show_name")}
                    | {"submitted_at": pick["submitted_at"], "scored_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                       "status": status, "split": "private", **result})
    return rows


def to_leaderboard_rows(results: list[dict], brief_key: str, split: str = "public") -> list[dict]:
    """Result rows -> the input `aae leaderboard` expects."""
    rows = []
    for r in results:
        if r.get("brief_key") != brief_key or r.get("status") != "scored" or r.get("split") != split:
            continue
        rows.append({"builder": r["builder"], "league": r["league"], "model": ", ".join(r.get("models") or []),
                     "quality": r["quality"], "cost_per_1k_usd": r["cost_per_1k_usd"],
                     "p95_latency_s": r["p95_latency_s"], "submitted_at": r["submitted_at"],
                     "chosen": r.get("chosen", False), "show_name": r.get("show_name", False),
                     "writeup_score": r.get("writeup_score"), "verified": r.get("verified", False)})
    return rows
