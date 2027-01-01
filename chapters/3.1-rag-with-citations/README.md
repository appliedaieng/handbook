# 3.1 RAG with citations, measured

Answer customer questions from a help centre, cite the articles you used, and measure the three parts separately: did the search find the right article, is the answer right, and do the citations hold up.

## 1. The task

> Larkspur's support team wants a help bot that answers customers from the
> help centre and links the articles it used, so an agent can check any answer
> in one click. A wrong answer with a link to the right article is still a
> wrong answer; a right answer with no link can't be checked. Done means a
> number for each part and a bot that says "I don't know" when the help centre
> doesn't cover the question.

RAG means retrieval-augmented generation: search first, then have a model write the answer from what the search found. It fails in three different places, so we score them separately.

## 2. Run it

From a clone of this repo (the harness is in `harness/`, standard library only):

```bash
cd chapters/3.1-rag-with-citations
./run_all.sh          # steps 0 and 1, no key, a few seconds
./run_model.sh        # steps 10 and 11, needs your key, about 160 calls
```

## 3. The eval set

- **The help centre:** 40 short Larkspur articles (`data/articles.jsonl`, written in `tools/corpus_source.py`). Three are old versions marked "replaced", with the date, as real help centres keep them. Larkspur is made up.
- **The questions:** 40 for test and 12 for dev (`tools/questions_source.py`), written in customers' words, mostly without the article's own keywords ("Our card bounced" for the article "When a payment fails"). Each lists the articles that support the answer and the facts a right answer must contain. Four test questions and one dev question aren't covered by the help centre at all.
- **No leaks:** the test questions and their labels were written before any step was run on them.

Six numbers, from `score.py`:

| Number | What it measures |
|---|---|
| Recall at 1, 3, 5 | The search: a supporting article is in the first 1, 3 or 5 results |
| Facts | The answer: it contains every fact the question needs |
| Citation precision | The citations: share of cited articles that really support the answer |
| Abstain | The "I don't know": uncovered questions answered as uncovered, with no citation |
| Quality | All of it: facts right, at least one citation, every citation good; or a correct "not covered" |

## 4. Baseline: paste the best article

Step 0 uses no model. It searches the help centre with BM25, the classic keyword ranking behind most search boxes, and returns the top article as the answer, citing it. That's what a customer gets from a search box today.

| Step 0, test | Quality | Recall at 1 | at 3 | at 5 | Facts | Citation precision | Abstain |
|---|---|---|---|---|---|---|---|
| Paste the top article | **65.0** | 70.3 | 78.4 | 89.2 | 73.0 | 70.3 | 0 |

A search box answers almost two thirds of the questions, because when the right article comes first, its text usually states the fact. It fails in two ways a model could fix: it never says "I don't know" (0 of 4), and when the customer's words differ from the article's, the right article isn't first. Four questions never find their article in the top 5 at all:

- "Can Larkspur call our server whenever a task changes?" (the article says *webhooks*)
- "Can a contractor see our board without us paying for another person?" (*guests*, *seats*)
- "The founder who set up our account is leaving. How do we hand over control?" (*owner*, *transfer*)
- "Our card bounced. Will we lose our data?" (*payment fails*)

## 5. Improvements, one at a time

### 5.1 Leave replaced articles out of the index

Step 1 drops the three articles marked "replaced" before building the search index. A search engine doesn't know that "replaced" means "wrong now".

| Step 1, test | Quality | Recall at 1 | at 3 | at 5 | Facts | Citation precision |
|---|---|---|---|---|---|---|
| Skip replaced | **67.5** (+2.5) | 73.0 | 78.4 | 89.2 | 75.7 | 73.0 |

For pasting one article, this barely matters: no replaced article was ever the top result, and the one question that changed moved because the index's word statistics shifted. It matters for the next step. In step 0, a replaced article was among the top 5 for 8 of the 40 questions, and a model reads all five. For "Does SSO work with Microsoft on the Team plan?", the second result was the old article that says SSO was on Team. Cleaning the index is a one-line fix that takes a wrong answer off the table before any model sees it.

### 5.2 A model writes the answer from the top 5, and cites them

Step 10 sends the question and step 1's top 5 articles, each with its id, to the model. The rules: use only the articles, cite every article used, never use a replaced one, and say "The help centre doesn't cover that." when the articles don't answer the question.

