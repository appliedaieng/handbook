# 1.2 Read the failures first

Read every wrong answer before you change anything, sort them into groups, and fix the biggest group first. Here 33 of 40 failures turn out to be one mistake, and 5 more aren't the model's fault at all.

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

| Step | Fresh 30 (never read) | First 50 (read) | Generated 200 (read) | Cost per 1,000 | p95 |
|---|---|---|---|---|---|
| Step 10, one prompt | 92.8 | 94.4 | 95.0 | $0.22 | 8.6 s |
| Step 11, blocking in code | **100.0** | 97.2 | 99.7 | $0.24 | 5.5 s |

On the 30 tickets nobody had read, step 10 got 7 wrong, and 6 of those were the same mistake as before: a priority one level too high ("the search box loses my text when I switch tabs" called P2 when the runbook says P3). Step 11 got all 30 right. Thirty tickets is a small set: `tools/bootstrap.py` from chapter 1.1 puts step 10's score anywhere from 86.6 to 98.0. Step 11's 100 is above even the top of that range, and it gained on the two sets we had read too, 94.4 to 97.2 and 95.0 to 99.7, so the gain is real, not luck. It cost about 8% more per ticket, because the answer now carries one more field, and it was faster at the slow end: p95 fell from 8.6 to 5.5 seconds. Measured on 29 and 30 December 2026 with Gemini 3.5 Flash-Lite on the free tier.

## 6. Check the fix didn't break something else

A fix can trade one mistake for another. If the model now says "not blocking" too easily, a new group appears: priority too **low**. `tools/groups.py` on step 11's answers for all 280 tickets:

| Group | Step 10 (250 tickets, chapter 1.1) | Step 11 (280 tickets) |
|---|---|---|
| Priority too high | 33 | 0 |
| Priority too low | 0 | 0 |
| Bug called an outage | 5 | 1 |
| Category mix-ups between how-to, sign-in and feature request | 2 | 2 |

The big group is gone, and no "too low" group took its place. Three failures are left, each a different reason, so none is worth a change yet. One is the unclear outage rule from section 4, which only a clearer rule fixes. The other two are questions that sound like requests: "I'd like to add a 'client name' column. Possible?" is a how-to, and "Can we force everyone to sign out of all devices?" is a sign-in question. Both were called feature requests.

## 7. What went wrong

- **We almost measured on a spent set.** The first plan was to report step 11 on chapter 1.1's 30-ticket holdout. But that chapter's last step prints the holdout's failures, so anyone who ran it, us included, has read them. We wrote 30 new tickets (`tools/fresh30_source.py`) and labelled them before any step in this chapter ran on them.
- **One of our new tickets had the same flaw as the generator.** Our first draft of ticket f19 ("no email notifications have gone out to any of our 400 users") is exactly the bug-or-outage case from section 4. We rewrote it so the problem is clearly across customers, because a fresh set shouldn't test a rule we know is unclear.

## 8. Your turn

Run `tools/failure_sheet.py` on your own system's failures, or on step 11's, and fill in the note column before the group column. Then count. If your biggest group is more than half the failures, fix only that; if no group is bigger than a quarter, read more failures before changing anything. This prepares you for **every brief**, and for the write-up, where "what we got wrong and why" is a scored part.

## 9. Last tested

```
Last tested: 30 December 2026 (sections 5 and 6); 27 December 2026 (sections 3 and 4)
Models: gemini-3.5-flash-lite (Google free tier, temperature 0); sections 3 and 4 read chapter 1.1's step 10 results
Harness: copy in harness/ (see harness/VERSION)
Results: results/*.json in this folder; chapter 1.1's results/ for sections 3 and 4
```

Written by the editors.
