# 6.1 Guardrails and graceful failure

*Prepares you for private hiring briefs, and the "what would you change" part of every write-up.*

## 1. The task

> Larkspur's ticket triager (chapter 1.1's step 10) answers in under a second on a
> good day. On a bad day the provider hangs, says it's overloaded, rate-limits you,
> answers in a sentence instead of JSON, or refuses. Tickets also carry things that
> shouldn't leave your systems: customers paste email addresses, phone numbers and
> card numbers into them. Make the triager fail gracefully: every ticket gets a
> label within a few seconds, and no personal data reaches the provider. Done means
> a table of quality, tickets left without an answer, the slowest ticket, and
> personal data sent, for the system before and after each guard.

## 2. Run it

From a clone of this repo (the harness is in `harness/`):

```bash
cd chapters/6.1-guardrails
./run_all.sh            # every step against the stand-in provider: no key, no cost, about 25 minutes
./run_model.sh          # steps 0 and 20 on the real model, needs a key: settings at the top of the file
```

`run_all.sh` starts `lib/chaos.py`, a stand-in provider that fails on purpose (section 3), runs each step against it, and prints the table. Most of the 25 minutes is step 0 waiting on hung calls. Two more tools:

```bash
python tools/add_pii.py                          # rebuilds data/ from chapter 1.1's tickets
python tools/real_latency.py path/to/*.preds.jsonl   # slow calls in your own runs' --preds files
```

## 3. The eval set, and a provider that fails on purpose

The tickets are chapter 1.1's 200 test tickets with personal data written in. About 40% of them (76 of 200) now contain an email address, a phone number or a card number, the way customers write them: "You can reach me at dana.w@outlook.example", "The card we pay with is 4242 4242 4242 4242, in case you need it". Every value is made up: the card numbers are the well-known test numbers, the phone numbers are in ranges kept for fiction. The labels don't change; personal data never decides a label.

You can't make a real provider fail on cue, so `lib/chaos.py` stands in for one. It speaks the same API as Gemini's OpenAI-compatible endpoint, answers with the right labels 90% of the time, and on some calls misbehaves:

| Fault | Rate | What it does |
|---|---|---|
| Hang | 6% | Takes 45 seconds to answer, like a stuck connection |
| Busy | 5% | HTTP 503, "The model is overloaded" |
| Rate limit | 4% | HTTP 429 with Retry-After: 20 |
| Prose | 4% | "This looks like a bug ticket, priority P2." instead of JSON |
| Refusal | 2% | "I can't help with that request." |
| Slow | 3% | The right answer, after 6 to 10 seconds |

The fault on each call depends only on the ticket and how many times it has been tried, so every step meets the same faults, and trying again can succeed where the first try failed, as with a real provider. The rates are ours, picked to be unpleasant but not absurd; section 6 compares them with what our own runs on the real free tier saw. The stand-in also counts every email address, phone number and card number that reaches it.

With no faults at all, the stand-in's answers would score **92.6**. That's the ceiling for every step here.

## 4. Baseline numbers

Step 0 is chapter 1.1's step 10 as it stands: one call per ticket, the harness client's own waiting (two minutes) and retries (four, on 429 and 503), and an empty answer when the reply isn't JSON.

| Step 0, as shipped | Quality | No answer | p50 | p95 | Slowest | Personal data sent |
|---|---|---|---|---|---|---|
| 200 tickets | **84.3** | 20 | 0.82 s | 30 s | 30 s | **120** |

What happened to the 20 tickets with no answer:

- **11 hung.** The client would have waited two minutes; the harness gave up at 30 seconds. A real support queue would have had a ticket sitting unlabelled, and a worker thread stuck, for the whole two minutes.
- **9 got a reply that wasn't an answer:** four in prose, five refusals. The code parsed nothing and returned `{}`.

The 23 busy and rate-limited calls cost nothing here: the client's built-in retries waited and tried again, and every one of them got through. That's the first lesson of the chapter. **Retries handle errors the provider reports. They do nothing for a call that never comes back, or one that comes back with the wrong thing.**

And 120 emails, phone numbers and card numbers went to the provider, from the 76 tickets that contain some, because the customer typed them and we passed the ticket on whole.

## 5. Improvements, one at a time

Each step adds one guard to the one before. Every guard is a few lines in `lib/guard.py`.

| Step | Quality | No answer | p50 | p95 | Slowest | Calls | Personal data sent |
|---|---|---|---|---|---|---|---|
| 0 As shipped | 84.3 | 20 | 0.82 s | 30.0 s | 30 s | 222 | 120 |
| 10 Deadline, one more try | 86.6 | 12 | 0.82 s | 4.7 s | 8 s | 240 | 131 |
| 11 Fall back to rules | 87.7 | 9 | 0.82 s | 4.7 s | 8 s | 240 | 131 |
| 12 Accept only valid labels | **91.0** | **0** | 0.84 s | 4.7 s | 8 s | 248 | 133 |
| 20 Redact before sending | **91.0** | **0** | 0.84 s | 4.7 s | 8 s | 248 | **0** |
| *No faults (the ceiling)* | *92.6* | | | | | | |

### 5.1 A deadline, and one more try (step 10)

```python
for _ in range(2):
    text, why = deadline(lambda: ask(llm, item), 4.0)
    if why is None:
        return parse(text) or {}
return {}
```

`deadline()` runs the call in a thread and stops waiting after 4 seconds. A hung call now costs 4 seconds instead of the client's two minutes, and the second try usually lands on a healthy call. The slowest ticket went from 30 seconds to 8 (two tries of 4), and p95 from 30 to 4.7.

