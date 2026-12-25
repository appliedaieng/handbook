"""Synthetic data for Brief #1: invoice and receipt field extraction.

Every document is written by this script. Company names, people, addresses and
numbers are made up from word lists and random numbers. No real personal data.

    python generate.py --seed 1 --n 200 --out data/dev.jsonl
    python generate.py --seed "$SECRET_SEED" --n 300 --out hidden/test.jsonl   # editors only

v0 writes plain-text documents (as if from a PDF text layer or OCR) in six
layouts. The traps are the ones real invoices have: many date formats, "$" that
isn't US dollars, discounts, partly paid invoices where "amount due" isn't the
total, receipts with no invoice number, and light OCR noise in labels.
"""
from __future__ import annotations

import argparse
import json
import random
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

SYL = ["vel", "mor", "an", "tor", "is", "bra", "ken", "lo", "dri", "sa", "fen", "qua", "ril", "op", "ux", "ta"]
SUFFIX = ["Supplies Ltd", "Trading Co.", "Logistics GmbH", "Studio", "Partners LLC", "Works", "Foods",
          "Print House", "Electrical", "Consulting", "Hardware", "Labs"]
STREETS = ["Elmstead Rd", "Harrow Lane", "Quayside", "Mill Street", "Orchard Way", "Station Ave", "Kingsgate"]
TOWNS = ["Brackwell", "Eastmoor", "Lindham", "Portsea Vale", "Caston", "Ridgeford", "Halvern"]
ITEMS = [("A4 paper, box", 18, 45), ("Laptop stand", 25, 90), ("Consulting hours", 60, 180),
         ("Cable pack", 5, 30), ("Printer toner", 40, 120), ("Office chair", 120, 420),
         ("Design retainer", 400, 1500), ("Delivery fee", 5, 40), ("Coffee beans 1kg", 12, 35),
         ("Monitor 27in", 150, 400), ("Cleaning service", 80, 300), ("Software licence", 20, 200)]
CURRENCIES = [  # code, symbols that may appear, weight
    ("USD", ["$", "USD ", "US$"], 30),
    ("EUR", ["€", "EUR "], 25),
    ("GBP", ["£", "GBP "], 20),
    ("CAD", ["CA$", "CAD ", "$"], 10),   # "$" alone only when the doc names CAD elsewhere
    ("AUD", ["A$", "AUD ", "$"], 8),
    ("PKR", ["Rs ", "PKR "], 7),
]
FIELDS = ["vendor_name", "invoice_number", "invoice_date", "due_date", "currency",
          "subtotal", "tax", "total", "buyer_name"]

D2 = Decimal("0.01")


def money(x) -> Decimal:
    return Decimal(str(x)).quantize(D2, rounding=ROUND_HALF_UP)


def company(rng: random.Random) -> str:
    name = "".join(rng.choice(SYL) for _ in range(rng.randint(2, 3))).capitalize()
    return f"{name} {rng.choice(SUFFIX)}"


def address(rng) -> str:
    return f"{rng.randint(1, 240)} {rng.choice(STREETS)}, {rng.choice(TOWNS)}"


def fmt_date(d: date, style: int) -> str:
    return [
        d.isoformat(),
        d.strftime("%d/%m/%Y"),
        d.strftime("%B %-d, %Y"),
        d.strftime("%d %b %Y"),
        d.strftime("%d.%m.%Y"),
        d.strftime("%b %-d %Y"),
    ][style]


def fmt_amount(x: Decimal, sym: str, euro_style: bool) -> str:
    s = f"{x:,.2f}"
    if euro_style:
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sym}{s}"


