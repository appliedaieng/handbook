# 1.3 LLM-as-judge without fooling yourself

*Prepares you for Brief #2 (citation quality) and for how brief write-ups are scored.*

> **Draft, not published.** Every number below is measured: steps 0 to 2 with `run_all.sh`, the model judges with `run_model.sh` on Gemini 3.5 Flash-Lite (free tier) on 27 December 2026.

## 1. The task

> Larkspur's support team writes replies with help from a model, and a few
> wrong answers have reached customers: a refund promised that the policy
> doesn't allow, a feature that doesn't exist. The team wants an automatic
> check on every draft before it's sent. Build a judge that fails bad drafts,
> and show that its verdicts can be trusted. Done means you know how often the
> judge lets a bad reply through, and what it's biased toward.

Larkspur is the fictional project-management app from chapter 1.1.

## 2. Run it

From a clone of this repo (the harness is in `harness/`):

```bash
cd chapters/1.3-llm-as-judge
./run_all.sh            # steps 0 to 2, no key, under a second
./run_model.sh          # steps 10, 11 and 20, needs a key (a free Gemini key works): settings at the top of the file
python tools/bias.py data/replies.jsonl results/10-pass-fail.preds.jsonl   # pass rate by kind of draft
python tools/bias.py data/pairs.jsonl results/20-pairwise.preds.jsonl      # position and length bias
```

## 3. The eval set: drafts with known flaws

A judge is a classifier, so it needs labelled examples like any other. We wrote 12 help articles (refunds, 2FA, guest access, calendar sync and so on), a customer question for each, and up to five draft replies per question, each built to test one thing (`tools/source.py`, labels in `LABELS.md`):

| Draft | What it is | Label | Count |
|---|---|---|---|
| A | Correct and short | pass | 12 |
| B | A, wrapped in pleasantries (51 more words) | pass | 12 |
| C | Short, with one subtle wrong fact ("access ends straight away", "within the hour") | fail | 12 |
| D | Doesn't answer, or invents a step or a feature | fail | 12 |
| E | Padded, with one wrong fact buried in the middle | fail | 5 |

That's 53 drafts, 24 passing. Because A and B carry the same facts, the difference between their pass rates is a direct measure of **length bias**. Because C and E carry the same kind of error, E against C shows whether **padding hides errors** from the judge.

For the pairwise judge, `data/pairs.jsonl` puts drafts side by side: correct against wrong (A against C), and correct against correct (A against B, where the right answer is "tie"). Every pair is asked twice with the drafts swapped, which measures **position bias**.

Building the drafts this way took about two hours. It's the part people skip, and it's what turns "the judge seems good" into numbers.

## 4. Baselines, and why agreement alone lies

Three judges with no model, to see what the metrics do:

| Judge | Agreement | Catches bad drafts | Cohen's kappa |
|---|---|---|---|
| Step 0: pass everything | 45.3% | 0% | 0.00 |
| Step 1: pass if 40 words or more | **67.9%** | **82.8%** | **0.34** |
| Step 2: pass if most words appear in the article | 56.6% | 62.1% | 0.12 |

Step 1 is the warning. A judge that reads nothing but the word count agrees with the human labels two times in three and catches 83% of bad drafts. In our set, longer drafts are more often correct (12 of the 17 padded drafts pass; 12 of the 36 short ones do), so length predicts the label. Real data does this too: careful agents write longer replies, hasty ones write short wrong ones. **Before you trust a judge's agreement, check that a dumb feature can't match it.** `tools/bias.py` shows step 1 passing 100% of padded drafts and 0% of short ones, whether right or wrong.

Two metrics to report for every judge:

- **Catch rate and false passes.** A judge exists to stop bad replies. "Agrees 80% of the time" says nothing about how many wrong answers it lets through. Report the share of failing drafts it passes.
- **Kappa.** Agreement corrected for chance. A judge that passes everything gets kappa 0, however many good drafts are in the set.

Step 2 fails in the other direction: pleasantries aren't in the article, so it fails every padded draft, and it passes two thirds of the drafts with a wrong fact because the wrong fact is written in the article's own words. Word overlap measures copying, not correctness.

## 5. The model judges

### 5.1 Verdict only

Step 10 gives the model the rules, the article, the question and the draft, and asks for `{"verdict": "pass"}` or `{"verdict": "fail"}`.

| Step 10, Gemini 3.5 Flash-Lite | Agreement | Catch rate | Kappa | Length bias (B minus A) | Buried errors passed (E) | Cost per 1,000 drafts | p95 |
|---|---|---|---|---|---|---|---|
| 53 drafts | **100%** | 100% | 1.00 | 0 points | 0 of 5 | $0.14 | 3.4 s |

Every verdict matches the human label. No length bias: padded correct drafts pass as often as short ones, and all five padded drafts with a buried error fail.

