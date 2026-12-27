# The appliedaiengineer.ai Handbook

**Learn it. Prove it. Get hired.**

A free, open handbook of worked examples in applied AI engineering. Each chapter takes one real feature, builds it, measures it, and shows what it cost, how fast it ran, and what went wrong.

> Status: open draft. Chapters 0.1, 1.1 and 1.3 are tested and live at https://appliedaiengineer.ai/handbook/; the rest are in progress.

## What this is

Roadmaps already exist. We go deep where they stop. Every chapter is a worked example you can run:

1. **The task:** a real feature, written like a work ticket.
2. **Run it:** a repo and one command, on your own API key.
3. **The eval set:** the examples and the metric, in the repo.
4. **Baseline numbers:** quality, cost per 1,000 items, p50 and p95 latency.
5. **Improvements, one at a time:** each change with its new numbers.
6. **What went wrong:** the failures, dead ends and surprises.
7. **Your turn:** one exercise, and the brief it prepares you for.
8. **Last tested:** the date and the exact models used.

A chapter takes 20 to 30 minutes to read and an afternoon to work through.

## Who it's for

Software engineers who can code well, have called a model API, and now need to show that an AI feature works, what it costs and how fast it is. Also early AI engineers who have built demos but not yet shipped or measured them.

It is not for training models from scratch, and it is not a certificate. The proof is the work.

## How it fits with the briefs

The handbook teaches. The [briefs](https://appliedaiengineer.ai/briefs/) test. Each chapter names the brief it prepares you for, and each brief names the chapters to read first. Briefs are scored on a hidden test set for quality, cost and speed.

## Contents

The full outline is in [OUTLINE.md](OUTLINE.md): seven parts, 17 chapters, plus a teardown after every brief.

- **Part 0:** Start here
- **Part 1:** Evals
- **Part 2:** Structured extraction
- **Part 3:** RAG
- **Part 4:** Agents and tool calling
- **Part 5:** Cost and speed budgets
- **Part 6:** Shipping

## How we write

- We are the editors. We write as "we".
- Numbers first, then the opinion. A claim with no number is a draft.
- No hype. Every chapter says what went wrong.
- If you can't rerun it, we don't claim it.
- Every chapter is dated and lists the models it was tested with.

## Contributing

We welcome chapters, fixes and new failure stories. Read [CONTRIBUTING.md](CONTRIBUTING.md) before you start.

## Licence

- **Text** (chapters, outline, guides): [CC BY 4.0](LICENSE). Share and adapt it, with credit to appliedaiengineer.ai.
- **Code** (everything under `code/` and any script): [MIT](LICENSE-CODE).
- **Datasets** keep the licence of their source, named in each chapter.
