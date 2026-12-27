# 1.1 Your first eval set in an afternoon

Build 50 labelled examples, find out that your triage feature scores 54 and not the 74 your generated test set says, then fix it step by step, and learn which numbers to trust.

> **Draft, not published.** Every number below is measured and reproducible: steps 0 to 2 with `run_all.sh`, step 10 with `run_model.sh` on Gemini 3.5 Flash-Lite (free tier) on 27 December 2026.

## 1. The task

> Support at Larkspur, a project-management app, labels every ticket with a
> category and a priority so outages don't wait behind feature ideas. The
> labelling is done by keyword rules today. The dashboard says the rules are
> "about 75% right", but agents keep fixing labels by hand. Find out how good
> the triage really is, and make it better. Done means a number you'd bet on.

This is the same feature as **Brief #0: Support ticket triage**, with the same rules (`LABELS.md`) and the same scorer (`score.py`).

## 2. Run it

From a clone of this repo (the harness is in `harness/`, standard library only):

```bash
cd chapters/1.1-first-eval-set
./run_all.sh
```

That reruns steps 0 to 2 on every set in a few seconds and prints the numbers behind parts 4 and 5. Only step 10 needs an API key.

Two helper tools, both standard library only:

```bash
python tools/failures.py data/first50.jsonl results/00-keyword.first50.preds.jsonl    # what it got wrong, by trap
python tools/bootstrap.py data/first50.jsonl results/00-keyword.first50.preds.jsonl   # how much the score could move by chance
```

## 3. The eval sets

Three sets, and the point of the chapter is how differently they judge the same code.

| Set | Size | Where it came from | Used for |
|---|---|---|---|
| `test.jsonl` | 200 | `generate.py`, seed `ch11-test` | The "dashboard" number |
| `first50.jsonl` | 50 | Hand-written by the editors in one sitting (`tools/first50_source.py`) | Error analysis: we read every failure |
| `holdout30.jsonl` | 30 | Hand-written **after** step 2 was frozen (`tools/holdout30_source.py`) | The honest number. Never read while changing code |

- **Source and licence:** all synthetic. Larkspur and every customer are made up. No real personal data. CC BY 4.0 like the rest of the Handbook.
- **Metric:** quality = 60% category macro-F1 + 40% priority score (1 point exact, half a point one level off), 0 to 100. Same as Brief #0.
- **No leaks:** the holdout was written after the last rule change, and no solution was run on it until the table below.

### How we built the first 50, in about two hours

1. **Write like real customers, not like your templates.** Short chat messages with no capitals, polite emails, angry subject lines, typos. We set a rule: never reuse a sentence shape from `generate.py`.
2. **Cover every label.** 6 outages, 12 bugs (6 blocking), 8 billing (3 blocking), 8 sign-in (3 blocking), 8 how-to, 8 feature requests. Every plan appears for every category that depends on it.
3. **Plant the traps on purpose.** We tagged each ticket with the trap it tests: 15 use none of the obvious keywords, 6 read like "how do I" but aren't how-tos, 5 sound calm but are urgent, 5 sound angry but are minor, 2 add a second topic with "also".
4. **Label by the written rules, not by feel.** Each ticket in `tools/first50_source.py` carries a "why" note naming the rule that decides it ("lost data, enterprise" means P1). Where two of us disagreed, we changed the rules text or dropped the ticket, never the label alone.
5. **Freeze it.** Commit the file. From here on it's read-only.

## 4. Baseline numbers

**Step 0** is what runs in production: keyword lists for category, and priority from the category alone (`solutions/00-keyword`). No model, so cost is $0 and latency is under a millisecond.

| Step 0 on... | Quality | Category F1 | Priority | 95% interval |
|---|---|---|---|---|
| Generated test (200) | **74.0** | 77.6 | 68.8 | 69.1 to 78.4 |
| First 50 | **54.0** | 48.7 | 62.0 | 44.5 to 62.7 |
| Holdout 30 | **48.0** | 37.9 | 63.3 | 35.7 to 57.4 |

