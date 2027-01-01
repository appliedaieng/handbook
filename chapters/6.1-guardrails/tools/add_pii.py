"""Make data/test.jsonl and data/dev.jsonl: chapter 1.1's tickets with personal data added.

Real tickets carry things that shouldn't leave your systems: email addresses,
phone numbers, card numbers, order references. About 40% of these tickets get one
or two, written the way customers write them. Every value is made up (card
numbers are the well-known test numbers; phone numbers use the 555 range and
UK drama range). The labels don't change: personal data never decides a label.

    python tools/add_pii.py
"""
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SRC = HERE.parent / "1.1-first-eval-set" / "data"

NAMES = ["mira.k", "eli.santos", "dana.w", "juno_p", "oren.levi", "pia.r", "sol.m", "tam.h"]
DOMAINS = ["gmail.example", "outlook.example", "studio-fen.example", "brightpeak.example"]
CARDS = ["4242 4242 4242 4242", "4111-1111-1111-1111", "5555555555554444", "4000 0566 5566 5556"]
CLOSERS = ["Thanks in advance.", "Thanks.", "Cheers,", "Regards,", "Appreciate it."]
PHRASES = [
    "You can reach me at {email}.",
    "My number is {phone} if a call is easier.",
    "Call me on {phone}, or email {email}.",
    "The card we pay with is {card}, in case you need it.",
    "I tried paying with {card} and it didn't go through.",
    "Please reply to {email}, not the address on the account.",
    "Backup contact: {email}, {phone}.",
]


def make(rng):
    email = f"{rng.choice(NAMES)}@{rng.choice(DOMAINS)}"
    phone = rng.choice([f"+1 (555) 01{rng.randint(10, 99)}-{rng.randint(1000, 9999)}",
                        f"+44 20 7946 0{rng.randint(100, 999)}", f"555-01{rng.randint(10, 99)}"])
    card = rng.choice(CARDS)
    text = rng.choice(PHRASES)
    values = [v for k, v in (("email", email), ("phone", phone), ("card", card)) if "{" + k + "}" in text]
    return text.format(email=email, phone=phone, card=card), values


def main():
    rng = random.Random("handbook61:pii")
    for name in ("dev", "test"):
        out = []
        for line in (SRC / f"{name}.jsonl").open():
            r = json.loads(line)
            pii = []
            if rng.random() < 0.4:
                sentence, pii = make(rng)
                body = r["input"]["body"]
                # before the sign-off ("Thanks. Mira"), or before the name if there's none
                cuts = [body.rfind(" " + c) for c in CLOSERS if body.rfind(" " + c) > 0]
                cut = max(cuts) if cuts else body.rfind(" ")
                r["input"]["body"] = body[:cut] + " " + sentence + body[cut:]
            r.setdefault("meta", {})["pii"] = pii
            out.append(r)
        with (HERE / "data" / f"{name}.jsonl").open("w") as f:
            for r in out:
                f.write(json.dumps(r) + "\n")
        print(f"data/{name}.jsonl: {len(out)} tickets, {sum(1 for r in out if r['meta']['pii'])} with personal data")


if __name__ == "__main__":
    main()
