# 2.1 Structured extraction that holds up

*Prepares you for Brief #1: Invoice and receipt extraction.*

> **Draft, not published.** Steps 0 and 1 (rules, no model) are measured and reproducible today with `run_all.sh`. Steps 10 to 13 (the model steps) are written and their code paths are tested with a fake model, but their numbers need a real model run: `run_model.sh`, or the handbook's "Model run" workflow with a free Gemini key. Fill in part 5.2 to 5.5 from that run before this chapter goes live.

## 1. The task

> Accounts payable at a small distributor types nine fields from every
> supplier invoice into the books: who sent it, the number, the dates, the
> currency, subtotal, tax, total and who it's billed to. Invoices arrive as
> text from a scanner, in four languages, in whatever layout the supplier
> likes. Build an extractor whose output the books can trust, and say how
> often it's wrong. Done means a field-level accuracy number and a check that
> catches the bad ones before they reach the ledger.

These are the same nine fields, rules (`LABELS.md`) and scorer (`score.py`) as **Brief #1**. The documents come from the brief's generator with this chapter's own seeds, so nothing here is the brief's hidden set.

## 2. Run it

From a clone of this repo (the harness is in `harness/`):

```bash
cd chapters/2.1-structured-extraction
./run_all.sh            # steps 0 and 1, no key, a few seconds
./run_model.sh          # steps 10 to 13, needs a key: settings at the top of the file
```

Three helper tools, standard library only:

```bash
python tools/fields.py data/test.jsonl results/01-regex-normalised.test.preds.jsonl     # accuracy by field and by trap
python tools/checker.py data/test.jsonl results/12-normalise.test.preds.jsonl           # how well the check spots wrong answers
python tools/bootstrap.py data/test.jsonl results/01-regex-normalised.test.preds.jsonl  # how much the score could move by chance
```

## 3. The eval set

Two sets of 200 documents: `data/dev.jsonl` to look at while you work, `data/test.jsonl` for the numbers in this chapter. Each document carries its traps in `meta`, so you can see where the score is lost:

| Trap | Test docs | What goes wrong |
|---|---|---|
| Discount | 84 | Subtotal is after the discount, not the sum of the lines |
| Part paid | 71 | "Amount due" is not the total |
| European numbers | 36 | `€4.995,67` means 4995.67 |
| Messy scan | 32 | Doubled spaces, stray marks, a value pushed to the next line |
| Not English | 31 | German, Spanish or French labels |
| Receipt | 32 | No due date, often no number |
| `$` that isn't USD | 5 | The document says "All amounts in CAD" |

The scoring rule matters as much as the data: quality is the share of the 9 × 200 = 1,800 fields that are right. **A document whose output fails the schema scores zero on all nine fields.** That one rule decides several of the steps below.

## 4. Baseline numbers

Step 0 is the brief's regex baseline: find a label such as `Total:` and take what follows.

| Step 0, regex | Quality | Cost per 1,000 | p95 |
|---|---|---|---|
| Test (200 docs) | **44.6** | $0 | under 1 ms |

`tools/fields.py` shows where it loses (test set, % correct):

| Step | vendor | number | date | due | currency | subtotal | tax | total | buyer |
|---|---|---|---|---|---|---|---|---|---|
| All 200 | 72 | 42 | 28 | 38 | 100 | 25 | 0 | 38 | 56 |
| Not English (31) | 23 | 16 | 13 | 19 | 100 | 6 | 0 | 16 | 0 |
| European numbers (36) | 58 | 36 | 17 | 31 | 100 | 0 | 0 | 0 | 22 |

Two kinds of failure are mixed together here, and they need different fixes:

- **Reading failures:** the rule found the wrong thing or nothing. It never looks for tax at all, `Reference: #33540` isn't one of its invoice-number labels, and `Rechnung an:` isn't `Bill to:`.
- **Format failures:** the rule found the right text and turned it into the wrong value. `24.09.2026` didn't parse, and `€4.995,67` became 4.99567.

## 5. Improvements, one at a time

### 5.1 Fix formats in code, not in the reader

Step 1 changes one thing: the same regex lookups, with every date, amount and currency passed through `lib/checks.py`'s `normalise()` instead of step 0's quick parsers. `normalise()` knows the six date styles in the documents (slashes and dots are day first, as `LABELS.md` says), both number styles, the currency symbols, and the "All amounts in CAD" line.

| Step | Quality | dates | due | total |
|---|---|---|---|---|
| Step 0 | 44.6 | 28 | 38 | 38 |
| Step 1 | **51.1** (+6.5) | 57 | 58 | 46 |

Six and a half points with no change to what is read. On 200 documents the 95% interval is about 5 points wide (`tools/bootstrap.py`: 48.5 to 53.5), so this is a real gain, not noise.

The lesson carries straight into the model steps: **parsing formats is code's job.** Code is free, exact and testable. Every format rule you move from the prompt into `normalise()` is one less thing the model can get wrong.

Step 1 also shows the ceiling of rules. Total is still 46%: in 39 of the 71 part-paid invoices it takes the wrong line, and the non-English documents still fail on labels it doesn't know. Chapter 2.2 pushes rules as far as they go; here we hand the reading to a model.

### 5.2 One prompt, JSON parsed from the reply (to measure)