The dashboard's "about 75%" is real, but only on tickets made from the same templates the keywords were written for.

`tools/failures.py` on the first 50 shows why. The biggest groups:

- **No keyword at all (12 wrong):** "can't log in", "Is there a discount if we pay for the year", "make a task come back every Monday". The rules fall through to `bug`.
- **Urgent tickets marked P3 (17 wrong, 12 of them not outages):** step 0 never gives P1 or P2 except for outages it recognises. "Yesterday's comments on 30 tasks have disappeared" from an enterprise customer is P1 by the runbook.
- **Outages missed (5 of 6):** "None of our 40 field staff can sync", "our entire office has been unable to reach the app", "every request returns a 500 error". No word on the outage list.

## 5. Improvements, one at a time

### 5.1 Priority follows the runbook

The runbook says priority depends on whether the customer is blocked and on their plan. Step 0 ignored both. Step 1 adds a list of "blocking" signs (lost, gone, can't save, charged twice, locked, suspended) and applies the plan rule. Categories are unchanged. Code: `solutions/01-priority-rules`.

| Step 1 | Quality | Category F1 | Priority |
|---|---|---|---|
| Generated test | **80.8** (+6.8) | 77.6 | 85.8 |
| First 50 | **58.8** (+4.8) | 48.7 | 74.0 |
| Holdout 30 | **52.0** (+4.0) | 37.9 | 73.3 |

Priority went up by 10 to 17 points on every set. Quality moved less because category, 60% of the score, didn't change.

### 5.2 Fix the category with what the failures taught us

Three changes, each from a failure group above (`solutions/02-topic-and-features`):

- Only the first topic counts: cut the text at "also".
- "How do I turn on Gantt view" is a feature request, because Larkspur has no Gantt view. We check against the runbook's list of features Larkspur doesn't have.
- Billing and sign-in stay billing and sign-in even when phrased "how do I", and we added the words real customers used: receipt, VAT, discount, upgrade, SSO, authenticator.

| Step 2 | Quality | Category F1 | Priority |
|---|---|---|---|
| Generated test | **94.4** (+13.6) | 93.1 | 96.3 |
| First 50 | **92.4** (+33.6) | 92.0 | 93.0 |
| Holdout 30 | **73.6** (+21.6) | 67.1 | 83.3 |

This is the most important table in the chapter. On the first 50, step 2 looks nearly done: 92.4. On the holdout it's 73.6. **The 18.8-point gap is what tuning on the failures you read costs you.** We wrote every new keyword while looking at those 50 tickets, so of course they pass. The holdout, written afterwards, still trips on "how do I change the card on file" (billing), "how do I log hours" (a feature Larkspur doesn't have) and "isn't loading for anyone at our Berlin or Austin sites" (an outage with none of our outage words).

### 5.3 One prompt with the rules

