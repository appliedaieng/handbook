# Handbook outline

Seven parts, 17 chapters, each one a worked example you can run. Every chapter prepares you for a brief.

## What every chapter has

1. **The task:** a real feature, framed like a work ticket ("Support wants tickets routed in under 2 seconds").
2. **Run it:** a repo and one command. Works with your own API key through our gateway.
3. **The eval set:** the examples and the metric, in the repo.
4. **Baseline numbers:** quality, cost per 1,000 items, p50 and p95 latency.
5. **Improvements, one at a time:** each change with its new numbers, so you see what each step bought.
6. **What went wrong:** the failures, dead ends and surprises.
7. **Your turn:** one exercise, and the brief it prepares you for.
8. **Last tested:** the date and the exact models used. Refreshed every quarter.

Target length: 20 to 30 minutes to read, an afternoon to work through.

## Part 0: Start here

- **0.1 What an applied AI engineer actually does.** The job in one loop: define the task, build the eval, get a baseline, improve, price it, ship it, watch it. Traced through one real feature end to end. Prepares you for: every brief.
- **0.2 Your workbench in 30 minutes.** API key, gateway, budget cap, the starter repo, and your first scored submission. Prepares you for: Brief #0 and every brief after.

## Part 1: Evals

- **1.1 Your first eval set in an afternoon.** Turn 50 real examples into a labelled set, choose a metric, split dev and test, avoid leaking. Worked example: support ticket triage. Prepares you for: Brief #0.
- **1.2 Read the failures first.** Error analysis: go through 100 wrong answers, group them, fix the biggest group first. Prepares you for: every brief, and the write-up.
- **1.3 LLM-as-judge without fooling yourself.** Pass or fail judges, checked against human labels, with position and length bias measured. Prepares you for: Brief #2 (citation quality) and scoring write-ups.

## Part 2: Structured extraction

- **2.1 Structured extraction that holds up.** Schemas, structured outputs, validation and retries, field-level accuracy. Worked example: invoices and receipts. Prepares you for: Brief #1.
- **2.2 When the cheap model wins.** Big model, small model, and OCR plus rules side by side on the same set, plotted on a quality-versus-cost chart. Prepares you for: Brief #1.

## Part 3: RAG

- **3.1 RAG with citations, measured.** Chunking, retrieval recall at k, answer groundedness and citation precision, each with its own eval. Prepares you for: Brief #2.
- **3.2 When retrieval fails.** Hybrid search, reranking and query rewriting, with the numbers for each. Prepares you for: Brief #2 and later RAG briefs.

## Part 4: Agents and tool calling

- **4.1 Tool calling and MCP.** Designing tools a model can use well, building a small MCP server, handling tool errors. Prepares you for: the agent brief.
- **4.2 Measuring agents.** Task success, number of steps and cost per task in a mock environment; why one lucky run proves nothing. Prepares you for: the agent brief.

## Part 5: Cost and speed budgets

- **5.1 Price your AI feature before you ship it.** Token maths, cost per request and per user per month, and a pricing sheet. Prepares you for: the cost score on every brief.
- **5.2 Make it cheaper and faster.** Prompt caching, batching, model routing, shorter prompts, and when to stop. Prepares you for: the cost and speed scores on every brief.

## Part 6: Shipping

- **6.1 Guardrails and graceful failure.** Timeouts, fallbacks, refusals, and keeping personal data out. Prepares you for: private hiring briefs, and the "what would you change" part of write-ups.
- **6.2 Watching it in production.** Traces, online evals, drift and alerts. Prepares you for: harder briefs and private hiring briefs.
- **6.3 The launch review.** A one-page checklist before an AI feature goes live, built from real incidents. Prepares you for: private hiring briefs.

## After each brief: Teardowns

A short chapter per brief: what won, why, and what the top 10 did differently, with their code and write-ups (with their OK). The first is "What won Brief #1".

## Which chapters prepare for which brief

| Brief | Read first |
|---|---|
| Brief #0, support ticket triage (internal test) | 0.2, 1.1, 1.2 |
| Brief #1, invoice and receipt extraction | 2.1, 2.2, 5.1, 5.2 |
| Brief #2, RAG with citations | 3.1, 3.2, 1.3 |
| Agent brief | 4.1, 4.2 |
| Private hiring briefs | Part 6 |

## Writing order

Chapters are written in the order the briefs need them, so each one is live before the brief that depends on it.

1. 0.1 and 1.1
2. 1.3, 2.1, and 0.2 with the Brief #1 starter repo
3. 3.1
4. 5.1 and the Brief #1 teardown
5. 4.1
6. 1.2, 2.2, 3.2, 5.2
7. 4.2, 6.1, 6.2, 6.3 (guest editors are welcome on these)

## Planned layout

```
chapters/
  0-start-here/
    0.1-what-the-job-is/
      README.md        the chapter
      code/            runnable code
      eval/            eval set and scorer
  1-evals/
  ...
teardowns/
  brief-01/
```
