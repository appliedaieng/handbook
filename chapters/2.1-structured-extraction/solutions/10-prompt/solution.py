"""Step 10: one prompt, one model call, JSON parsed from the reply (the Brief #1 starter)."""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "lib"))
from checks import FIELDS, check, normalise  # noqa: E402,F401

# Any model the gateway lists (`python -m aae models`). Set it here or export AAE_MODEL.
MODEL = os.environ.get("AAE_MODEL", "set-me")
RULES = (HERE.parents[2] / "LABELS.md").read_text()

PROMPT = """Extract fields from this document. Follow these rules exactly:

{rules}

Document:
<<<
{doc}
>>>

Answer with one JSON object with exactly these keys: {keys}"""


def _parse(text: str):
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        out = json.loads(text[start:end])
        return out if isinstance(out, dict) else None
    except ValueError:
        return None


def solve(item: dict, llm) -> dict:
    resp = llm.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": PROMPT.format(rules=RULES, doc=item["document"], keys=", ".join(FIELDS))}],
        temperature=0,
    )
    out = _parse(resp.choices[0].message.content or "") or {}
    return {f: out.get(f) for f in FIELDS}
