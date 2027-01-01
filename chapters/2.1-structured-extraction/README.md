# 2.1 Structured extraction that holds up

*Prepares you for Brief #1: Invoice and receipt extraction.*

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

### 5.2 One prompt, JSON parsed from the reply

Step 10 is the Brief #1 starter: the rules and the document in one prompt, "answer with one JSON object", and the first `{...}` in the reply parsed.

| Step 10, Gemini 3.5 Flash-Lite | Quality | Failed docs | Cost per 1,000 | p95 |
|---|---|---|---|---|
| Test (200 docs) | **99.9** (+48.8) | 0 | $0.53 | 5.2 s |

This is the chapter's biggest result, and it isn't the one we planned for. The model read these invoices almost perfectly: 1,798 of 1,800 fields right, every trap handled (discounts, part payments, European numbers, the "All amounts in CAD" line, all three other languages), and not one reply that broke the schema. The rules, which still gave away half the points, were never close.

The two wrong fields are worth reading, because both are the model being helpful:

- **It corrected a name.** The invoice is billed to "Bradri Trading Co." The model wrote "Badri Trading Co.", a more likely-looking name. In accounts payable, a corrected name is a wrong name.
- **It read a date the American way.** "Invoice date: 05/06/2026" means 5 June under the rules (`LABELS.md`: slashes are day first). The model answered April.

### 5.3 Structured output

Step 11 sends the same prompt with `response_format` set to a JSON schema (`"strict": true`): the provider constrains the reply to valid JSON with our nine keys and types.

| Step 11, Gemini 3.5 Flash-Lite | Quality | Failed docs | Cost per 1,000 | p95 |
|---|---|---|---|---|
| Test (200 docs) | **100.0** | 0 | $0.52 | 4.6 s |

All 1,800 fields right, including the name and the date step 10 missed. Don't read too much into that: it is two fields, and on 200 documents a difference of two fields is well inside chance. What the schema reliably buys is the other column: a reply that breaks the schema can't come back, so "failed docs" can't rise on a bad day. Step 10 had none to remove on this run, but the starter code's parser is the thing that breaks when a model changes.

### 5.4 Normalise the model's answer

Step 12 is step 11 plus `normalise()` on the reply. No extra model calls.

| Step 12, Gemini 3.5 Flash-Lite | Quality | Failed docs | Cost per 1,000 | p95 |
|---|---|---|---|---|
| Test (200 docs) | **100.0** | 0 | $0.52 | 5.9 s |

Nothing to fix, so nothing changed: the model already returned every date as `YYYY-MM-DD` and every amount as a plain number. `normalise()` stays in, because it costs nothing and it's what keeps a format slip from the next model version out of the books. On the rules in step 1 it was worth six and a half points.

### 5.5 Check, and ask once more when the check fails

Step 13 runs `check()` on the normalised answer. The check needs no answer key: every required field present, dates in `YYYY-MM-DD`, due date not before issue date, a known currency, and **subtotal + tax = total within 2 cents**. If anything fails, it sends the problems back to the model in the same conversation and asks once more, keeping the second answer only if it has fewer problems. On the 200 test documents the check passes every correct answer, so a flag always means something is wrong.

| Step 13, Gemini 3.5 Flash-Lite | Quality | Flagged | Cost per 1,000 | p95 |
|---|---|---|---|---|
| Test (200 docs) | **99.9** | 0 | $0.52 | 10.2 s |

The check flagged nothing, because on step 12's answers there was nothing wrong to flag (`tools/checker.py`: 0 wrong documents, 0 flagged), so no document was asked again. The one miss in this run is the same date as in step 10, "05/06/2026" read as April, and it shows the check's limit: a wrong date that is still a real date, before the due date, passes every rule. A check catches answers that can't be right, not answers that are merely wrong. (Model calls in these runs are slightly above one per document because the free tier refused some calls and the harness retried them; p95 includes those waits.)

So on these invoices the honest result is: **one structured-output prompt is the whole answer, at about $0.52 per 1,000 invoices.** Normalising and checking are cheap insurance that did no work this time. Chapter 2.2 asks the next question, whether a cheaper model, or rules with a model only for the hard documents, gets the same result for less.

## 6. What went wrong, and the mistakes that make extraction numbers lie

**Our own failures:**

- **Our test set was too easy for the model.** We built the traps (discounts, part payments, European numbers, other languages, scan noise) to defeat rules, and they do: the rules top out at 51.1. A current small model walked through all of them at 99.9 to 100. The numbers are real, but they say more about our documents than about extraction in general: real scans are far messier than our generated text. Brief #1's hidden set comes from the same generator, so expect the leaderboard to be decided on cost and speed as much as on accuracy.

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
Last tested: 1 January 2027 (steps 12 and 13); 28 December 2026 (steps 10 and 11); 25 December 2026 (steps 0 and 1)
Models: none for steps 0 and 1 (rules only); gemini-3.5-flash-lite (Google free tier, temperature 0) for steps 10 to 13
Harness: copy in harness/ (see harness/VERSION)
Results: results/*.json and results/*.preds.jsonl in this folder
```

Written by the editors.
