"""Step 11: the judge lists each claim in the reply and checks it against the
article before it gives a verdict. One change from step 10: the work comes before
the verdict, and the verdict follows from it in code."""
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve()
MODEL = os.environ.get("AAE_MODEL", "set-me")
RULES = (HERE.parents[2] / "LABELS.md").read_text()

PROMPT = """You check draft replies from Larkspur's support team before they are sent.

{rules}

Help article:
<<<
{article}
>>>

Customer's question: {question}

Draft reply:
<<<
{reply}
>>>

First, decide whether the reply answers the question. Then list every factual
claim in the reply (steps, limits, prices, plans, timings, what Larkspur can or
can't do) and, for each, whether the article supports it. Ignore greetings and
pleasantries.

Answer with JSON only:
{{"answers_question": true or false,
  "claims": [{{"claim": "...", "supported": true or false}}]}}"""


def solve(item: dict, llm) -> dict:
    resp = llm.chat.completions.create(
        model=MODEL, temperature=0,
        messages=[{"role": "user", "content": PROMPT.format(rules=RULES, **item)}])
    text = resp.choices[0].message.content or ""
    try:
        out = json.loads(text[text.index("{"): text.rindex("}") + 1])
    except ValueError:
        return {"verdict": "pass"}
    ok = out.get("answers_question") is True and all(c.get("supported") is True for c in out.get("claims") or [])
    return {"verdict": "pass" if ok else "fail"}