Step 10 sends the ticket and the full runbook (`LABELS.md`) to a model and asks for JSON (`solutions/10-llm-prompt`, the same as the Brief #0 starter). No examples, no tuning: we wrote the prompt once and ran it. To rerun it, set your key and model at the top of `run_model.sh` and run `./run_model.sh`; a free Gemini key is enough. On Google's free tier it cost us nothing; the table shows list price.

| Step 10, Gemini 3.5 Flash-Lite | Quality | Category F1 | Priority | Cost per 1,000 tickets | p95 |
|---|---|---|---|---|---|
| Generated test | **95.0** | 97.7 | 91.0 | $0.22 | 2.6 s |
| First 50 | **94.4** | 95.9 | 92.0 | | |
| Holdout 30 | **89.4** | 91.2 | 86.7 | | |

Model scores move a little from run to run: the same step in this chapter's Colab notebook, rerun on the same day, scored 90.7 on the holdout.

Set side by side with our best rules (step 2):

| Set | Step 2, rules | Step 10, one prompt |
|---|---|---|
| First 50 (the set we read) | 92.4 | 94.4 |
| Holdout 30 (the set we didn't) | 73.6 | **89.4** |
| Gap | 18.8 points | 5.0 points |

The model closes most of the gap. Rules overfit to the examples you read; a model following the written runbook isn't tuned to any set. The 5 points that are left sit well inside the noise: on 30 tickets, step 10's 95% interval runs from 77.5 to 96.7.

Where it still goes wrong is worth reading (`tools/failures.py` on the holdout): 8 of 30 tickets have a mistake, and 6 of the 8 are the same mistake. **The model over-escalates priority.** A typo in a tooltip, a laggy checkbox animation and "how do I change the card on file" all came back P2, though the runbook says non-blocking problems are P3. The rule is in the prompt; the model weighs "something is wrong" more heavily than "nobody is blocked". That points to the next change: one example of a P3 in the prompt, or a separate question just for "is anyone blocked?". Measure it on a fresh holdout: we've now read this one's failures, so it can no longer give an honest number (part 6, point 2).

One holdout ticket it got "wrong" is h14 ("since your SSO change this morning, none of our staff can sign in"), which we labelled outage after a ten-minute argument (part 6). The model said account access. Some of what looks like model error is label ambiguity, and a model is a good way to find it.

## 6. What went wrong, and the mistakes that make eval numbers lie

**Our own failures:**

- **"We need" made data loss a feature request.** We added "we need" to the feature-request phrases because of f49 ("We absolutely need a Gantt view"). It turned f07, "Yesterday's comments have disappeared. We need them back", into a P4 feature request. A rule written for one ticket broke another.
- **"Twice" made a sound glitch urgent.** "Charged twice" is a blocking billing problem, so "twice" went on the blocking list. "The notification sound plays twice" became P2.
- **"Everyone" made a sign-out question an outage.** "Can we force everyone to sign out?" matched our new outage words.
- **We argued about h14.** "None of our staff can sign in since your SSO change": outage (everyone is down) or sign-in problem? The runbook says outage means "down for many users at once", so we labelled it outage. Two editors disagreed for ten minutes. If people disagree, the runbook needs a sentence, not the label.

**Mistakes that make eval numbers lie, with our numbers:**

1. **Testing on what you built from.** Step 0 scores 74 on generated tickets and 54 on hand-written ones. If your eval set comes from the same templates, prompts or users your system was built for, it flatters you.
2. **Tuning on your eval set.** Step 2 scores 92.4 on the set we read and 73.6 on one we didn't. Keep a holdout you never look at, and replace it once you've read its failures or used it for more than a few decisions.
3. **Trusting small sets too much.** On 30 tickets, step 2's 95% interval runs from 61.9 to 84.8, a 23-point spread. Two solutions 5 points apart on 30 examples may not be different at all. Run `tools/bootstrap.py` before you claim a win.
4. **One number hiding a broken class.** Plain accuracy can look fine while a small category is mostly wrong. Macro-F1 weights every category equally, and we report priority separately, so a broken class shows up.
5. **Labels by feel.** If the label depends on who labelled it, the eval measures the labeller. Write the rule next to the example.

## 7. Your turn

Write 20 new tickets in voices we didn't use (a non-native speaker, a forwarded email chain, a ticket in a bulleted list), label them with `LABELS.md`, and run step 2 on them. Then change one rule to fix your worst failure and check it didn't break the holdout.

This prepares you for **Brief #0: Support ticket triage**: the hidden set there is generated, so remember part 6, point 1.

## 8. Last tested

```
Last tested: 27 December 2026
Models: none for steps 0 to 2 (rules only); gemini-3.5-flash-lite (Google free tier, temperature 0) for step 10
Costs at list price ($0.30 in, $2.50 out per million tokens); on the free tier we paid nothing
Harness: copy in harness/ (see harness/VERSION)
Results: results/*.json and results/*.preds.jsonl in this folder
```

Written by the editors.
