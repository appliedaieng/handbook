"""Command line.

    aae run    --brief ../briefs/00-support-triage --submission ../briefs/00-support-triage/starter
    aae run    ... --mock                      # offline: fake model, checks the plumbing only
    aae run    ... --backend docker --data hidden/test.jsonl   # editors: the real sandbox
    aae models                                 # models the gateway allows, with prices
    aae gateway --port 8080 --budget 2         # run the gateway alone (docker backend uses this)
    aae gateway --profile byok --provider openai   # caps from gateway_profiles.json
    aae caps   --profile byok --provider anthropic # show the caps a run would get
    aae keys new                               # editors: key pair for sealed member keys
    aae rank   results/*.json --floor 61.2     # leaderboard order
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def _print_report(r: dict) -> None:
    keys = [k for k in r if k.endswith("_acc") or k in ("category_macro_f1", "priority_score")]
    print(f"\n{r['brief']}  ({r['backend']}, {r['items']} items)")
    print(f"  quality        {r['quality']:.2f}" + ("" if r["quality_floor"] is None else
          f"   floor {r['quality_floor']:.2f}  {'above' if r['above_floor'] else 'BELOW'}"))
    for k in keys:
        print(f"    {k:<20} {r[k]:.2f}")
    print(f"  cost           ${r['cost_usd']:.4f} total, ${r['cost_per_1k_usd']:.4f} per 1,000 items")
    print(f"  latency        p50 {r['p50_latency_s']:.3f}s   p95 {r['p95_latency_s']:.3f}s")
    print(f"  model calls    {r['model_calls']}   failed items {r['failed_items']}")
    if r.get("failed_call_statuses"):
        why = {"429": "rate limit", "503": "provider busy", "502": "provider unreachable", "500": "provider error"}
        print("  failed calls   " + ", ".join(f"{n} x HTTP {k}" + (f" ({why[k]})" if k in why else "")
                                          for k, n in r["failed_call_statuses"].items()))
    if r["errors"]:
        print(f"  errors         {r['errors']}")
        if r.get("first_error"):
            print(f"  first error    {r['first_error']}")
            print("                 (every item's error is in the file --preds writes)")
    if not r["scored"]:
        print(f"  NOT SCORED     {r['note']}")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="aae")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run a build on a brief's data and score it")
    r.add_argument("--brief", required=True)
    r.add_argument("--submission", required=True)
    r.add_argument("--data", help="JSONL file (default: the brief's data/dev.jsonl)")
    r.add_argument("--backend", default="inprocess", choices=["inprocess", "process", "docker", "modal"])
    r.add_argument("--mock", action="store_true", help="use a fake model (no key, no cost)")
    r.add_argument("--mock-reply", default="{}")
    r.add_argument("--limit", type=int)
    r.add_argument("--budget", type=float)
    r.add_argument("--prices")
    r.add_argument("--json", help="also write the report to this file")
    r.add_argument("--preds", help="also write each item's output to this JSONL file (for error analysis)")
    r.add_argument("--split", choices=["public", "private"], help="hidden sets only: score one split")

    m = sub.add_parser("models", help="list allowed models and prices")
    m.add_argument("--prices")

    g = sub.add_parser("gateway", help="run the metering gateway")
    g.add_argument("--host", default="127.0.0.1")
    g.add_argument("--port", type=int, default=8080)
    g.add_argument("--budget", type=float, help="override the profile's budget (can only lower it)")
    g.add_argument("--ledger")
    g.add_argument("--prices")
    g.add_argument("--profile", default="byok")
    g.add_argument("--provider", help="openai, anthropic, google or mock: sets the upstream and model subset")
    g.add_argument("--max-calls", type=int)
    g.add_argument("--max-output-tokens", type=int)
    g.add_argument("--run-id", default=os.environ.get("AAE_RUN_ID", ""))

    c = sub.add_parser("caps", help="show the caps a run would get")
    c.add_argument("--profile", default="byok")
    c.add_argument("--provider")
    c.add_argument("--prices")

    sm = sub.add_parser("similarity", help="fair play: code similarity between submissions")
    sm.add_argument("folders", nargs="+")
    sm.add_argument("--starter")
    sm.add_argument("--threshold", type=float, default=0.6)

    ja = sub.add_parser("judge-agreement", help="does the write-up judge agree with the editors?")
    ja.add_argument("judge_json")
    ja.add_argument("editors_json")

    lb = sub.add_parser("leaderboard", help="build a brief's leaderboard JSON for the site")
    lb.add_argument("submissions")
    lb.add_argument("--floor", type=float, required=True)
    lb.add_argument("--brief", required=True)
    lb.add_argument("--status", choices=["example", "open", "closed"], default="open")
    lb.add_argument("--split", choices=["public", "private"], default="public")
    lb.add_argument("--out", required=True)

    sb = sub.add_parser("submission", help="score one submission issue (the scoring workflow runs this)")
    sb.add_argument("--briefs", required=True, help="folder that holds the brief folders")
    sb.add_argument("--results", required=True, help="results JSONL to read and append to")
    sb.add_argument("--comment-out", required=True, help="write the issue reply here")
    sb.add_argument("--row-out", required=True, help="write the result row (JSON) here, or nothing if not scored")
    sb.add_argument("--backend", default="docker", choices=["docker", "process", "inprocess"])

    bk = sub.add_parser("submission-brief", help="print the brief key an issue names (or NONE)")
    bk.add_argument("--briefs", required=True)

    cb = sub.add_parser("close-brief", help="score each builder's pick on the private split")
    cb.add_argument("--briefs", required=True)
    cb.add_argument("--results", required=True)
    cb.add_argument("--bodies", required=True, help="folder of <issue>.md bodies for the picks")
    cb.add_argument("--brief-key", required=True)
    cb.add_argument("--rows-out", required=True)
    cb.add_argument("--backend", default="docker", choices=["docker", "process", "inprocess"])

    pk = sub.add_parser("close-picks", help="print the issue numbers picked for the final ranking")
    pk.add_argument("--results", required=True)
    pk.add_argument("--brief-key", required=True)

    rl = sub.add_parser("results-leaderboard", help="results JSONL -> leaderboard input for one brief")
    rl.add_argument("results")
    rl.add_argument("--brief-key", required=True)
    rl.add_argument("--out", required=True)
    rl.add_argument("--split", default="public", choices=["public", "private"])

    mh = sub.add_parser("make-hidden", help="editors: make a brief's hidden set from AAE_SECRET_SEED")
    mh.add_argument("--brief", required=True)
    mh.add_argument("--n", type=int, default=300)
    mh.add_argument("--out", required=True)

    sb = sub.add_parser("seal-bank", help="editors: seal a brief's held-out wording bank with its vault public key")
    sb.add_argument("--brief", required=True)
    sb.add_argument("--bank", required=True, help="the plain bank JSON, kept out of the repo")
    sb.add_argument("--public-key", required=True)

    ks = sub.add_parser("keys", help="editors: sealed member keys")
    ks.add_argument("action", choices=["new"])

    mu = sub.add_parser("mock-upstream", help="run the fake model server (tests only)")
    mu.add_argument("--port", type=int, default=9000)
    mu.add_argument("--reply", default='{"category": "bug", "priority": "P3"}')

    k = sub.add_parser("rank", help="rank result files for the leaderboard")
    k.add_argument("files", nargs="+")
    k.add_argument("--floor", type=float, required=True)

    a = ap.parse_args(argv)
    if a.cmd == "run":
        from .runner import run
        if not a.mock and not (os.environ.get("AAE_UPSTREAM_API_KEY") or os.environ.get("OPENAI_API_KEY")):
            print("No model key set (AAE_UPSTREAM_API_KEY), so any model call will fail. For a check with no\n"
                  "key, add --mock. For Google's free key, also set AAE_UPSTREAM_BASE_URL (see the brief).",
                  file=sys.stderr)
        elif not a.mock and not os.environ.get("AAE_UPSTREAM_BASE_URL"):
            print("AAE_UPSTREAM_BASE_URL isn't set, so model calls go to OpenAI. For a Gemini key, set it to\n"
                  "https://generativelanguage.googleapis.com/v1beta/openai", file=sys.stderr)
        rep = run(a.brief, a.submission, data=a.data, backend=a.backend, mock=a.mock, mock_reply=a.mock_reply,
                  limit=a.limit, budget_usd=a.budget, prices_path=a.prices, preds_path=a.preds, split=a.split)
        _print_report(rep)
        if a.json:
            Path(a.json).write_text(json.dumps(rep, indent=2))
    elif a.cmd == "models":
        from .prices import load_prices
        for name, p in sorted(load_prices(a.prices).items()):
            if p.get("listed", True):
                kind = "embeddings" if p.get("kind") == "embedding" else ""
                print(f"{name:<32} ${p['input']:>7.3f} in   ${p['output']:>7.3f} out   per 1M tokens  {kind}".rstrip())
    elif a.cmd == "gateway":
        from .gateway import Gateway, GatewayConfig
        from .prices import load_prices
        from .profiles import resolve
        prices = load_prices(a.prices)
        caps = resolve(a.profile, a.provider, prices,
                       {"budget_usd": a.budget, "max_calls": a.max_calls, "max_output_tokens": a.max_output_tokens})
        base = os.environ.get("AAE_UPSTREAM_BASE_URL") or caps["upstream_base_url"]
        key = os.environ.get("AAE_UPSTREAM_API_KEY", "")
        if not key and os.environ.get("AAE_SEALED_KEY"):
            from .keyvault import aad_for, open_sealed
            key = open_sealed(os.environ["AAE_VAULT_PRIVATE_KEY"], os.environ["AAE_SEALED_KEY"],
                              aad_for(os.environ["AAE_MEMBER"], os.environ["AAE_BRIEF"]))
        if not base or not key:
            sys.exit("set AAE_UPSTREAM_BASE_URL (or --provider) and AAE_UPSTREAM_API_KEY (or a sealed key)")
        cfg = GatewayConfig(
            upstream_base_url=base, upstream_api_key=key,
            run_token=os.environ["AAE_RUN_TOKEN"], admin_token=os.environ.get("AAE_ADMIN_TOKEN"),
            prices=prices, budget_usd=caps["budget_usd"], max_calls=caps["max_calls"],
            max_output_tokens=caps["max_output_tokens"], allowed_models=caps["allowed_models"],
            run_id=a.run_id)
        del key
        gw = Gateway(cfg, host=a.host, port=a.port, ledger_path=a.ledger)
        print(f"gateway on {gw.url}, profile {a.profile}, budget ${cfg.budget_usd:.2f}, "
              f"max {cfg.max_calls} calls, max {cfg.max_output_tokens} output tokens per call", file=sys.stderr)
        gw.serve_forever()
    elif a.cmd == "caps":
        from .prices import load_prices
        from .profiles import resolve
        print(json.dumps(resolve(a.profile, a.provider, load_prices(a.prices)), indent=2))
    elif a.cmd == "similarity":
        from .similarity import compare
        for r in compare([Path(f) for f in a.folders], Path(a.starter) if a.starter else None, a.threshold):
            flag = "REVIEW" if r["review"] else ""
            print(f"{r['similarity']:.3f}  {r['a']}  <->  {r['b']}  {flag}")
    elif a.cmd == "judge-agreement":
        from .judge_writeup import agreement
        print(json.dumps(agreement(json.loads(Path(a.judge_json).read_text()),
                                   json.loads(Path(a.editors_json).read_text())), indent=2))
    elif a.cmd == "leaderboard":
        from .leaderboard import build
        subs = [json.loads(l) for l in Path(a.submissions).read_text().splitlines() if l.strip()]
        if a.status == "open" and a.split != "public":
            sys.exit("while a brief is open, only the public split is shown")
        Path(a.out).write_text(json.dumps(build(subs, a.floor, a.brief, a.status, a.split), indent=2))
    elif a.cmd == "submission":
        from .submissions import handle
        try:
            text, row = handle(os.environ.get("ISSUE_BODY", ""), os.environ["ISSUE_AUTHOR"],
                               int(os.environ["ISSUE_NUMBER"]), Path(a.briefs), Path(a.results), backend=a.backend)
        except Exception as e:  # never print details: they could hold a key or hidden items
            print(f"scoring error: {type(e).__name__}")
            text, row = ("**Not scored:** something went wrong on our side. This run doesn't count toward "
                         "your daily limit, and an editor will look at it."), None
        Path(a.comment_out).write_text(text)
        Path(a.row_out).write_text(json.dumps(row) + "\n" if row else "")
        print("scored" if row and row["status"] == "scored" else "not scored")  # nothing else in the log
    elif a.cmd == "submission-brief":
        from .submissions import brief_key_of
        print(brief_key_of(os.environ.get("ISSUE_BODY", ""), Path(a.briefs)))
    elif a.cmd == "close-picks":
        from .submissions import picks_for_close
        rows = [json.loads(l) for l in Path(a.results).read_text().splitlines() if l.strip()]
        print(" ".join(str(r["issue"]) for r in picks_for_close(rows, a.brief_key)))
    elif a.cmd == "close-brief":
        from .submissions import close_brief
        rows = close_brief(Path(a.results), Path(a.bodies), a.brief_key, Path(a.briefs), backend=a.backend)
        Path(a.rows_out).write_text("".join(json.dumps(r) + "\n" for r in rows))
        print(f"{len(rows)} builds scored on the private split")
    elif a.cmd == "results-leaderboard":
        from .submissions import to_leaderboard_rows
        rows = to_leaderboard_rows([json.loads(l) for l in Path(a.results).read_text().splitlines() if l.strip()],
                                   a.brief_key, split=a.split)
        Path(a.out).write_text("\n".join(json.dumps(r) for r in rows) + ("\n" if rows else ""))
    elif a.cmd == "make-hidden":
        from .hidden import make_hidden
        seed = os.environ.get("AAE_SECRET_SEED")
        if not seed:
            sys.exit("set AAE_SECRET_SEED (a long random string kept in the scoring repo's secrets)")
        print(json.dumps(make_hidden(a.brief, seed, a.n, a.out,
                                     vault_private_key=os.environ.get("AAE_VAULT_PRIVATE_KEY"))))
    elif a.cmd == "seal-bank":
        from .hidden import BANK_FILE, bank_aad
        from .keyvault import seal
        brief = Path(a.brief)
        key = json.loads((brief / "brief.json").read_text())["key"]
        bank = json.loads(Path(a.bank).read_text())  # must parse: a broken bank would break scoring
        (brief / BANK_FILE).write_text(seal(a.public_key, json.dumps(bank), bank_aad(key)) + "\n")
        print(f"sealed {a.bank} into {brief / BANK_FILE} for {key}")
    elif a.cmd == "keys":
        from .keyvault import new_keypair
        priv, pub = new_keypair()
        print("PUBLIC key (goes in the site config):\n  " + pub)
        print("PRIVATE key (scoring repo secret AAE_VAULT_PRIVATE_KEY only; never commit it):\n  " + priv)
    elif a.cmd == "mock-upstream":
        from .mock_upstream import MockUpstream
        up = MockUpstream(reply=a.reply, port=a.port, host="127.0.0.1")
        print(f"mock upstream on {up.url}", file=sys.stderr)
        up.httpd.serve_forever()
    elif a.cmd == "rank":
        from .rank import rank
        rows = []
        for f in a.files:
            d = json.loads(Path(f).read_text())
            d.setdefault("name", Path(f).stem)
            rows.append(d)
        for r_ in rank(rows, a.floor):
            print(f"{r_['rank']:>3}  layer {r_['layer']}  {r_['name']:<24} quality {r_['quality']:6.2f}  "
                  f"${r_['cost_per_1k_usd']:.4f}/1k  p95 {r_['p95_latency_s']:.2f}s")


if __name__ == "__main__":
    main()
