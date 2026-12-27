# 0.1 What an applied AI engineer actually does

The job in one loop, traced through one small feature with real numbers, so you know what the rest of the Handbook trains and what every brief scores.

> Numbers come from Handbook 1.1: the rules measured on 25 December 2026, the model (Gemini 3.5 Flash-Lite, free tier) measured on 27 December 2026. The price estimate comes from `tools/estimate_cost.py` and is labelled as one.

## The short version

An applied AI engineer ships features that use a model, and can prove they work, what they cost and how fast they are. The work is everything around the model call, in one loop that every chapter and every brief follows:

1. **Scope:** turn "can AI do this?" into a ticket with an input, an output and a definition of right.
2. **Eval:** build a set of examples with answers, and a scorer, before you build the feature.
3. **Baseline:** the simplest thing that could work, measured. Often no model at all.
4. **Improve:** one change at a time, each with its new numbers.
5. **Price:** cost per request and per month, at the volume the product expects.
6. **Ship:** timeouts, fallbacks, and what happens when the model is wrong.
7. **Watch:** check quality on live traffic, because inputs drift and models change.

Most of the job is steps 1, 2 and 7. Prompting is a small part.

## One feature, end to end

The feature is support ticket triage at Larkspur, a made-up project-management app: label each incoming ticket with a category (bug, billing, outage and so on) and a priority (P1 to P4), following the support team's written runbook. It's **Brief #0**, and Handbook 1.1 works through it in detail.

### 1. Scope

The request from support was "use AI to sort tickets". The ticket we wrote instead:

> Input: subject, body, customer plan, channel. Output: one of 6 categories and one of 4 priorities, by the rules in `LABELS.md`. Right means matching the runbook, scored as 60% category macro-F1 plus 40% priority (half credit when one level off). Must answer within 2 seconds and cost under $1 per 1,000 tickets.

Macro-F1 averages the score across categories, so a rare category counts as much as a common one. Scores run from 0 to 100.

Writing the runbook down was the most useful hour of the project. Two support leads disagreed about whether an angry message about a cosmetic glitch is urgent. The runbook now says tone doesn't count.

### 2. Eval

We wrote 50 tickets by hand in the voices customers actually use, labelled each one by the runbook, and tagged the traps: no obvious keywords, "how do I" questions that are really feature requests, calm messages about lost data. Then 30 more, the **holdout**, kept aside and never read while changing code. Handbook 1.1 shows how, in an afternoon.

### 3. Baseline

Production already had keyword rules, free and under a millisecond. They scored **74.0** on generated tickets, **54.0** on our hand-written 50 and **48.0** on the holdout. That 20-point gap between generated and hand-written tickets is the first lesson of the job: the eval set decides what you believe.

### 4. Improve

Two changes to the rules, each from a group of failures we read:

| Step | Holdout quality | What changed |
|---|---|---|
| Keyword rules | 48.0 | (production) |
| Priority follows the runbook | 52.0 | Blocking signs and the customer's plan set priority |
| Category from the first topic, with the runbook's feature list | 73.6 | Fixes "how do I" traps and second topics |
| One prompt with the runbook (Handbook 1.1, step 10) | **89.4** | A small model reads the written rules |

The best rules score 92.4 on the 50 tickets we read while writing them, and 73.6 on the holdout. They learned our examples, not the job. That's when a model that reads the runbook is worth trying, and it was: one prompt, written once, scored 89.4 on the same holdout.

### 5. Price

Before calling a model, price it. The Brief #0 starter prompt sends the whole runbook plus the ticket: about **530 input tokens** and **20 output tokens** per ticket (`tools/estimate_cost.py`, at about 4 characters per token).

| Model price, per 1M tokens in / out | Estimated cost per 1,000 tickets |
|---|---|
| $0.10 / $0.50 (a small model) | **$0.063** |
| $2.00 / $10.00 (a mid-size model) | **$1.26** |

Estimates, from listed prices on 25 December 2026. At 20,000 tickets a month, the small model is about $1.30 a month and the mid-size one about $25. The mid-size model misses the "under $1 per 1,000" line in the ticket, so it has to earn its place with quality.

Then measure. Handbook 1.1 ran the prompt on Gemini 3.5 Flash-Lite ($0.30 in, $2.50 out per million tokens). The same estimate at that price is $0.21 per 1,000 tickets; our gateway measured **$0.22**, with a p95 of 2.6 seconds. Both are inside the ticket's limits. Chapter 5.1 (coming later) covers pricing in depth.

### 6. Ship

What happens when the model is slow, down or wrong:

- **Timeout at 2 seconds**, then fall back to the keyword rules. A rough label (48 on the holdout) beats no label.
- **Invalid output** (not one of the allowed labels) counts as a failure and falls back too. Log it.
- **Never let the model close a ticket.** Triage routes tickets; a person still answers them.

### 7. Watch

- Sample 50 live tickets a week, label them by the runbook, and score the feature on them. That's your real number.
- Alert when the share of P1s moves more than a few points in a day: either there's an outage or the feature broke.
- Rerun the eval whenever the model or the prompt changes. Models get updated under the same name.

## What the day to day looks like

Five kinds of work. The mix depends on the team and the stage of the product.

- **Talking to product and the people who'll use the feature**, to turn wishes into tickets with a definition of right.
- **Building and fixing eval sets**, and reading failures. This is where most of the progress comes from.
- **Prompts, tools and retrieval:** the part people expect. Smaller than they expect.
- **Cost and speed:** caching, smaller models, shorter prompts, batching.
- **Shipping and watching:** guardrails, logging, alerts, and the weekly look at live traffic.

## What went wrong

- **We almost shipped on the dashboard number.** The keyword rules scored 74 because the test set came from the same templates the rules were written for. Hand-written tickets showed 54.
- **Our best rules overfit.** 92.4 on the examples we'd read, 73.6 on ones we hadn't.
- **The runbook had a gap.** "Nobody can sign in since your SSO change" could be an outage or a sign-in problem. We had to add a sentence to the rules, not just pick a label.

## Your turn

Pick one AI feature you use every week (spam filtering, autocomplete, a support bot). Write its ticket in the format of step 1: input, output, what "right" means, a speed limit and a cost limit. If you can't write what "right" means in one sentence, that's the first thing the team behind it had to solve.

Next: **1.1 Your first eval set in an afternoon**, then **Brief #0** to try the loop yourself, and **Brief #1: Invoice extraction**, opening Friday 12 February 2027.

## Last tested

```
Last tested: 27 December 2026
Models: none in this chapter; rule and model numbers from Handbook 1.1 (gemini-3.5-flash-lite, Google free tier, 27 December 2026); the two price rows are estimates from listed prices
Harness: aae-harness 0.1.0
```

Written by the editors.
