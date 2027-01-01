"""The production system: chapter 1.1's step 10, unchanged, with version 1 of the rules.

This is what runs all month in chapter 6.2. Its prompt still says Larkspur has no
Gantt view after the launch on day 20, because nobody updated it."""
import json
from pathlib import Path

MODEL = "gemini-3.5-flash-lite"  # the model chapter 1.1's numbers were measured on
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
    )
    text = resp.choices[0].message.content or ""
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        return json.loads(text[start:end])
    except ValueError:
        return {"category": "bug", "priority": "P3"}
