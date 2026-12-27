"""Chapter 1.1 step 10 with one change: the answer is capped at 64 output tokens.

The JSON answer is about 17 tokens, so 64 never cuts it short, and the gateway can
reserve a few hundredths of a cent per call instead of a full 4,096-token answer."""
import json
import os
from pathlib import Path

# Any model the gateway lists (`python -m aae models`). Set it here or export AAE_MODEL.
MODEL = os.environ.get("AAE_MODEL", "set-me")
RULES = (Path(__file__).resolve().parents[3] / "1.1-first-eval-set" / "LABELS.md").read_text()

PROMPT = """You triage support tickets for Larkspur, a project-management app.
Follow these rules exactly:

{rules}

Ticket (customer plan: {plan}, channel: {channel})
Subject: {subject}
Body: {body}

Answer with JSON only: {{"category": "...", "priority": "P1|P2|P3|P4"}}"""


def solve(item: dict, llm) -> dict:
    resp = llm.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": PROMPT.format(
            rules=RULES, plan=item["customer_plan"], channel=item["channel"],
            subject=item["subject"], body=item["body"])}],
        temperature=0,
        max_tokens=64,
    )
    text = resp.choices[0].message.content or ""
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        return json.loads(text[start:end])
    except ValueError:
        return {"category": "bug", "priority": "P3"}
