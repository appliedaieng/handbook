"""Write one Colab notebook per live chapter: chapters/<chapter>/notebook.ipynb.

    python tools/make_notebooks.py

Each notebook clones this repo, runs the chapter's steps with the harness and
shows the numbers next to the ones the chapter reports. Model steps ask for the
reader's own free Gemini key (Colab Secrets or a hidden prompt, never saved) and
are skipped without one. Standard library only; notebooks are saved without outputs.

Tests: AAE_HANDBOOK_DIR=<this repo> AAE_NOTEBOOK_MOCK=1 runs them offline
(model cells use the harness's fake model, so their numbers mean nothing).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "appliedaieng/handbook"
SITE = "https://appliedaiengineer.ai/handbook"


def colab_url(chapter):
    return f"https://colab.research.google.com/github/{REPO}/blob/main/chapters/{chapter}/notebook.ipynb"


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(True)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": text.strip("\n").splitlines(True)}


SETUP = '''
# Setup: get the Handbook's code and data (about 10 seconds, nothing to install)
import json, os, subprocess, sys
from pathlib import Path

CHAPTER = "{chapter}"
root = Path(os.environ.get("AAE_HANDBOOK_DIR", "/content/handbook" if Path("/content").exists() else "handbook")).resolve()
if not (root / "harness").exists():
    subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/{repo}", str(root)], check=True)
os.chdir(root / "chapters" / CHAPTER)
os.environ["PYTHONPATH"] = str(root / "harness")

def sh(*cmd, env=None, quiet=False):
    """Run a command from the chapter folder and print what it prints."""
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env={{**os.environ, **(env or {{}})}})
    if not quiet:
        print(p.stdout, end="")
    if p.returncode:
        print(p.stderr[-1500:])
        raise RuntimeError("command failed")

def run(step, data, brief=".", solutions="solutions", env=None, extra=()):
    """Score one step on one data set with the harness; returns the result as a dict."""
    out = Path("my_results") / f"{{step}}.{{Path(data).stem}}"
    out.parent.mkdir(exist_ok=True)
    sh(sys.executable, "-m", "aae", "run", "--brief", brief, "--submission", f"{{solutions}}/{{step}}",
       "--data", data, "--json", f"{{out}}.json", "--preds", f"{{out}}.preds.jsonl", *extra, env=env, quiet=True)
    return json.load(open(f"{{out}}.json"))

print("Ready:", Path.cwd())
'''

KEY = '''
# Your own free Gemini key. Get one at https://aistudio.google.com/apikey
# Best: add it in Colab's Secrets panel (key icon, left) as GEMINI_API_KEY.
# Otherwise paste it below; it stays in this session's memory and is never saved or printed.
import getpass
MODEL_ENV, MOCK = None, bool(os.environ.get("AAE_NOTEBOOK_MOCK"))
key = ""
if not MOCK:
    try:
        from google.colab import userdata
        key = userdata.get("GEMINI_API_KEY") or ""
    except Exception:
        pass
    if not key:
        key = getpass.getpass("Paste your Gemini key, or press Enter to skip the model steps: ").strip()
if key or MOCK:
    MODEL_ENV = {"AAE_UPSTREAM_API_KEY": key or "mock",
                 "AAE_UPSTREAM_BASE_URL": "https://generativelanguage.googleapis.com/v1beta/openai",
                 "AAE_MODEL": "gemini-3.5-flash-lite",
                 "AAE_MIN_INTERVAL_S": "0" if MOCK else "4.5"}  # stays under the free tier's per-minute limit
MODEL_EXTRA = ("--mock", "--mock-reply", MOCK_REPLY) if MOCK else ()
del key
print("Model steps:", "on" if MODEL_ENV else "skipped (no key): the chapter's saved results are shown instead")
'''

FOOTER = '''
---
Text CC BY 4.0, code MIT. Cite: appliedaiengineer.ai editors (2026). "{title}." *The appliedaiengineer.ai Handbook*, chapter {no}. {url}
'''


def header(no, title, chapter, slug, minutes, body):
    return md(f'''
# {no} {title}

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({colab_url(chapter)})

The runnable companion to [chapter {no} of the appliedaiengineer.ai Handbook]({SITE}/{slug}/). {body}

About {minutes} minutes. Run the cells from top to bottom (Shift+Enter). Nothing to install, and every number is checked against the one the chapter reports.
''')


def ch01():
    ch, no, title, slug = "0.1-the-job", "0.1", "What an applied AI engineer actually does", "start-here/the-job"
    cells = [
        header(no, title, ch, slug, 5, "Two parts of the loop you can run in a minute: what the eval set does to your score, and what a model call costs before you build it. No key needed."),
        code(SETUP.format(chapter=ch, repo=REPO)),
        md('''
## 1. The eval set decides what you believe

The keyword rules that run in production at Larkspur, scored on three sets from chapter 1.1. The chapter reports **74.0** on generated tickets, **54.0** on 50 hand-written ones and **48.0** on the 30-ticket holdout.
'''),
        code('''
os.chdir("../1.1-first-eval-set")
for data, chapter_says in [("test", 74.0), ("first50", 54.0), ("holdout30", 48.0)]:
    r = run("00-keyword", f"data/{data}.jsonl")
    print(f"{data:<10} quality {r['quality']:5.1f}   (chapter: {chapter_says})")
os.chdir("../0.1-the-job")
'''),
        md('''
## 2. Price a model call before you build it

The Brief #0 starter prompt sends the whole runbook plus the ticket. Count the characters, divide by about 4 for tokens, multiply by the listed price. The chapter's estimates: **$0.063** per 1,000 tickets for a small model, **$1.26** for a mid-size one, and **$0.21** at Gemini 3.5 Flash-Lite's price (the gateway measured $0.22).
'''),
        code('''
for name, price_in, price_out in [("small model", 0.10, 0.50), ("mid-size model", 2.00, 10.00), ("Gemini 3.5 Flash-Lite", 0.30, 2.50)]:
    print(f"## {name}")
    sh(sys.executable, "tools/estimate_cost.py", "../1.1-first-eval-set/data/test.jsonl", price_in, price_out)
'''),
        md('''
## Your turn

Change the prices above to a model you use, and the volume to your product's. Then write the ticket for one AI feature you use every week: input, output, what "right" means in one sentence, a speed limit and a cost limit.

Next: [1.1 Your first eval set in an afternoon](https://colab.research.google.com/github/appliedaieng/handbook/blob/main/chapters/1.1-first-eval-set/notebook.ipynb).
'''),
        md(FOOTER.format(title=title, no=no, url=f"{SITE}/{slug}/")),
    ]
    return ch, cells


def ch11():
    ch, no, title, slug = "1.1-first-eval-set", "1.1", "Your first eval set in an afternoon", "evals/first-eval-set"
    cells = [
        header(no, title, ch, slug, 15, "You'll score Larkspur's ticket triage on three eval sets, read its failures, fix it in two steps, see how much a score moves by chance, and try one prompt on a model (free key, optional)."),
        code(SETUP.format(chapter=ch, repo=REPO)),
        md('''
## 1. Three eval sets

Same rules (`LABELS.md`), same scorer, three sources: 200 tickets from a generator, 50 written by hand like real customers, and 30 more written later and never read while changing code (the holdout). Compare the voices:
'''),
        code('''
def rows(name):
    return [json.loads(l) for l in open(f"data/{name}.jsonl")]

for name in ["test", "first50", "holdout30"]:
    r = rows(name)
    print(f"{name}: {len(r)} tickets. e.g. {r[3]['input']['body'][:110]!r} -> {r[3]['expected']}")
'''),
        md('''
## 2. Step 0: the keyword rules in production

The chapter reports **74.0** on generated tickets, **54.0** on the first 50 and **48.0** on the holdout. Quality is 60% category macro-F1 plus 40% priority, 0 to 100.
'''),
        code('''
CHAPTER_SAYS = {("00-keyword", "test"): 74.0, ("00-keyword", "first50"): 54.0, ("00-keyword", "holdout30"): 48.0,
                ("01-priority-rules", "test"): 80.8, ("01-priority-rules", "first50"): 58.8, ("01-priority-rules", "holdout30"): 52.0,
                ("02-topic-and-features", "test"): 94.4, ("02-topic-and-features", "first50"): 92.4, ("02-topic-and-features", "holdout30"): 73.6}

def table(step):
    for data in ["test", "first50", "holdout30"]:
        r = run(step, f"data/{data}.jsonl")
        print(f"{step:<22} {data:<10} quality {r['quality']:5.1f}  category F1 {r['category_macro_f1']:5.1f}  "
              f"priority {r['priority_score']:5.1f}   (chapter: {CHAPTER_SAYS[(step, data)]})")

table("00-keyword")
'''),
        md('''
## 3. Read the failures

Error analysis in one command: every ticket step 0 got wrong on the first 50, grouped by the trap it tests. The chapter counts 35 of 50 wrong.
'''),
        code('''
sh(sys.executable, "tools/failures.py", "data/first50.jsonl", "my_results/00-keyword.first50.preds.jsonl")
'''),
        md('''
## 4. Two fixes, one at a time

Step 1 makes priority follow the runbook. Step 2 fixes the category with what the failures taught us. Watch the first 50 and the holdout drift apart: **92.4** on the set we read, **73.6** on the one we didn't.
'''),
        code('''
table("01-priority-rules")
table("02-topic-and-features")
'''),
        md('''
## 5. How much of that is chance?

On 30 tickets a score can move a lot by luck. The chapter's 95% interval for step 2 on the holdout runs from **61.9 to 84.8**.
'''),
        code('''
sh(sys.executable, "tools/bootstrap.py", "data/holdout30.jsonl", "my_results/02-topic-and-features.holdout30.preds.jsonl")
'''),
        md('''
## 6. One prompt with the rules (optional, free key)

Step 10 sends the ticket and the full runbook to Gemini 3.5 Flash-Lite and asks for JSON. We run it on the 30-ticket holdout only: 30 calls, about 3 minutes on the free tier. The chapter reports **89.4**, against 73.6 for the best rules. Your number may differ by a point or two, because models change.
'''),
        code(KEY.replace("MOCK_REPLY", "'{\"category\": \"bug\", \"priority\": \"P3\"}'")),
        code('''
if MODEL_ENV:
    r = run("10-llm-prompt", "data/holdout30.jsonl", env=MODEL_ENV, extra=MODEL_EXTRA)
    preds = "my_results/10-llm-prompt.holdout30.preds.jsonl"
    print(f"Your run: quality {r['quality']:.1f}, ${r['cost_per_1k_usd']:.2f} per 1,000 tickets at list price, p95 {r['p95_latency_s']:.1f} s")
else:
    preds = "results/10-llm-prompt.holdout30.preds.jsonl"
    print("The chapter's run: quality", json.load(open("results/10-llm-prompt.holdout30.json"))["quality"])
sh(sys.executable, "tools/failures.py", "data/holdout30.jsonl", preds)
'''),
        md('''
Reading those failures spends the holdout: from here on it can't give you an honest number, so the next change needs fresh tickets.

## Your turn

Write five tickets in voices we didn't use (a non-native speaker, a forwarded email chain, a bulleted list), label them by `LABELS.md`, and score step 2 on them. Categories: `billing`, `bug`, `account_access`, `feature_request`, `how_to`, `outage`. Priorities: `P1` to `P4`.
'''),
        code('''
mine = [
    # (subject, body, plan: free/team/business/enterprise, channel: email/chat, category, priority)
    ("Fwd: Fwd: invoice", "---------- Forwarded message ---------- We were billed for 12 seats but have 9 users.", "team", "email", "billing", "P3"),
    # add your own here
]
with open("data/mine.jsonl", "w") as f:
    for i, (subject, body, plan, channel, category, priority) in enumerate(mine):
        f.write(json.dumps({"id": f"m{i:02}", "input": {"subject": subject, "body": body, "customer_plan": plan, "channel": channel},
                            "expected": {"category": category, "priority": priority}, "meta": {}}) + "\\n")
r = run("02-topic-and-features", "data/mine.jsonl")
print("Step 2 on your tickets: quality", r["quality"])
sh(sys.executable, "tools/failures.py", "data/mine.jsonl", "my_results/02-topic-and-features.mine.preds.jsonl")
'''),
        md('''
This prepares you for **Brief #0: Support ticket triage**. Its hidden set is generated, so remember section 2.

Next: [1.3 LLM-as-judge without fooling yourself](https://colab.research.google.com/github/appliedaieng/handbook/blob/main/chapters/1.3-llm-as-judge/notebook.ipynb).
'''),
        md(FOOTER.format(title=title, no=no, url=f"{SITE}/{slug}/")),
    ]
    return ch, cells


def ch13():
    ch, no, title, slug = "1.3-llm-as-judge", "1.3", "LLM-as-judge without fooling yourself", "evals/llm-as-judge"
    cells = [
        header(no, title, ch, slug, 15, "You'll check three judges that use no model against 53 hand-labelled support drafts, see why agreement alone lies, measure length bias, and run a model judge (free key, optional)."),
        code(SETUP.format(chapter=ch, repo=REPO)),
        md('''
## 1. Drafts with known flaws

A judge is a classifier, so it needs labelled examples. For each customer question there are up to five drafts: A correct and short, B the same padded with pleasantries, C short with one wrong fact, D no answer or an invented step, E padded with a wrong fact buried in it.
'''),
        code('''
drafts = [json.loads(l) for l in open("data/replies.jsonl")]
q = drafts[0]["meta"]["topic"]
print("Question:", drafts[0]["input"]["question"], "\\n")
for d in drafts:
    if d["meta"]["topic"] == q:
        print(f"{d['meta']['kind']} ({d['expected']['verdict']}, {d['meta']['words']} words): {d['input']['reply'][:140]}")
'''),
        md('''
## 2. Three judges with no model

The chapter reports agreement, catch rate (bad drafts it fails) and Cohen's kappa (agreement corrected for chance): pass everything **45.3% / 0% / 0.00**, pass if 40 words or more **67.9% / 82.8% / 0.34**, pass if most words appear in the article **56.6% / 62.1% / 0.12**.
'''),
        code('''
def show(name, r):
    catch = "n/a" if r.get("catch_rate") is None else f"{r['catch_rate']:.1f}%"
    print(f"{name:<16} agreement {r['quality']:5.1f}%  catch {catch:>6}  kappa {r['kappa']:+.2f}")

for step in ["00-always-pass", "01-length", "02-word-overlap"]:
    show(step, run(step, "data/replies.jsonl"))
'''),
        md('''
A judge that reads nothing but the word count agrees two times in three. The bias tool shows why: it passes every padded draft and no short one, right or wrong.
'''),
        code('''
sh(sys.executable, "tools/bias.py", "data/replies.jsonl", "my_results/01-length.replies.preds.jsonl")
'''),
        md('''
## 3. A model judge (optional, free key)

Step 10 gives Gemini 3.5 Flash-Lite the rules, the article, the question and the draft, and asks for a pass or fail verdict: 53 calls, about 4 minutes on the free tier. The chapter reports **100%** agreement, no length bias and **$0.14** per 1,000 drafts, which mostly told us the drafts were too easy. Your number may differ slightly, because models change.
'''),
        code(KEY.replace("MOCK_REPLY", "'{\"verdict\": \"pass\"}'")),
        code('''
if MODEL_ENV:
    r = run("10-pass-fail", "data/replies.jsonl", env=MODEL_ENV, extra=MODEL_EXTRA)
    preds = "my_results/10-pass-fail.replies.preds.jsonl"
    show("10-pass-fail", r)
    print(f"${r['cost_per_1k_usd']:.2f} per 1,000 drafts at list price, p95 {r['p95_latency_s']:.1f} s")
else:
    preds = "results/10-pass-fail.preds.jsonl"
    show("10-pass-fail (chapter's run)", json.load(open("results/10-pass-fail.json")))
sh(sys.executable, "tools/bias.py", "data/replies.jsonl", preds)
'''),
        md('''
Optional, about 7 more minutes: step 11 (claims first, verdict in code; the chapter reports **98.1%** at 2.5 times the cost) and step 20 (pairwise, every pair asked both ways; **0 of 24** position flips).
'''),
        code('''
if MODEL_ENV:
    show("11-claims-first", run("11-claims-first", "data/replies.jsonl", env=MODEL_ENV, extra=MODEL_EXTRA))
    r = run("20-pairwise", "data/pairs.jsonl", brief="pairwise", solutions="pairwise/solutions", env=MODEL_ENV,
            extra=("--mock", "--mock-reply", '{"winner": "1"}') if MOCK else ())
    print(f"20-pairwise      agreement {r['quality']:5.1f}%  picked draft 1: {r.get('picked_first')}%")
    sh(sys.executable, "tools/bias.py", "data/pairs.jsonl", "my_results/20-pairwise.pairs.preds.jsonl")
else:
    print("Skipped: no key.")
'''),
        md('''
## Your turn

Add five long drafts with a wrong fact and five short correct ones to `tools/source.py`, so length no longer predicts the label. Run `python tools/source.py`, then rerun the cells in section 2: what happens to the 40-word judge's kappa? Then rerun step 10. If its numbers drop, part of its score came from the set's shape.

This prepares you for **Brief #2** (citation quality, judged by a model checked against editors) and for how brief write-ups are scored.
'''),
        md(FOOTER.format(title=title, no=no, url=f"{SITE}/{slug}/")),
    ]
    return ch, cells


def main():
    for make in (ch01, ch11, ch13):
        ch, cells = make()
        nb = {"cells": cells, "metadata": {"colab": {"provenance": []},
                                           "kernelspec": {"display_name": "Python 3", "name": "python3"},
                                           "language_info": {"name": "python"}},
              "nbformat": 4, "nbformat_minor": 0}
        out = ROOT / "chapters" / ch / "notebook.ipynb"
        out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
        print(out.relative_to(ROOT), len(cells), "cells")


if __name__ == "__main__":
    main()