| Step 10, test | Quality | Facts | Citation precision | Abstain | Cost per 1,000 | p95 |
|---|---|---|---|---|---|---|
| Answer with citations | **77.5** (+10.0) | 78.4 | 96.9 | 100 | $0.21 | 7.9 s |

Two things got much better at once. The citations became trustworthy: 96.9% of cited articles support the answer, against 73.0% for pasting the top result. And the bot learned to say "I don't know": all 4 questions the help centre doesn't cover got "The help centre doesn't cover that." with no citation, where the search box answered all 4 with a wrong article. It never cited a replaced article.

Recall at 5 was the ceiling, as expected. The 4 questions whose article the search never found ("Our card bounced", the contractor, the founder leaving, the webhooks question) all got "The help centre doesn't cover that.": honest, but wrong, because the help centre does cover them. Two more were wrong in a way we didn't expect. "Does SSO work with Microsoft on the Team plan?" and "We're 3 people on Team paying monthly. What does that cost?" both had the right articles in the top 5, but each answer needs two articles together (SSO and plans; prices and seats). The model played it safe and said the help centre doesn't cover it.

### 5.3 Rewrite the search before searching

Step 11 adds one call before the search: the model turns the customer's question into help-centre words (for "bounced card", words like "failed payment" and "retry"), and the search runs on the question plus those words. Then step 10's answer step.

| Step 11, test | Quality | Recall at 5 | Facts | Citation precision | Abstain | Cost per 1,000 | p95 |
|---|---|---|---|---|---|---|---|
| Rewrite, then search | **87.5** (+10.0) | 100 | 89.2 | 97.2 | 100 | $0.30 | 32.0 s |

Recall at 5 went from 89.2 to 100: every answerable question now finds a supporting article in the top 5, and the card, contractor, founder and webhooks questions are answered and cited. The four uncovered questions still get "doesn't cover that". The cost is one more short call per question, about 40% more, $0.30 per 1,000 questions.

p95 rose from 7.9 to 32.0 seconds, and that one needs care. The median went from 0.9 to 3.6 seconds, as two calls should, but three questions took 32 to 45 seconds because the free tier paused or refused calls and the harness retried (89 calls for 40 questions, where 80 were needed). On a paid tier the slow end would look much closer to step 10's. The lesson for a real launch: measure latency on the tier you'll ship on.

What's left: the two questions that need two articles together, one answer about the Gantt chart that says "no" but doesn't point to the timeline view, and two misses that are our own scoring, in section 6.
## 6. What went wrong

- **Our fact checks are easy to pass by pasting.** "Facts" only checks that the right words appear. Step 0 pastes a whole article, so any fact stated in it counts, even though the customer still has to read the article to find it. That's part of why a search box scores 65. We kept the check simple and say so; chapter 1.3 shows how to check answers with a judge you've tested.
- **Our scorer is stricter than a reader.** Two of step 11's five misses are ours. "Ownership can be transferred" fails the fact check because the check wants the word "transfer", and "transferred" isn't that word. The answer about removing a seat mid-month also cites the article on removing a member, which does support it, but our labels list only the seats article, so citation precision counts it as wrong. We left both as they are: changing the labels after seeing the answers would be tuning the test to the system. A fairer check would accept word forms and a wider list of supporting articles, decided before the run.
- **Dev was too easy to learn from.** All 11 answerable dev questions found their article in the top 3, so dev gave no hint of the vocabulary problem the test set showed. A dev set has to be as hard as the real questions, or it can't guide you.

## 7. Your turn

Write five questions a real customer might ask about a product you know, with the articles that answer them, and add one the help centre can't answer. Run step 1 on them and look at recall at 5 before you write any prompt. This prepares you for **Brief #2: RAG with citations**, where citation precision is scored beside the answer.

## 8. Last tested

```
Last tested: 30 December 2026 (steps 10 and 11); 27 December 2026 (steps 0 and 1)
Models: none for steps 0 and 1; gemini-3.5-flash-lite (Google free tier, temperature 0) for steps 10 and 11
Harness: copy in harness/ (see harness/VERSION)
Results: results/*.json and results/*.preds.jsonl in this folder
```

Written by the editors.