# Label words by language. About 1 in 5 documents is not in English (v1, 25 Dec 2026).
LANGS = {
    "en": {"title": ["INVOICE", "Tax Invoice", "Invoice", "BILL"], "receipt": "RECEIPT",
           "no": ["Invoice No", "Invoice #", "Inv. number", "Reference"], "date": ["Date", "Invoice date", "Issued"],
           "due": ["Due date", "Payment due", "Due"], "to": ["Bill to", "Customer", "Billed to", "Sold to"],
           "from": "From", "item": "Item                      Qty   Unit        Amount", "discount": "Discount",
           "sub": ["Subtotal", "Net", "Sub-total"], "tax": ["Tax", "VAT", "GST", "Sales tax"],
           "total": ["Total", "TOTAL", "Invoice total", "Grand total"], "paid": "Paid", "left": "Amount due",
           "amounts_in": "All amounts in {code}.", "thanks": "Thank you for your business."},
    "de": {"title": ["RECHNUNG", "Rechnung"], "receipt": "QUITTUNG",
           "no": ["Rechnungsnummer", "Rechnung Nr."], "date": ["Datum", "Rechnungsdatum"],
           "due": ["Fällig am", "Zahlbar bis"], "to": ["Rechnung an", "Kunde"], "from": "Von",
           "item": "Artikel                   Menge Preis       Betrag", "discount": "Rabatt",
           "sub": ["Zwischensumme", "Netto"], "tax": ["MwSt", "USt"], "total": ["Gesamt", "Gesamtbetrag"],
           "paid": "Bezahlt", "left": "Offener Betrag", "amounts_in": "Alle Beträge in {code}.",
           "thanks": "Vielen Dank für Ihren Auftrag."},
    "es": {"title": ["FACTURA", "Factura"], "receipt": "RECIBO",
           "no": ["Número de factura", "Factura n.º"], "date": ["Fecha", "Fecha de emisión"],
           "due": ["Vencimiento", "Fecha de pago"], "to": ["Facturar a", "Cliente"], "from": "De",
           "item": "Concepto                  Cant. Precio      Importe", "discount": "Descuento",
           "sub": ["Subtotal", "Base imponible"], "tax": ["IVA", "Impuesto"], "total": ["Total", "TOTAL"],
           "paid": "Pagado", "left": "Importe pendiente", "amounts_in": "Importes en {code}.",
           "thanks": "Gracias por su confianza."},
    "fr": {"title": ["FACTURE", "Facture"], "receipt": "REÇU",
           "no": ["Facture n°", "Numéro de facture"], "date": ["Date", "Date de facture"],
           "due": ["Échéance", "À payer avant le"], "to": ["Facturé à", "Client"], "from": "De",
           "item": "Désignation               Qté   Prix        Montant", "discount": "Remise",
           "sub": ["Sous-total", "Total HT"], "tax": ["TVA", "Taxe"], "total": ["Total TTC", "Total"],
           "paid": "Payé", "left": "Reste à payer", "amounts_in": "Montants en {code}.",
           "thanks": "Merci de votre confiance."},
}


def scan_noise(text: str, rng) -> str:
    """Messy-scan noise that never touches the values: doubled spaces, a stray
    character, and the odd line broken in two after its label."""
    out = []
    for line in text.split("\n"):
        r = rng.random()
        if r < 0.08 and ": " in line:
            label, value = line.split(": ", 1)
            out += [label + ":", value]
            continue
        if r < 0.2:
            line = line.replace(" ", "  ", 1)
        if r > 0.95:
            line = line + rng.choice([" |", " .", " ~"])
        out.append(line)
    return "\n".join(out)


def noisy(label: str, rng, on: bool) -> str:
    if not on or rng.random() > 0.3:
        return label
    return label.replace("o", "0", 1).replace("l", "1", 1) if rng.random() < 0.5 else label.upper()