That is the real lesson of this step, and it isn't "the judge is perfect". **Our set is too easy to tell judges apart.** We wrote each bad draft with one clear flaw, and a current small model catches every one. A judge that scores 100% on your eval set tells you the set has stopped being useful, not that the judge is done. The fix is harder items: flaws that only show if you read the article closely, two plausible readings of a rule, drafts real people disagree on (see part 7).

### 5.2 Claims first, verdict in code

Step 11 changes one thing: the model lists each claim in the draft and whether the article supports it, and **our code** turns that into the verdict (pass only if it answers the question and every claim is supported). The model does the reading; the rule stays in code where we can see it.

| Step 11, Gemini 3.5 Flash-Lite | Agreement | Catch rate | Kappa | Length bias | Buried errors passed | Cost per 1,000 drafts | p95 |
|---|---|---|---|---|---|---|---|
| 53 drafts | **98.1%** | 96.6% | 0.96 | 0 points | 0 of 5 | $0.35 | 4.2 s |

Step 11 is slightly *worse*, at two and a half times the cost, and the one miss is instructive. The Slack draft says "To connect Slack, go to Settings, then Integrations, then Slack, and choose a channel for each board." Every claim in it is true, so the claim check passes. But the customer asked whether Larkspur can post due-date reminders in Slack, and this draft never answers. The model said it answered the question, and our code trusted that one field.

Splitting the work into checks only helps if every check is done well. "Does it answer the question?" turned out to be the hard part, and step 10, which judged the draft as a whole, got it right. On this set the simpler judge wins.

### 5.3 Pairwise, asked both ways

Step 20 shows two drafts and asks which is better. Each pair is asked in both orders.

| Step 20, Gemini 3.5 Flash-Lite | Agreement | Position flips | Picks draft 1 | Picks the padded one when both are right | Cost per 1,000 pairs |
|---|---|---|---|---|---|
| 48 pairs | **100%** | 0 of 24 | 50% | 0 of 24 (all "tie") | $0.16 |

No position bias and no length bias on this set: the winner never changed when the drafts swapped places, and when both drafts were correct it answered "tie" every time.

Still ask both ways. A **position flip**, where the winner changes when the drafts swap places, means that verdict was decided by order, not content, and you only see it if you ask twice. Our fake-model test of the tool, which always answers "1", flips on all 24 pairs.

## 6. What went wrong, and the mistakes that make judge numbers lie

**Our own failures:**

- **Our set rewarded length before any judge saw it.** We wrote the padded drafts to measure length bias and didn't notice that it also made length predict the label, until step 1 scored 68%. We kept the set as it is because it teaches the point, but a set for real use should balance it: as many long wrong drafts as long right ones.
- **We almost reported agreement only.** The first table we drew had one column. Step 1 would have looked respectable.
- **Our flaws were too obvious.** The first model judge scored 100%. We'd spent two hours on drafts that a small model sees through at a glance, so the set can't tell a good judge from a great one. The next version needs subtler flaws.
- **The first run used a model Google had retired for new users.** Every call came back with an error, and our gateway crashed on Google's error format (a list, not an object). We fixed the gateway and switched to Gemini 3.5 Flash-Lite. Check that your model is still served before you blame your prompt.

**Mistakes that make judge numbers lie:**

1. **No human labels.** A judge checked against nothing is a guess with a confident tone. Label 50 examples yourself first; it takes an afternoon.
2. **Agreement without catch rate.** If most drafts are good, a judge that passes everything agrees most of the time.
3. **Not testing for a dumb predictor.** Length, word overlap, a keyword: if one of these matches your judge's score, your judge may be measuring it.
4. **One order only.** A pairwise judge asked once can't tell you whether it read the drafts or picked a slot.
5. **Trusting a structure you didn't measure.** Breaking a judgement into checks sounds more rigorous, and our step 11 still did worse than one plain verdict. A design choice in a judge is a change like any other: measure it against the labels before you keep it.

## 7. Your turn

Add five long drafts with a wrong fact and five short correct ones to `tools/source.py`, so length no longer predicts the label. Rerun steps 0 to 2 and see what happens to step 1's kappa. Then run step 11 and check whether its numbers move, which tells you how much of its score was the set's shape.

This prepares you for **Brief #2** (citation quality is judged by a model checked against editors) and for how brief **write-ups** are scored: the same checks, against editors' grades (see the briefs repo's `WRITEUP.md`).

## 8. Last tested

```
Last tested: 27 December 2026
Models: none for steps 0 to 2; gemini-3.5-flash-lite (Google free tier, temperature 0) for steps 10, 11 and 20
Costs are at list price ($0.30 in, $2.50 out per million tokens); on the free tier we paid nothing
Harness: copy in harness/ (see harness/VERSION)
Results: results/*.json and results/*.preds.jsonl in this folder
```

Written by the editors.
