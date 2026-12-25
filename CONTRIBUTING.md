# Contributing to the Handbook

Thanks for helping. This page is the house style. Follow it and your chapter
can go live with little back and forth.

## Ways to help

- **Fix something:** a typo, a broken command, a stale number. Open a pull request.
- **Report a failure:** you ran a chapter and got different numbers, or it broke. Open an issue with your numbers, the models, your date and the command you ran.
- **Write a chapter:** open an issue first with the task, the eval idea and the brief it prepares for. An editor replies before you start, so nobody writes the same chapter twice.

## The chapter template

Copy [`chapters/_template/`](chapters/_template/) to `chapters/<number>-<short-name>/`, for example `chapters/2.1-structured-extraction/`. Every chapter has the same eight parts, in this order:

1. **The task:** the feature, written like a work ticket. Two to four sentences. Who asked, what hurts, what "done" means.
2. **Run it:** the folder and one command.
3. **The eval set:** what the examples are, where they came from, the licence, the metric, and how dev and test are split.
4. **Baseline numbers:** quality, cost per 1,000 items, p50 and p95 latency.
5. **Improvements, one at a time:** each change on its own, then its new numbers. Never two changes in one step: readers need to see what each one bought.
6. **What went wrong:** failures, dead ends and surprises, with numbers where you have them.
7. **Your turn:** one exercise, and the brief it prepares for.
8. **Last tested:** the date and the exact model versions.

Length: 20 to 30 minutes to read, an afternoon to work through.

## Folder layout

A chapter folder uses the same layout as a brief, so the
[scoring harness](https://github.com/appliedaieng/briefs/tree/main/harness)
runs it with no extra code:

```
chapters/2.1-structured-extraction/
  README.md            the chapter (the eight parts)
  brief.json           name, time limits, budget for a full run
  schema.json          the output every solution returns
  score.py             score(preds, golds) -> {"quality": 0-100, ...}
  data/dev.jsonl       examples you build against
  data/test.jsonl      examples for the numbers in the chapter
  solutions/
    00-baseline/solution.py
    01-<change>/solution.py
    02-<change>/solution.py
  results/             the harness's JSON report for each solution on test
  requirements.txt     pinned versions, only if a solution needs packages
```

## Code rules

- **One command from a clean clone.** Every number in the chapter comes from:

  ```bash
  python -m aae run --brief chapters/<chapter> --submission chapters/<chapter>/solutions/<step> \
      --data chapters/<chapter>/data/test.jsonl --json chapters/<chapter>/results/<step>.json
  ```

- **Every solution is `solve(item, llm) -> dict`**, the same interface as the briefs, so readers can carry it straight into a brief.
- **Every model call goes through `llm`.** That's how cost and speed are measured. No direct provider SDK calls.
- **Keys come from the environment** (`AAE_UPSTREAM_API_KEY`). Never commit a key, a `.env` file or a log with a key in it.
- **Pin package versions** in `requirements.txt`. Prefer the standard library.
- **Set `temperature=0`** where the model allows it, and say when it doesn't.
- **Small and readable over clever.** A reader should understand a solution in five minutes.
- **Commit the results JSON** for every step, so a reader can compare their run with ours.

## Eval set rules

- **Synthetic or openly licensed data only.** Name the source and licence in part 3. No real personal data: no real names, emails, addresses, phone numbers or account numbers, even from a public dataset.
- **JSON Lines**, one object per line: `{"id": "...", "input": {...}, "expected": {...}}`. Optional `"meta"` for traps or tags; solutions never see `expected` or `meta`.
- **Size:** at least 100 dev and 100 test examples. 200 and 300 is better.
- **No leaks:** test examples are never used to write prompts, pick few-shot examples or tune anything. Say in part 3 how you made sure.
- **If the data is generated, commit the generator** with its seed, so anyone can rebuild it.
- **State the metric in one sentence** and implement exactly that in `score.py`, on a 0 to 100 scale.

## Reporting cost and latency

- **Measure, never estimate.** Cost comes from the harness report (`cost_per_1k_usd`), which reads the provider's own token counts through the gateway.
- **Cost as $ per 1,000 items**, two significant figures or more: "$0.61 per 1,000 invoices", not "cheap".
- **Latency as p50 and p95 per item**, from the same report. Note where you ran it (region, laptop or server) because network distance changes latency.
- **Show the numbers for the baseline and after every change**, in the same order every time: quality, cost per 1,000, p95.
- **Name the model for every number.** "gpt-x-mini" is not enough; give the exact version string the provider returned.
- **Prices change.** Use the gateway's `prices.json` on the day you ran it, and say so in part 8.

## Last tested

Every chapter ends with this block, filled in:

```
Last tested: 12 January 2027
Models: <exact model version strings>
Harness: aae-harness 0.1.0
Results: results/*.json in this folder
```

The editors rerun every chapter each quarter and update the date and the numbers. If a rerun moves a number by more than 2 points or 20% of cost, the chapter says what changed.

## Voice

These come from the brand brief. They apply to every line.

1. **"We", the editors.** Never "I". No founder story, no personal journey.
2. **Plain words.** Write for a busy engineer on a phone. Short sentences, one idea each.
3. **Numbers first, then the opinion.** A claim with no number is a draft.
4. **No hype.** Banned: revolutionary, game-changer, 10x, unlock, supercharge, "AI will replace", "the future is here".
5. **Honest about failure.** Part 6 is never empty.
6. **Show the code.** If readers can't rerun it, we don't claim it.
7. **Date everything.**
8. **Credit people by name**, with their OK.
9. **Fair to vendors.** Name tools, compare them with numbers, and label anything sponsored.

**Say:** "Switching to a smaller model cut cost from $4.10 to $0.60 per 1,000 invoices and dropped accuracy 1.8 points."
**Not:** "This trick will supercharge your pipeline!"

## Before you open a pull request

1. Does the first line say what the reader gets?
2. Is every claim backed by a number, a link or a repo?
3. Is it "we", plain, with no banned words?
4. Is there a "last tested" block and a "what went wrong" part?
5. Does the one command run from a clean clone and reproduce the committed results within 2 points?

## Credit

Contributors are named on the chapter they wrote or fixed, with their OK.

## Code of conduct

The full code of conduct is on its way. Until it's here: be kind, critique the
work and not the person, no harassment of any kind, and no sharing of anyone's
personal details. The editors may remove comments or contributions that break
this.

## Licence

By contributing, you agree that your text is released under [CC BY 4.0](LICENSE)
and your code under [MIT](LICENSE-CODE). Datasets keep the licence of their
source, named in the chapter.
