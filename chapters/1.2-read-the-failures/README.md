# 1.2 Read the failures first

Read every wrong answer before you change anything, sort them into groups, and fix the biggest group first. Here 33 of 40 failures turn out to be one mistake, and 5 more aren't the model's fault at all.

> **Draft, not published.** Sections 3 and 4 are measured and reproducible with `run_all.sh` (no key), from chapter 1.1's saved model run. Sections 5 and 6 need `run_model.sh` on Gemini 3.5 Flash-Lite (free tier).

## 1. The task

> Chapter 1.1 ended with one prompt that triages Larkspur's support tickets
> far better than the keyword rules: 95.0 on generated tickets, 94.4 on the
> first 50 hand-written ones. The support lead asks what it would take to get
> the rest right. Find out what the remaining mistakes are, fix the ones that
> matter, and show that the fix works on tickets nobody has read. Done means
> one change, measured, and a list of what's left.

The data, rules (`LABELS.md`) and scorer are chapter 1.1's, the same as **Brief #0: Support ticket triage**.

## 2. Run it

From a clone of this repo (the harness is in `harness/`, standard library only):

```bash
cd chapters/1.2-read-the-failures
./run_all.sh          # sections 3 and 4, no key, a few seconds
./run_model.sh        # sections 5 and 6, needs your key, about 280 calls
```

## 3. Read every failure, before you count anything

The temptation after a score is to guess the problem and start editing the prompt. Error analysis is slower and almost always faster overall: look at each wrong answer, write down what went wrong in your own words, and only then sort the notes into groups.

`tools/failure_sheet.py` writes one row per failure to a spreadsheet, with empty "note" and "group" columns:

```bash
python tools/failure_sheet.py ../1.1-first-eval-set/data/first50.jsonl \
    ../1.1-first-eval-set/results/10-llm-prompt.first50.preds.jsonl my_results/first50_failures.csv
```

Three rules that keep this honest:

1. **Write the note before the group.** "Typo in a translation, model called it P2" is a note. "Priority" is a group. If you name groups first, every failure gets squeezed into the first group you thought of.
2. **Read the input, not just the two labels.** Half the time the reason is in the wording: an angry subject line, a second topic, a word the rules don't mention.
3. **Don't read the set you'll measure on.** We read chapter 1.1's generated test set and its first 50 tickets. Its 30-ticket holdout was read at the end of chapter 1.1, so it can't give an honest number any more; section 5 uses 30 new tickets instead.

## 4. What the failures are

Chapter 1.1's step 10 got 40 of 250 tickets wrong (32 of the 200 generated, 8 of the first 50). After a note on each, they fell into four groups. `tools/groups.py` counts them the same way:

| Group | Failures | Share | Example |
|---|---|---|---|
| Priority one level too high, category right | 33 | 82% | "The password reset email takes ages to arrive. It came after 20 minutes", free plan: P2, should be P3 |
| Bug called an outage | 5 | 12% | "Saving any task fails with 'Error 500'. Nobody here can save anything": outage, should be bug |
| Sign-in question called a feature request | 1 | 2% | "Is there a way to use an authenticator app instead of SMS codes?" |
| How-to called a feature request | 1 | 2% | "I'd like to add a 'client name' column to my tasks. Possible?" |

Three things the notes showed that the scores didn't:

- **The big group is one misunderstanding.** In all 33, the model treated a small problem as blocking: a slow email, a laggy dropdown, a question about invoices, an angry message about a cosmetic glitch. The runbook defines "blocking" in one sentence; the model mostly didn't apply it. Every wrong priority was too high, none too low.
- **The bug-or-outage group is our fault, not the model's.** All 5 are the same generated ticket: one feature fails for everyone at one company. The rules say an outage is "down for many users at once" and a bug is "wrong for this customer", which doesn't settle a whole company. Our generator draws the line at the whole app versus one feature, but the runbook never says so, and chapter 1.1's own holdout labels three coworkers with a frozen app as an outage. A clearer rule fixes this group; a better prompt can't. We've noted the wording change for Brief #0's editors.
- **The small groups aren't worth a change yet.** Two tickets, two different reasons. Fixing them first would mean prompt edits that might move the other 248 tickets, for at most 2 tickets.

So the plan is to fix the priority group, and nothing else.

## 5. Fix the biggest group: let code apply the table

Step 11 (`solutions/11-decide-priority-in-code`) changes what we ask. The model no longer picks a priority. It gives the category and answers one yes-or-no question, "is this blocking?", with the runbook's definition and the cases that are *not* blocking spelled out. Code then applies LABELS.md's priority table exactly: outage P1, feature request P4, how-to by plan, and blocking or not by plan for the rest. Before running it, we checked that the table in code can produce every label in all four sets (`0` mismatches), so any remaining priority error is the model's answer to "blocking?", not the table.

It also caps the answer at 64 tokens, as chapter 0.2 recommends.

<!-- MEASURE: fill from results/*.json after run_model.sh -->

| Step | Fresh 30 (never read) | First 50 (read) | Generated 200 (read) | Cost per 1,000 | p95 |
|---|---|---|---|---|---|
| Step 10, one prompt | {q10f} | 94.4 | 95.0 | {c10} | {p10} |
| Step 11, blocking in code | **{q11f}** | {q11a} | {q11t} | {c11} | {p11} |

{One paragraph: what changed, whether the gain on the fresh 30 is bigger than chance (tools/bootstrap from 1.1), what it cost.}

## 6. Check the fix didn't break something else

{Run tools/groups.py on step 11's failures: did "priority too high" shrink, and did "priority too low" appear? Fill from results.}

## 7. What went wrong

- **We almost measured on a spent set.** The first plan was to report step 11 on chapter 1.1's 30-ticket holdout. But that chapter's last step prints the holdout's failures, so anyone who ran it, us included, has read them. We wrote 30 new tickets (`tools/fresh30_source.py`) and labelled them before any step in this chapter ran on them.
- **One of our new tickets had the same flaw as the generator.** Our first draft of ticket f19 ("no email notifications have gone out to any of our 400 users") is exactly the bug-or-outage case from section 4. We rewrote it so the problem is clearly across customers, because a fresh set shouldn't test a rule we know is unclear.

## 8. Your turn

Run `tools/failure_sheet.py` on your own system's failures, or on step 11's, and fill in the note column before the group column. Then count. If your biggest group is more than half the failures, fix only that; if no group is bigger than a quarter, read more failures before changing anything. This prepares you for **every brief**, and for the write-up, where "what we got wrong and why" is a scored part.

## 9. Last tested

```
Last tested: 27 December 2026 (sections 3 and 4)
Models: gemini-3.5-flash-lite (Google free tier, temperature 0), chapter 1.1's step 10 results for sections 3 and 4
Harness: copy in harness/ (see harness/VERSION)
Results: results/*.json in this folder; chapter 1.1's results/ for sections 3 and 4
```

Written by the editors.
