"""Step 30: a long prompt that should be cheap, if the provider's cache works.

The rules plus 26 worked examples from the dev set (every trap at least twice), then
the document. The rules and examples are the same on every call and come first, so
after the first call the provider can serve them from its cache at a tenth of the
input price. The gateway reports how many prompt tokens were cached and bills them
at the cached price (harness/aae/prices.json). Run on the first 30 test invoices.

It runs on Gemini 3.6 Flash, with low thinking as in chapter 2.2. Google's pricing
page lists context caching as not available on the free tier for 3.1 Flash-Lite,
and free for 3.6 Flash; its caching page lists 4,096 tokens as the smallest prompt
3.6 Flash caches.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[3] / "2.2-cheap-model-wins"
sys.path.insert(0, str(HERE / "lib"))
from checks import FIELDS, normalise  # noqa: E402
from extract import LABELS, SCHEMA, _parse  # noqa: E402

MODEL = "gemini-3.6-flash"
N_EXAMPLES = 26  # about 6,000 tokens: well over the 4,096 that Google lists as the smallest cacheable prompt


def _examples() -> str:
    rows = [json.loads(line) for line in (HERE / "data" / "dev.jsonl").open()]
    chosen, seen = [], {}
    for r in rows:  # first, every trap twice, in dev-set order
        traps = r["meta"].get("traps", [])
        if any(seen.get(t, 0) < 2 for t in traps):
            chosen.append(r)
            for t in traps:
                seen[t] = seen.get(t, 0) + 1
    chosen += [r for r in rows if r not in chosen][: max(0, N_EXAMPLES - len(chosen))]
    parts = []
    for n, r in enumerate(chosen, 1):
        parts.append(f"Example {n}\nDocument:\n<<<\n{r['input']['document']}\n>>>\n"
                     f"Answer: {json.dumps(r['expected'], ensure_ascii=False)}")
    return "\n\n".join(parts)


# Everything that doesn't change from call to call goes first, in one fixed string.
PREFIX = f"""Extract fields from invoices and receipts. Follow these rules exactly:

{LABELS}

Answer with one JSON object with exactly these keys: {", ".join(FIELDS)}

Worked examples:

{_examples()}

Now the document to extract:
"""


def solve(item: dict, llm) -> dict:
    doc = item["document"]
    resp = llm.chat.completions.create(
        model=MODEL, temperature=0, max_tokens=300, reasoning_effort="low",
        messages=[{"role": "user", "content": PREFIX + f"<<<\n{doc}\n>>>"}],
        response_format={"type": "json_schema",
                         "json_schema": {"name": "invoice", "schema": SCHEMA, "strict": True}},
    )
    return normalise(_parse(resp.choices[0].message.content or ""), doc)
