# The launch review: one page before an AI feature goes live

Every line is here because it went wrong for us while we built this Handbook. Tick it, or write down why it doesn't apply. If you can't answer a line with a number, that's the answer.

## Quality

- [ ] **The eval set looks like real inputs, not like your own templates.** Chapter 1.1: keyword rules scored 74.0 on generated tickets and 54.0 on tickets written like real customers.
- [ ] **There's a hold-out set nobody has read.** Chapter 1.1: the same rules scored 48.0 on a hold-out, after we tuned them on the first 50.
- [ ] **You read the failures before you fixed anything.** Chapter 1.2: 39 of 48 failures were one mistake, a priority one level too high.
- [ ] **Accuracy is reported per field or per class, not as one pass rate.** Chapter 2.1: regex buyer accuracy was 56% overall and 0% on the 31 non-English invoices.
- [ ] **Every cleaning rule has its own tests.** Chapter 2.1: stripping stray dots turned "Tator Trading Co." into "Tator Trading Co" and vendor accuracy fell from 72% to 68%.
- [ ] **Formats that differ by country are tested both ways.** Chapter 2.2: the model read US month-first dates day-first, with the full rules in the prompt.
- [ ] **An LLM judge is checked against people before you trust it.** Chapter 1.3.
- [ ] **The hard cases have been tried:** instructions hidden in the input, other languages, one-line and very long inputs, empty fields. Chapter 6.3.

## Failure

- [ ] **Every model call has a deadline shorter than your users' patience,** set from your own p95. Chapter 6.1: 1 call in 100 on Gemini's free tier took over 30 seconds, and one model stalled on almost every call.
- [ ] **A reply only counts once it parses and its values are allowed.** Chapter 6.1: prose and refusals left tickets empty while every call "succeeded".
- [ ] **There's a fallback, and you know what it scores.** Chapter 6.1: our rules scored 94.4 on generated tickets and 48.0 on realistic ones.
- [ ] **Abandoned calls really stop,** and don't keep retrying and billing. Chapter 6.1: 12% more calls than tickets.
- [ ] **Personal data the task doesn't need is removed before it leaves, and you counted what got through.** Chapter 6.1: 120 to 0.

## Cost

- [ ] **The price per 1,000 items was measured, not estimated from word counts.** Chapter 5.1: the estimate was 638 input tokens a call and the bill said about 795, because the output schema is billed as input.
- [ ] **You know the price on your launch date.** Chapter 5.1: Gemini 3.6 Flash's price doubled on 1 January 2027.
- [ ] **The model you tested is one new accounts can get.** We planned on Gemini 2.5 Flash-Lite, and new API keys couldn't use it.

## Watching it

- [ ] **Each alert goes to the people who can act on it,** and a real outage doesn't page engineering for the model. Chapter 6.2.
- [ ] **Alert thresholds were set on quiet weeks, not copied.** Chapter 6.2: a label-mix threshold from a blog post fired on 10 quiet days a month.
- [ ] **A person checks a sample of live answers every day,** so there is some true quality number at all. Chapter 6.2.
- [ ] **Product changes reach the prompt.** Chapter 6.2: the launch the prompt didn't know about.
- [ ] **Scheduled jobs report when they didn't run.** GitHub skipped our first scheduled model run, and we only found out by checking.

## Outside the model

- [ ] **It was tested from where your users are.** Our newsletter signup came from a third-party script that was blocked in Pakistan, so part of the home page was blank there.

Written by the editors. Text CC BY 4.0.
