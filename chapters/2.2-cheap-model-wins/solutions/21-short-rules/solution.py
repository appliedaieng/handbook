"""Step 21: the cheapest model with a short rule list instead of all of LABELS.md.

The full rules are about 600 tokens and every document pays for them. These ten
lines carry the same decisions. Tests whether the long prompt earns its cost.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from extract import extract  # noqa: E402

MODEL = "gemini-3.1-flash-lite"
SHORT = """- vendor_name: who issued it, even if payment goes to someone else
- buyer_name: who is billed, not who goods ship to
- invoice_number: as printed; null on a receipt with none
- dates: YYYY-MM-DD; slashes and dots are day first unless the document says MM/DD/YYYY
- currency: USD, EUR, GBP, CAD, AUD or PKR; a bare $ is USD unless the document names CAD or AUD
- subtotal: after discount, before tax; if prices include tax, total minus tax
- tax: the amount, not the rate
- total: this invoice including tax; not the amount due after a part payment or with a previous balance
- amounts: plain numbers; O and l inside an amount are 0 and 1
- null when the field isn't shown"""


def solve(item: dict, llm) -> dict:
    return extract(llm, MODEL, item["document"], rules=SHORT)