Step 10 is the Brief #1 starter: the rules and the document in one prompt, "answer with one JSON object", and the first `{...}` in the reply parsed.

| Step 10 (model: *to fill*) | Quality | Failed docs | Cost per 1,000 | p95 |
|---|---|---|---|---|
| Test | *to measure* | *to measure* | *to measure* | *to measure* |

What to look for: the **failed docs** column. A model that writes `"subtotal": "€4.995,67"` or `"currency": "€"` has read the document correctly and still scores zero on all nine fields, because the output breaks the schema. Our fake-model test of the plumbing did exactly that on every document.

### 5.3 Structured output (to measure)

Step 11 sends the same prompt with `response_format` set to a JSON schema (`"strict": true`): the provider constrains the reply to valid JSON with our nine keys and types. This is the "structured outputs" feature most providers now have.

| Step 11 (model: *to fill*) | Quality | Failed docs | Cost per 1,000 | p95 |
|---|---|---|---|---|
| Test | *to measure* | | | |

What to look for: failed docs should fall to near zero, because invalid JSON and wrong types can't come back. Quality may rise less than you'd hope. A schema guarantees the *shape*, not the *values*: `"total": 3746.75` is a valid number and still wrong if that's the amount due. Some providers accept only part of JSON Schema; if yours rejects the schema, every call fails and the error shows in the report.

### 5.4 Normalise the model's answer (to measure)

Step 12 is step 11 plus `normalise()` on the reply. No extra model calls.

| Step 12 (model: *to fill*) | Quality | Failed docs | Cost per 1,000 | p95 |
|---|---|---|---|---|
| Test | *to measure* | | | |

What to look for: compare with step 11 field by field (`tools/fields.py`). Dates and amounts should gain most, at no cost.

### 5.5 Check, and ask once more when the check fails (to measure)

Step 13 runs `check()` on the normalised answer. The check needs no answer key: every required field present, dates in `YYYY-MM-DD`, due date not before issue date, a known currency, and **subtotal + tax = total within 2 cents**. If anything fails, it sends the problems back to the model in the same conversation and asks once more, keeping the second answer only if it has fewer problems.

The arithmetic check is the useful one. On the 200 test documents the check passes every correct answer (it flags none of the 200 gold answers), so a flag always means something is wrong. It is aimed at the part-paid trap: a model that reports the amount due as the total breaks subtotal + tax = total.

| Step 13 (model: *to fill*) | Quality | Model calls | Cost per 1,000 | p95 |
|---|---|---|---|---|
| Test | *to measure* | *to measure* | | |

What to look for: run `tools/checker.py` on step 12's predictions first. **Precision** says how often a flag is a real error, **recall** how many wrong documents it catches. A retry can only fix the documents the check flags, so recall is the ceiling on what step 13 can gain. Then check the cost: the extra calls are only for flagged documents, so cost should rise by roughly the flagged share. And look at p95: the slowest documents are now the retried ones.

## 6. What went wrong, and the mistakes that make extraction numbers lie

**Our own failures:**

- **Our cleaner ate "Co."** The first `normalise()` stripped stray `.`, `|` and `~` from the ends of names, to undo scan noise. It turned "Tator Trading Co." into "Tator Trading Co", and vendor accuracy *fell* from 72% to 68%. The scan adds those marks after a space, so the fix only strips a mark that follows a space. A cleaning rule needs its own test cases, or it quietly costs you a field.
- **The check flags everything from the regex steps.** Step 0 never fills in tax, so every one of its answers fails "tax is empty". The check is still right, but it tells you nothing about which regex answers to retry. A check is only useful against a system that is mostly right.

**Mistakes that make extraction numbers lie:**

1. **Scoring documents, not fields.** "92% of invoices extracted" can mean 92% returned JSON. Report accuracy per field: the books care that `total` is right, and a per-document pass rate hides which field is broken.
2. **Letting the schema count as correctness.** Structured output removes parse failures. It does not stop a confident wrong value. Measure values against an answer key.
3. **Ignoring what a wrong field costs.** A wrong buyer name is a typo someone fixes. A wrong total goes into the ledger. If fields aren't equally costly, report the expensive ones separately and add a check for them.
4. **Fixing formats in the prompt.** "Return dates as YYYY-MM-DD" in the prompt works most of the time. `normalise()` works every time, for free.
5. **Testing on one language.** Step 0's buyer accuracy is 56% overall and **0%** on the 31 non-English documents. An English-only eval set would have hidden that completely.

## 7. Your turn

Add one rule to `check()` that would catch a wrong value we don't catch yet (an idea: the invoice number shouldn't equal the total). Measure its precision and recall with `tools/checker.py` on step 12's predictions, make sure it still flags none of the gold answers, then run step 13 again and see whether the score moves.

This prepares you for **Brief #1: Invoice and receipt extraction**: same fields, same scorer, a hidden set from the same generator with a seed you don't know.

## 8. Last tested

```
Last tested: 25 December 2026 (steps 0 and 1)
Models: none for steps 0 and 1 (rules only); steps 10 to 13 not yet run
Harness: copy in harness/ (see harness/VERSION)
Results: results/*.json and results/*.preds.jsonl in this folder
```

Written by the editors.
