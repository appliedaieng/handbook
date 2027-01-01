# 0.2 Your workbench in 30 minutes

Set up a free model key, check the wiring without spending anything, put a hard cap on what a run can cost, and score your first real submission, so every later chapter and brief runs the same way.

## 1. The task

> You've just joined. Every chapter in this Handbook and every brief runs the
> same way: your code gets an item and a model client, and returns an answer
> that gets scored. Get that working on your own machine with your own key, in
> half an hour, without any chance of a surprise bill. Done means one real
> scored run and a cap you trust.

## 2. Run it

From a clone of this repo (the harness is in `harness/`, standard library only, Python 3.11 or newer):

```bash
git clone https://github.com/appliedaieng/handbook
cd handbook/chapters/0.2-workbench
./run_all.sh          # sections 3 to 5, no key, about 20 seconds
./run_model.sh        # section 6, needs your key, 30 model calls
```

Or open the notebook in Colab and run the cells from top to bottom.

## 3. Get a free key, and keep it out of your code

Most chapters use Gemini 3.5 Flash-Lite on Google's free tier, which needs a Google account and no card. Make a key in Google AI Studio and keep it in one of two places:

- **On your machine:** an environment variable, `export AAE_UPSTREAM_API_KEY=...`, set in your shell, never in a file you commit.
- **In Colab:** the Secrets panel (the key icon on the left), named `GEMINI_API_KEY`. The notebook reads it from there and never prints it.

Two things to know about the free tier, from Google's Gemini API terms (effective 23 March 2026): Google may use what you send on the free tier to improve its products, and human reviewers may read it after it's separated from your account. The terms say not to send sensitive, confidential or personal information. Every dataset in this Handbook is synthetic for that reason. If you're in the EEA, Switzerland or the UK, the paid-service data terms apply to the free tier too.

Then tell the harness where to send calls and which model to use:

```bash
export AAE_UPSTREAM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
export AAE_MODEL=gemini-3.5-flash-lite
export AAE_MIN_INTERVAL_S=4.5     # free tier: space calls out to stay under its per-minute limit
```

`python -m aae models` lists every model the harness knows, with the list price per million tokens it uses to work out cost. On 27 December 2026 Gemini 3.5 Flash-Lite was $0.30 in and $2.50 out. You pay nothing on the free tier, but the harness still reports what the run would cost at list price, so you can compare models fairly.

## 4. Check the wiring for free

Before you spend a single call, run your code against a fake model. `--mock` swaps the real model for one that answers instantly with whatever you tell it, here always `bug, P3`:

```bash
python -m aae run --brief ../1.1-first-eval-set --submission ../1.1-first-eval-set/solutions/10-llm-prompt \
    --data ../1.1-first-eval-set/data/holdout30.jsonl --mock --mock-reply '{"category": "bug", "priority": "P3"}'
```

**Quality 28.0 on chapter 1.1's 30-ticket holdout, 30 calls, nothing sent anywhere.** The harness still shows what those calls would have cost at list price, $0.0053, so you can practise reading the numbers.

That run proves three things at once: your code loads, it builds a prompt for every item, and it parses the answer. The number is useful too. 28.0 is what a system that always gives the same answer scores on this set, so any real submission has to beat it by a wide margin to mean anything.

## 5. Put a hard cap on every run

Every run goes through the harness's gateway, which holds a budget. Before each call it sets aside the **most that call could cost**: the prompt plus the longest answer the model is allowed to give. If that doesn't fit in what's left of the budget, the call is refused, so a run can't go over its cap, even by one call. The real cost replaces the amount set aside once the answer comes back.

The catch is the longest allowed answer. Unless your code asks for less, it's 4,096 tokens, so the gateway sets aside about one cent per call for an answer that is really about 17 tokens. We ran chapter 1.1's step 10 on its 200 generated tickets with the fake model priced like Gemini 3.5 Flash-Lite, under three budgets, first as written and then with one line added, `max_tokens=64` (`solutions/capped-output`):

| Budget | As written: calls | Spent | Capped at 64 tokens: calls | Spent |
|---|---|---|---|---|
| $0.01 | 0 | $0.0000 | 53 | $0.0097 |
| $0.02 | 53 | $0.0097 | 108 | $0.0196 |
| $0.05 | 200 | $0.0364 | 200 | $0.0364 |

Rerun it with `python tools/budget_table.py`. With a one-cent budget, the code as written made no calls at all, because the first call alone could have cost more than a cent. With the output capped, the same cent paid for 53 calls and was used almost to the last hundredth. Neither version ever went over.

So: **cap the output in every solution you write**, at a few times the longest answer you expect. Our JSON answer is about 17 tokens, so 64 never cuts it short. Then set the run's budget at what you're willing to lose, with `--budget`. Without it, the run uses the budget in the chapter's `brief.json` ($1.00 for chapter 1.1), or $2.00 if that sets none.

## 6. Your first real scored run

Now the same capped solution with your key, on the 30-ticket holdout:

```bash
./run_model.sh
```

**Quality 90.1, $0.22 per 1,000 tickets at list price, p95 3.9 s, 31 calls** (30 tickets and one retry), on 1 January 2027. The whole run cost $0.0066 at list price and nothing on the free tier. Chapter 1.1 reports 89.4 and $0.22 for the same prompt without the output cap, so the cap changed nothing but what each call sets aside: the answers were always about 17 tokens.

Your number may differ by a point or two from ours, because a hosted model can change under the same name. That's why every chapter prints its "last tested" date and the exact model.

## 7. What went wrong

- **The free tier ran out partway through a long run.** On 27 December a run of chapter 2.1's first model step sent 157 calls in an hour and got answers for only 7 of 200 invoices: 29 items timed out after 2 minutes each and the run's one-hour limit stopped the other 164. The calls slowed to a crawl because, most likely, earlier runs that day had used up the free daily allowance. A quick check of 3 items just before had shown the warning sign: a p95 of 61 seconds for calls that normally take about 3. Now we run `--limit 5` first, look at p95, and split long runs across days. Google's free daily allowance resets at midnight Pacific time.
- **The same run, a day apart: 10.5 and 90.1.** This chapter's own run on 28 December came right after 630 calls for chapter 2.1 on the same free key. It scored 10.5: 28 of 30 tickets timed out. Nothing was wrong with the code; the day's allowance was spent. Rerun on 1 January with nothing before it, the same code scored 90.1. If a score collapses and p95 jumps to a minute, check the allowance before you touch the code.
- **A one-cent budget that ran nothing.** Section 5. It looked like a broken gateway until we worked out the cent was being set aside for a 4,096-token answer.

## 8. Your turn

Copy `solutions/capped-output` to `solutions/mine`, delete the labelling rules from the prompt so the model has only the ticket, and score it on the holdout with `--limit 30 --budget 0.02`. How much of the 89.4 came from the written rules? This prepares you for **Brief #0: Support ticket triage**, where your code takes the same shape: `solve(item, llm)` returns the answer for one item.

## 9. Last tested

```
Last tested: 1 January 2027 (section 6); 27 December 2026 (sections 3 to 5)
Models: none for sections 3 to 5 (fake model priced as gemini-3.5-flash-lite); gemini-3.5-flash-lite (Google free tier, temperature 0) for section 6
Harness: copy in harness/ (see harness/VERSION)
Results: results/*.json in this folder
```

Written by the editors.
