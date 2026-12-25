# Contributing to the Handbook

Thanks for helping. This page tells you how to write a chapter that fits the house style, so it can go live with little back and forth.

> Skeleton. The editors will fill in each section before the handbook opens to outside writers.

## Ways to help

- **Fix something:** a typo, a broken command, a stale number. Open a pull request.
- **Report a failure:** you ran a chapter and got different numbers, or it broke. Open an issue with your numbers, models and date.
- **Write a chapter:** open an issue first with the task, the eval idea and the brief it prepares for. An editor will reply before you start writing.

## The chapter template

Every chapter follows the same eight parts, in this order:

1. **The task:** the feature, written like a work ticket. Two to four sentences.
2. **Run it:** the repo path and one command.
3. **The eval set:** what the examples are, where they came from, the metric.
4. **Baseline numbers:** quality, cost per 1,000 items, p50 and p95 latency.
5. **Improvements, one at a time:** each change, then its new numbers.
6. **What went wrong:** failures, dead ends, surprises.
7. **Your turn:** one exercise, and the brief it prepares for.
8. **Last tested:** date and exact model versions.

_TODO: add a copyable chapter file (`chapters/_template/README.md`)._

## Code

- One command to run, from a clean clone.
- Reads the API key from the environment. Never commit keys.
- Pin package versions in `requirements.txt`.
- _TODO: folder layout, linting, test command._

## Eval sets

- Synthetic or openly licensed data only. Name the licence. No real personal data.
- Keep a dev split and a test split, and say how you avoided leaking.
- _TODO: file format, minimum size, how to report the metric._

## Reporting cost and latency

- Cost as $ per 1,000 items, measured, not estimated.
- Latency as p50 and p95 per item, with the hardware and region noted.
- Show the numbers for the baseline and for each improvement.
- _TODO: the exact measurement script._

## Voice

- Write as "we", the editors. No "I", no personal stories.
- Plain words and short sentences. Write for a busy engineer on a phone.
- Numbers first, then the opinion. A claim with no number is a draft.
- No hype. Banned: revolutionary, game-changer, 10x, unlock, supercharge, "AI will replace", "the future is here".
- Name tools fairly, compare them with numbers, and label anything sponsored.

## Before you open a pull request

1. Does the first line say what the reader gets?
2. Is every claim backed by a number, a link or a repo?
3. Is it "we", plain, with no banned words?
4. Is there a "last tested" date and a "what went wrong" part?
5. Does the command run from a clean clone?

## Credit

Contributors are credited by name on the chapter, with their OK.

## Code of conduct

_TODO: link the code of conduct once it is written._

## Licence

By contributing, you agree that your text is released under [CC BY 4.0](LICENSE) and your code under [MIT](LICENSE-CODE).