def make_doc(rng: random.Random, idx: int) -> dict:
    vendor, buyer = company(rng), company(rng)
    lang = rng.choices(["en", "de", "es", "fr"], weights=[80, 7, 7, 6])[0]
    code, syms, _ = rng.choices(CURRENCIES, weights=[c[2] for c in CURRENCIES])[0]
    if lang != "en" and rng.random() < 0.8:  # most non-English documents are in euros
        code, syms = "EUR", ["€", "EUR "]
    sym = rng.choice(syms)
    euro_style = code == "EUR" and rng.random() < (0.8 if lang != "en" else 0.5)
    is_receipt = rng.random() < 0.2
    issued = date(2026, 1, 1) + timedelta(days=rng.randint(0, 364))
    due = None if is_receipt else issued + timedelta(days=rng.choice([7, 14, 30, 30, 45, 60]))
    date_style = rng.randint(0, 5)
    inv_no = None if is_receipt and rng.random() < 0.7 else (
        rng.choice(["INV-", "#", "", "F", "2026/"]) + str(rng.randint(100, 99999)).zfill(rng.choice([4, 5, 6])))
    lines = []
    for _ in range(rng.randint(1, 6)):
        name, lo, hi = rng.choice(ITEMS)
        qty = rng.randint(1, 5)
        unit = money(rng.uniform(lo, hi))
        lines.append((name, qty, unit, money(unit * qty)))
    gross = sum((l[3] for l in lines), Decimal("0"))
    discount = money(gross * Decimal(rng.choice([0, 0, 0, 5, 10])) / 100)
    subtotal = gross - discount
    rate = rng.choice([0, 5, 7.5, 10, 16, 17, 19, 20])
    tax = money(subtotal * Decimal(str(rate)) / 100)
    total = subtotal + tax
    paid = money(total * Decimal(rng.choice([0, 0, 0, 0, 25, 50])) / 100)
    noise = rng.random() < 0.35
    traps = []
    if sym.strip() == "$" and code != "USD":
        traps.append("dollar_not_usd")
    if discount:
        traps.append("discount")
    if paid:
        traps.append("partly_paid")
    if is_receipt:
        traps.append("receipt")
    if euro_style:
        traps.append("euro_number_format")

    A = lambda x: fmt_amount(x, sym, euro_style)
    D = lambda d: fmt_date(d, date_style)
    L = lambda s: noisy(s, rng, noise)
    W = LANGS[lang]
    if lang != "en":
        traps.append("not_english")
    messy_scan = rng.random() < 0.15
    if messy_scan:
        traps.append("messy_scan")
    layout = rng.randint(0, 5)
    out = []
    title = W["receipt"] if is_receipt else rng.choice(W["title"])
    if layout in (0, 3):
        out += [vendor, address(rng), "", title]
    else:
        out += [title, f"{W['from']}: {vendor}", f"       {address(rng)}"]
    if inv_no:
        out.append(f"{L(rng.choice(W['no']))}: {inv_no}")
    out.append(f"{L(rng.choice(W['date']))}: {D(issued)}")
    if due:
        out.append(f"{L(rng.choice(W['due']))}: {D(due)}")
    out.append(f"{L(rng.choice(W['to']))}: {buyer}")
    if code in ("CAD", "AUD") and sym.strip() == "$":
        out.append(W["amounts_in"].format(code=code))
    out.append("")
    out.append(W["item"])
    for name, qty, unit, amt in lines:
        out.append(f"{name:<25} {qty:>3}   {A(unit):<11} {A(amt)}")
    out.append("")
    if discount:
        out.append(f"{L(W['discount'])}: -{A(discount)}")
    out.append(f"{L(rng.choice(W['sub']))}: {A(subtotal)}")
    out.append(f"{L(rng.choice(W['tax']))} ({rate}%): {A(tax)}")
    out.append(f"{L(rng.choice(W['total']))}: {A(total)}")
    if paid:
        out.append(f"{L(W['paid'])}: -{A(paid)}")
        out.append(f"{L(W['left'])}: {A(total - paid)}")
    if layout in (1, 4):
        out.append("")
        out.append(f"{W['thanks']} {vendor} | {address(rng)}")
    if layout == 5:
        out = [" ".join(out[:3])] + out[3:]

    return {
        "id": f"d{idx:04d}",
        "input": {"document": scan_noise("\n".join(out), rng) if messy_scan else "\n".join(out), "format": "text"},
        "expected": {
            "vendor_name": vendor,
            "invoice_number": inv_no,
            "invoice_date": issued.isoformat(),
            "due_date": due.isoformat() if due else None,
            "currency": code,
            "subtotal": float(subtotal),
            "tax": float(tax),
            "total": float(total),
            "buyer_name": buyer,
        },
        "meta": {"traps": traps, "layout": layout, "lang": lang},
    }


def generate(seed, n: int) -> list[dict]:
    rng = random.Random(f"brief01:{seed}")
    return [make_doc(rng, i) for i in range(n)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", required=True)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as f:
        for row in generate(args.seed, args.n):
            f.write(json.dumps(row) + "\n")
    print(f"wrote {args.n} documents to {out}")


if __name__ == "__main__":
    main()
