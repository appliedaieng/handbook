"""Write chapter 6.1's Colab notebook: chapters/6.1-guardrails/notebook.ipynb.

    python tools/notebook_6_1.py

Same helpers and cell style as make_notebooks.py. The main part needs no key: the
steps run against the chapter's stand-in provider, which fails on purpose.
"""
import json

from make_notebooks import REPO, ROOT, SETUP, KEY, FOOTER, SITE, code, header, md, seen

CH, NO, TITLE, SLUG = "6.1-guardrails", "6.1", "Guardrails and graceful failure", "production/guardrails"
MOCK = '{"category": "bug", "priority": "P3"}'


def cells():
    return [
        header(NO, TITLE, CH, SLUG, 15, [
            "The ticket triager from chapter 1.1 works on a good day. Providers hang, get overloaded, rate-limit you and sometimes answer in prose.",
            "Here you run it against a stand-in provider that does all of that on purpose, then add one guard at a time and watch what each one fixes.",
        ], "The main part needs no key."),
        code(SETUP.format(chapter=CH, repo=REPO), fold="Setup: get the code and data (about 10 seconds)"),
        code('''
# Start the stand-in provider in the background. It answers like a model, and on
# some calls it hangs for 45 s, returns 503 or 429, answers in prose or refuses.
import time
PORT = int(os.environ.get("CHAOS_PORT", "8808"))
def start_provider(port=PORT):
    global provider
    try:
        provider.kill()
    except NameError:
        pass
    Path("my_results").mkdir(exist_ok=True)
    provider = subprocess.Popen([sys.executable, "lib/chaos.py", "--port", str(port)],
                                env={**os.environ, "CHAOS_STATS": str(Path("my_results/chaos.json").resolve())})
    time.sleep(1)
    if provider.poll() is not None:
        raise RuntimeError(f"The stand-in provider didn't start; is port {port} in use?")
CHAOS_ENV = {"AAE_UPSTREAM_BASE_URL": f"http://127.0.0.1:{PORT}/v1", "AAE_UPSTREAM_API_KEY": "stand-in",
             "AAE_MODEL": "gemini-3.5-flash-lite"}
def chaos_run(step, n=40):
    start_provider()   # a fresh provider each time, so every step meets the same faults
    r = run(step, "data/test.jsonl", env=CHAOS_ENV, extra=("--limit", str(n)))
    preds = [json.loads(l) for l in open(f"my_results/{step}.test.preds.jsonl")]
    stats = json.load(open("my_results/chaos.json"))
    blank = sum(1 for p in preds if not (p["output"] or {}).get("category"))
    print(f"{step:12} quality {r['quality']:5.1f}   no answer {blank:2}/{n}   slowest {max(p['latency_s'] for p in preds):4.0f}s"
          f"   personal data sent {sum(stats['pii_seen'].values())}")
print("Stand-in provider ready.")
''', fold="The stand-in provider"),
        md('''
## 1. The system as chapter 1.1 left it

One call per ticket, the client's own waiting and retries, and `{}` when the reply isn't JSON. 40 test tickets; this cell takes about two minutes, most of it waiting on hung calls.
'''),
        code('chaos_run("00-naive")'),
        seen("""Every hung call waited until the harness gave up at 30 seconds, and every prose reply became "no answer".
             "Personal data sent" counts emails, phone numbers and card numbers that reached the provider: the customers
             typed them, and we passed them on."""),
        md('''
## 2. One guard at a time

Each step adds one thing to the one before: a 4-second deadline with one more try, then a fallback to chapter 1.1's rules, then a check that the answer is a valid label, then redaction of personal data before the ticket leaves.
'''),
        code('''
for step in ["10-deadline", "11-fallback", "12-validate", "20-redact"]:
    chaos_run(step)
'''),
        seen("""The deadline removes the long waits but not the blanks: a failed call is still no answer. The fallback turns
             those into rough answers, the check catches prose and refusals, and redaction takes personal data to zero
             without moving quality, because no label depends on an email address."""),
        md('''
## 3. How often this happens for real (no key)

The stand-in's failure rates are ours. Here are the slow calls in the Handbook's own scheduled runs on the real Gemini free tier, one line per run.
'''),
        code('''
d = json.load(open("results/real-runs.json"))
stalled = [r for r in d["rows"] if r["over_30s"] > r["items"] / 2]
rest = [r for r in d["rows"] if r not in stalled]
n, a, b = (sum(r[k] for r in rest) for k in ("items", "over_10s", "over_30s"))
print(f"{len(rest)} runs, {n:,} calls: {a} over 10 s ({a / n:.1%}), {b} over 30 s ({b / n:.1%}); "
      f"{sum(1 for r in rest if r['over_30s'])} of the runs had at least one call over 30 s")
for r in stalled:
    print(f"Stalled: {r['file']}, {r['over_30s']} of {r['items']} calls over 30 s")
'''),
        seen("""Slow calls are rare but not rare enough: about 1 in 100 took over 30 seconds, and nearly half the runs had at least one.
             One step stalled almost completely (Gemini 3.6 Flash on its free tier, in chapter 2.2). That's the case a
             deadline and a fallback are for."""),
        md('''
## 4. On the real model (optional, free key)

Ten tickets through step 20 on the real model: on a good day the guards should change nothing.
'''),
        code(KEY.replace("MOCK_REPLY", repr(MOCK))),
        code('''
if MODEL_ENV:
    r = run("20-redact", "data/test.jsonl", env=MODEL_ENV, extra=MODEL_EXTRA + ("--limit", "10", "--budget", "0.05"))
    print(f"quality {r['quality']:.1f} on 10 tickets, p95 {r['p95_latency_s']:.2f}s, ${r['cost_per_1k_usd']:.3f} per 1,000")
else:
    print("No key: the chapter shows the saved run.")
'''),
        seen("""Ten tickets are enough to see the guards don't break anything; the chapter's 200-ticket run is the number to
             trust for quality."""),
        code('''
try:
    provider.kill()
except NameError:
    pass
''', fold="Stop the stand-in provider"),
        md(f'''
Back to [the Handbook]({SITE}/).
'''),
        md(FOOTER.format(title=TITLE, no=NO, url=f"{SITE}/{SLUG}/")),
    ]


def main():
    nb = {"cells": cells(), "metadata": {"colab": {"provenance": []},
                                         "kernelspec": {"display_name": "Python 3", "name": "python3"},
                                         "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 0}
    out = ROOT / "chapters" / CH / "notebook.ipynb"
    out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
    print(out.relative_to(ROOT), len(nb["cells"]), "cells")


if __name__ == "__main__":
    main()
