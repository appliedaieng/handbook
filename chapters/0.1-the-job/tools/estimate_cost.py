"""Price a model-based triage feature before building it.

Counts the characters the Brief #0 starter prompt would send for each ticket,
turns them into tokens at about 4 characters per token, and multiplies by a
model's listed price. This is an estimate: the measured number comes from the
gateway (Handbook 1.1, step 10).

    python tools/estimate_cost.py ../1.1-first-eval-set/data/test.jsonl 0.10 0.50
"""
import json
import sys
from pathlib import Path

CH11 = Path(__file__).resolve().parents[2] / "1.1-first-eval-set"
sys.path.insert(0, str(CH11 / "solutions" / "10-llm-prompt"))
from solution import PROMPT, RULES  # noqa: E402

OUTPUT_TOKENS = 20  # {"category": "account_access", "priority": "P2"} is about 15 to 20 tokens


def main(data, price_in, price_out):
    rows = [json.loads(l) for l in open(data)]
    chars = [len(PROMPT.format(rules=RULES, plan=r["input"]["customer_plan"], channel=r["input"]["channel"],
                               subject=r["input"]["subject"], body=r["input"]["body"])) for r in rows]
    tokens_in = sum(chars) / len(chars) / 4
    per_1k = 1000 * (tokens_in * float(price_in) + OUTPUT_TOKENS * float(price_out)) / 1e6
    print(f"{len(rows)} tickets, about {tokens_in:,.0f} input tokens and {OUTPUT_TOKENS} output tokens each")
    print(f"estimated ${per_1k:.3f} per 1,000 tickets at ${price_in} in / ${price_out} out per 1M tokens")


if __name__ == "__main__":
    main(*sys.argv[1:4])
