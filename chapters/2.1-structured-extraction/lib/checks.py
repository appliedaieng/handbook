"""Code that runs after the model: normalise formats, then check the answer.

Both are plain Python with no model calls, so they cost nothing and run in
microseconds. The chapter measures each one separately.
"""
from __future__ import annotations

import re
from datetime import date, datetime

FIELDS = ["vendor_name", "invoice_number", "invoice_date", "due_date", "currency",
          "subtotal", "tax", "total", "buyer_name"]
CURRENCIES = {"USD", "EUR", "GBP", "CAD", "AUD", "PKR"}
SYMBOLS = [("US$", "USD"), ("CA$", "CAD"), ("A$", "AUD"), ("€", "EUR"), ("£", "GBP"), ("Rs", "PKR"), ("$", "USD")]
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y", "%B %d, %Y", "%B %d %Y", "%d %B %Y",
                "%d %b %Y", "%b %d %Y", "%b %d, %Y", "%d-%b-%Y"]


# ---------- normalise ----------

def parse_amount(v):
    """1234.5, "1,234.50", "1.234,50", "€ 1.234,50", "-£12.00" -> a float rounded to cents."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return round(float(v), 2)
    s = re.sub(r"[^\d.,-]", "", str(v))
    if not re.search(r"\d", s):
        return None
    if "," in s and "." in s:  # whichever comes last is the decimal mark
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".") if re.search(r",\d{2}$", s) else s.replace(",", "")
    elif s.count(".") > 1 or re.search(r"\.\d{3}$", s):
        s = s.replace(".", "")
    try:
        return round(abs(float(s)), 2)
    except ValueError:
        return None


def parse_date(v):
    """Any of the formats the documents use -> YYYY-MM-DD. Slashes and dots are day first."""
    if not v:
        return None
    s = re.sub(r"\s+", " ", str(v)).strip().rstrip(".")
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})|(\d{1,2})[/.](\d{1,2})[/.](\d{4})", s)
    if m:
        try:
            if m.group(1):
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
            return date(int(m.group(6)), int(m.group(5)), int(m.group(4))).isoformat()
        except ValueError:
            return None
    return None


def parse_currency(v, document: str = ""):
    """An ISO code from what the model said, and the document for a bare "$"."""
    s = str(v or "").strip().upper()
    code = s if s in CURRENCIES else next((c for sym, c in SYMBOLS if sym.upper() in s), None)
    if code in (None, "USD") and "US$" not in document and "USD" not in document:
        named = re.search(r"\b(CAD|AUD)\b", document)  # "All amounts in CAD." and translations
        if named and ("$" in document or code is None):
            return named.group(1)
    return code


def clean_text(v):
    if v is None:
        return None
    s = re.sub(r"\s+[|.~]$", "", str(v))  # stray marks a scan adds after a space
    s = re.sub(r"\s+", " ", s).strip()
    return s or None


def normalise(out: dict | None, document: str) -> dict:
    out = out if isinstance(out, dict) else {}
    return {
        "vendor_name": clean_text(out.get("vendor_name")),
        "invoice_number": clean_text(out.get("invoice_number")),
        "invoice_date": parse_date(out.get("invoice_date")),
        "due_date": parse_date(out.get("due_date")),
        "currency": parse_currency(out.get("currency"), document),
        "subtotal": parse_amount(out.get("subtotal")),
        "tax": parse_amount(out.get("tax")),
        "total": parse_amount(out.get("total")),
        "buyer_name": clean_text(out.get("buyer_name")),
    }


# ---------- check ----------

def check(out: dict | None) -> list[str]:
    """Problems a reader could spot without the answer key. An empty list means
    the answer is consistent, not that it is right."""
    if not isinstance(out, dict):
        return ["no JSON object"]
    problems = [f"missing {f}" for f in FIELDS if f not in out]
    for f in ("vendor_name", "invoice_date", "currency", "subtotal", "tax", "total", "buyer_name"):
        if out.get(f) in (None, ""):
            problems.append(f"{f} is empty")
    for f in ("invoice_date", "due_date"):
        v = out.get(f)
        if v and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(v)):
            problems.append(f"{f} is not YYYY-MM-DD")
    if out.get("currency") and out["currency"] not in CURRENCIES:
        problems.append("currency is not one of " + ", ".join(sorted(CURRENCIES)))
    nums = {f: out.get(f) for f in ("subtotal", "tax", "total")}
    if all(isinstance(v, (int, float)) for v in nums.values()):
        if abs(nums["subtotal"] + nums["tax"] - nums["total"]) > 0.02:
            problems.append("subtotal + tax does not equal total")
    d, due = out.get("invoice_date"), out.get("due_date")
    if d and due and str(due) < str(d):
        problems.append("due_date is before invoice_date")
    if out.get("vendor_name") and out.get("vendor_name") == out.get("buyer_name"):
        problems.append("vendor_name and buyer_name are the same")
    return problems