Why 4 seconds: in chapter 1.1's real run, 95% of calls finished in 2.6 seconds. A deadline should sit above your normal p95 and well below the point where a person notices. Set it from your own latencies, not from ours.

Tickets with no answer fell from 20 to 12: the hangs are gone, but a second failure still leaves a ticket empty, and prose and refusals still parse to nothing.

### 5.2 A rough label beats no label (step 11)

When both tries fail, chapter 1.1's keyword rules (its step 2) answer instead. No model, no network, always an answer. Only three tickets needed it, so quality moved a little, 86.6 to 87.7, and the nine prose and refusal replies are still empty, because those calls "succeeded".

The rules are a fair fallback here partly by luck: these tickets come from the generator the rules were written against, where they score 94.4. On chapter 1.1's realistic hold-out tickets the same rules scored 48.0. A fallback doesn't have to be good; it has to be better than nothing, and you should know how much better.

### 5.3 Count only valid answers (step 12)

```python
out = parse(text) if why is None else None
if valid(out):
    return {"category": out["category"], "priority": out["priority"]}
```

A reply counts only if it parses and both labels are on the allowed lists. Prose and refusals are now failures like any other: try once more, then fall back. **No ticket is left without an answer, and quality reaches 91.0, within 1.6 points of the ceiling.** The guards recovered 6.7 of the 8.3 points the faults cost.

### 5.4 Keep personal data out (step 20)

```python
clean = dict(item, subject=redact(item["subject"]), body=redact(item["body"]))
```

`redact()` replaces email addresses, card numbers and phone numbers with `[email]`, `[card]` and `[phone]` before the ticket leaves. Card numbers go first, so the phone pattern can't eat half of one. Personal data sent to the provider: **0**, from 133. Quality: unchanged at 91.0, as it should be, since no label depends on an email address.

Three regular expressions are not a data-protection programme. They catch the formats in our tickets; they don't catch a name, a street address, or a card number written with dots. What they show is the shape of the fix: remove what the task doesn't need before the text leaves, and measure that it's gone, the way the stand-in counts it here. On the real model, step 20 runs on 4 January 2027 to check that quality holds there too (section 8).

## 6. What went wrong, and the mistakes that make guardrail numbers lie

**Our own failures:**

- **Abandoned calls kept running.** `deadline()` stops waiting, but the call it gave up on carries on in its thread, and the client inside it keeps retrying. Steps 10 to 20 made 240 to 248 calls for 200 tickets, against 222 for step 0, and sent more personal data than step 0 (133 against 120) before redaction, from calls nobody was waiting for any more. On a real provider those calls are billed: 12% more cost on the stand-in. The fix is to set the client's own timeout and retry count to match the deadline, so an abandoned call really stops. Our harness client doesn't expose them to a submission yet; yours probably does.
- **Our first notebook test talked to the wrong provider.** The notebook starts its own stand-in on port 8808. While testing it, our full run was already using 8808, the notebook's stand-in couldn't start, and its steps quietly sent their calls to the other run's stand-in, disturbing both. The notebook now stops with an error when its stand-in doesn't start, and `CHAOS_PORT` picks another port. A test double that fails silently is worse than none.
- **How often do real calls fail?** The stand-in's rates are ours. To check them, `tools/real_latency.py` read every `--preds` file from the Handbook's own scheduled runs on Gemini's free tier: 22 runs and 2,128 calls, leaving out one step that stalled. **56 calls (2.6%) took over 10 seconds and 25 (1.2%) over 30**, and 10 of the 22 runs had at least one call over 30 seconds. The stalled step was Gemini 3.6 Flash on the free tier in chapter 2.2: 139 of its 150 calls went past 30 seconds, and the run ended with most invoices unanswered. That's the failure a deadline and a fallback are for, and a reminder that the guards belong in your system before the day you need them.

**Mistakes that make guardrail numbers lie:**

1. **Measuring only on good days.** Step 0 and step 20 score the same when nothing fails. The difference only shows up when something does, so test against failure on purpose, with a stand-in like `lib/chaos.py`, or by cutting the network in a test.
2. **Counting a reply as an answer.** "The call succeeded" and "the answer is usable" are different facts. Step 11 had no failed calls on the nine prose replies and still left nine tickets empty.
3. **Reporting the average latency.** The median barely moved between steps 0 and 20 (0.82 to 0.84 s). The slowest ticket went from 30 seconds to 8. Report p95 and the maximum, because the slow tail is what a person waiting feels.
4. **Trusting that redaction works.** Count what reaches the provider. A pattern that looks right can miss a format you didn't think of, and you only learn that by counting.
5. **A fallback nobody has scored.** Know what your fallback scores on its own, on realistic data, so you know what quality you drop to on a bad day.

## 7. Your turn

Make the stand-in nastier. In `lib/chaos.py`, raise the hang rate to 20% (a provider having a bad hour) and rerun steps 12 and 20: how much quality do you lose, and how slow is the slowest ticket now? Then add one guard that isn't here, such as answering with the fallback straight away, without calling the model, once three calls in a row have failed (a circuit breaker), and measure what it saves.

This prepares you for the **private hiring briefs**, where a company wants to know how your system behaves on its worst day, and for the "what would you change before production" part of every write-up.

## 8. Last tested

```
Last tested: 1 January 2027 (all steps, against the stand-in provider in lib/chaos.py)
Models: none (stand-in provider, fixed faults); real-model check of steps 0 and 20 on gemini-3.5-flash-lite runs 4 January 2027
Harness: copy in harness/ (see harness/VERSION)
Results: results/*.json and results/*.preds.jsonl in this folder; results/real-runs.json for section 6
```

Written by the editors.
