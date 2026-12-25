# 1.3 LLM-as-judge without fooling yourself

*Prepares you for Brief #2 (citation quality) and for how brief write-ups are scored.*

> **Draft, not published.** The eval set and the three judges without a model (steps 0 to 2) are measured and reproducible today with `run_all.sh`. The model judges (steps 10, 11 and 20) are written and their code paths tested with a fake model; their numbers need a real run: `run_model.sh`, or the handbook's "Model run" workflow with a free Gemini key. Fill in part 5 from that run before this chapter goes live.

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
./run_model.sh          # steps 10, 11 and 20, needs a key: settings at the top of the file
python tools/bias.py data/replies.jsonl results/10-pass-fail.preds.jsonl   # pass rate by kind of draft
python tools/bias.py data/pairs.jsonl results/20-pairwise.preds.jsonl      # position and length bias
```

## 3. The eval set: drafts with known flaws

A judge is a classifier, so it needs labelled examples like any other. We wrote 12 help articles (refunds, 2FA, guest access, calendar sync and so on), a customer question for each, and up to five draft replies per question, each built to test one thing (`tools/source.py`, labels in `LABELS.md`):

| Draft | What it is | Label | Count |
|---|---|---|---|
| A | Correct and short | pass | 12 |
| B | A, wrapped in pleasantries (about 45 more words) | pass | 12 |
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

## 5. The model judges (to measure)

### 5.1 Verdict only

Step 10 gives the model the rules, the article, the question and the draft, and asks for `{"verdict": "pass"}` or `{"verdict": "fail"}`.

| Step 10 (model: *to fill*) | Agreement | Catch rate | Kappa | Length bias (B minus A) | Buried errors passed (E) |
|---|---|---|---|---|---|
| | *to measure* | | | | |

What to look for: whether B passes more often than A (length bias), and whether E passes more often than C (padding hiding the error). Both should be zero for a judge you'd ship.

### 5.2 Claims first, verdict in code

Step 11 changes one thing: the model lists each claim in the draft and whether the article supports it, and **our code** turns that into the verdict (pass only if it answers the question and every claim is supported). The model does the reading; the rule stays in code where we can see it.

| Step 11 (model: *to fill*) | Agreement | Catch rate | Kappa | Length bias | Buried errors passed |
|---|---|---|---|---|---|
| | *to measure* | | | | |

What to look for: the catch rate on C and E drafts, where the error is one claim among several. Then look at the false fails: a judge that marks a pleasantry as an "unsupported claim" will fail correct padded drafts.

### 5.3 Pairwise, asked both ways

Step 20 shows two drafts and asks which is better. Each pair is asked in both orders.

| Step 20 (model: *to fill*) | Agreement | Position flips | Picks draft 1 | Picks the padded one when both are right |
|---|---|---|---|---|
| | *to measure* | *of 24* | | *of 24* |

What to look for: **position flips**, where the winner changes when the drafts swap places. A flip means that verdict was decided by order, not content. If you use a pairwise judge, always ask both ways and count a pair only when the two answers agree. Our fake-model test, which always answers "1", flips on all 24 pairs, which is what the tool should report for a judge that only looks at position.

## 6. What went wrong, and the mistakes that make judge numbers lie

**Our own failures:**

- **Our set rewarded length before any judge saw it.** We wrote the padded drafts to measure length bias and didn't notice that it also made length predict the label, until step 1 scored 68%. We kept the set as it is because it teaches the point, but a set for real use should balance it: as many long wrong drafts as long right ones.
- **We almost reported agreement only.** The first table we drew had one column. Step 1 would have looked respectable.

**Mistakes that make judge numbers lie:**

1. **No human labels.** A judge checked against nothing is a guess with a confident tone. Label 50 examples yourself first; it takes an afternoon.
2. **Agreement without catch rate.** If most drafts are good, a judge that passes everything agrees most of the time.
3. **Not testing for a dumb predictor.** Length, word overlap, a keyword: if one of these matches your judge's score, your judge may be measuring it.
4. **One order only.** A pairwise judge asked once can't tell you whether it read the drafts or picked a slot.
5. **Letting the model decide the rule.** "Is this good?" puts your policy inside the model's head. List the checks, let the model do the reading, and apply the rule in code.

## 7. Your turn

Add five long drafts with a wrong fact and five short correct ones to `tools/source.py`, so length no longer predicts the label. Rerun steps 0 to 2 and see what happens to step 1's kappa. Then run step 11 and check whether its numbers move, which tells you how much of its score was the set's shape.

This prepares you for **Brief #2** (citation quality is judged by a model checked against editors) and for how brief **write-ups** are scored: the same checks, against editors' grades (see the briefs repo's `WRITEUP.md`).

## 8. Last tested

```
Last tested: 25 December 2026 (steps 0 to 2)
Models: none for steps 0 to 2; steps 10, 11 and 20 not yet run
Harness: copy in harness/ (see harness/VERSION)
Results: results/*.json and results/*.preds.jsonl in this folder
```

Written by the editors.
