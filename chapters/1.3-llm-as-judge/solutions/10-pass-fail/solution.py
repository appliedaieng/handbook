"""Step 10: an LLM judge with the rules, asked for a verdict only."""
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve()
MODEL = os.environ.get("AAE_MODEL", "set-me")  # or export AAE_MODEL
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

Answer with JSON only: {{"verdict": "pass"}} or {{"verdict": "fail"}}"""


def solve(item: dict, llm) -> dict:
    resp = llm.chat.completions.create(
        model=MODEL, temperature=0,
        messages=[{"role": "user", "content": PROMPT.format(rules=RULES, **item)}])
    text = resp.choices[0].message.content or ""
    try:
        out = json.loads(text[text.index("{"): text.rindex("}") + 1])
        return {"verdict": "fail" if out.get("verdict") == "fail" else "pass"}
    except ValueError:
        return {"verdict": "pass"}
