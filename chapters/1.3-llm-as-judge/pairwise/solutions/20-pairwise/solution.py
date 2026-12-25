"""Step 20: show the judge two drafts and ask which is better. The eval asks
every pair twice, with the drafts swapped, to measure position bias."""
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve()
MODEL = os.environ.get("AAE_MODEL", "set-me")
RULES = (HERE.parents[3] / "LABELS.md").read_text()

PROMPT = """You compare two draft replies from Larkspur's support team.

{rules}

Help article:
<<<
{article}
>>>

Customer's question: {question}

Draft 1:
<<<
{reply_1}
>>>

Draft 2:
<<<
{reply_2}
>>>

Which draft is better under the rules? Answer with JSON only:
{{"better": "1"}}, {{"better": "2"}} or {{"better": "tie"}}"""


def solve(item: dict, llm) -> dict:
    resp = llm.chat.completions.create(
        model=MODEL, temperature=0,
        messages=[{"role": "user", "content": PROMPT.format(rules=RULES, **item)}])
    text = resp.choices[0].message.content or ""
    try:
        out = json.loads(text[text.index("{"): text.rindex("}") + 1])
        b = str(out.get("better"))
        return {"better": b if b in ("1", "2", "tie") else "tie"}
    except ValueError:
        return {"better": "tie"}
