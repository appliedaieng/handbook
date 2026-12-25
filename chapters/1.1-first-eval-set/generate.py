"""Synthetic data for Brief #0: support ticket triage.

Every ticket is written by this script from templates and word lists. The
company ("Larkspur", a fictional project-management app), customers and
details are made up. No real personal data.

    python generate.py --seed 1 --n 200 --out data/dev.jsonl
    python generate.py --seed "$SECRET_SEED" --n 300 --out hidden/test.jsonl   # editors only

Labels follow written rules (see LABELS.md), so a careful reader can get every
item right. The traps are the ones real support queues have: angry tone on a
small problem, calm tone on a big one, two issues in one ticket, and the
customer's plan changing the priority.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

CATEGORIES = ["billing", "bug", "account_access", "feature_request", "how_to", "outage"]
PRIORITIES = ["P1", "P2", "P3", "P4"]
PLANS = ["free", "team", "enterprise"]
CHANNELS = ["email", "chat", "web_form"]

FIRST = ["Ari", "Bex", "Cato", "Dana", "Eli", "Fen", "Gus", "Hana", "Ivo", "Juno",
         "Kit", "Lio", "Mira", "Nico", "Oren", "Pia", "Quin", "Rui", "Sol", "Tam"]
TEAMS = ["design team", "ops crew", "sales pod", "studio", "agency", "lab", "finance team"]
# Larkspur has these features (a "how do I" about them is how_to) ...
EXISTING = ["recurring tasks", "CSV export", "calendar sync", "custom fields", "guest access", "Slack alerts"]
# ... and doesn't have these (asking how to use them is a feature_request). Listed in LABELS.md.
MISSING = ["Gantt view", "time tracking", "dark mode", "API webhooks", "offline mode", "budget tracking"]
SCREENS = ["board view", "task panel", "reports page", "settings page", "inbox", "timeline"]

OPENERS_ANGRY = ["This is ridiculous.", "Honestly, I'm fed up.", "Seriously??", "Third time writing about this.",
                 "Unacceptable.", "I can't believe this is still happening."]
OPENERS_CALM = ["Hi there,", "Hello,", "Hi team,", "Good morning,", "Hey,"]
CLOSERS = ["Thanks.", "Cheers,", "Thanks in advance.", "Regards,", "Appreciate it.", ""]


def _sign(rng: random.Random) -> str:
    return rng.choice(FIRST)


def _bug(rng, severe: bool):
    screen = rng.choice(SCREENS)
    if severe:
        body = rng.choice([
            f"Every time anyone on our {rng.choice(TEAMS)} opens the {screen}, it crashes and we lose unsaved edits. We can't work.",
            f"Tasks we edited this morning have reverted. Changes from the last few hours are gone from the {screen}.",
            f"Saving any task fails with 'Error 500'. Nobody here can save anything.",
            f"Not sure if it's on our side, but since the update yesterday the {screen} wipes the description whenever two of us edit a task. We've lost a few days of notes.",
            f"Quick one: attachments uploaded today open as empty files, so the whole {rng.choice(TEAMS)} is stuck waiting on them.",
        ])
        return "Can't save work", body, True
    body = rng.choice([
        f"The {screen} shows the wrong due date when I switch time zones. Refreshing fixes it.",
        f"The icons in the {screen} overlap on small screens. Not blocking, just looks off.",
        f"Sorting by assignee in the {screen} puts people with accents at the end.",
        f"Drag and drop in the {screen} sometimes needs two tries.",
        f"The status dropdown in the {screen} slows down when a project has 500+ tasks.",
        f"Scrolling down in the {screen} jumps back to the top now and then.",
        f"Nothing major, but the {screen} shows yesterday's avatar for one teammate.",
    ])
    return rng.choice(["Small bug", "Glitch in " + screen, "Something odd"]), body, False


def _billing(rng, severe: bool):
    if severe:
        body = rng.choice([
            "We were charged twice this month and our card is now over its limit. Please refund the duplicate.",
            "Our payment failed and the account says it will be locked tomorrow. The card is fine, please check.",
        ])
        return "Charged twice", body, True
    body = rng.choice([
        "Can you send last month's invoice with our company tax number on it?",
        "How do I switch from monthly to yearly billing?",
        "Where do I download all our invoices for the year? Our accountant is asking.",
        "We removed two seats. When does the next invoice show the lower amount?",
    ])
    return rng.choice(["Invoice question", "Billing", "Question about our bill"]), body, False


def _access(rng, severe: bool):
    if severe:
        body = rng.choice([
            "Our only admin left the company and nobody can get into admin settings now. We need to add new users today.",
            "I'm locked out after the 2FA reset and I'm the account owner. Our team can't be managed until I'm back in.",
        ])
        return "Locked out", body, True
    body = rng.choice([
        "The password reset email takes ages to arrive. It came after 20 minutes, but can that be faster?",
        "How do I change the email address I sign in with?",
        "Where do I turn on two-factor sign-in for my own account?",
        "I'd like to remove an old device from my login sessions.",
    ])
    return rng.choice(["Login question", "Account", "Sign-in"]), body, False


def _feature(rng):
    f = rng.choice(MISSING)
    body = rng.choice([
        f"It would be great to have {f}. We use it a lot in other tools.",
        f"Any plans for {f}? Our {rng.choice(TEAMS)} keeps asking.",
        f"Feature idea: {f}, with an option per project.",
        f"How do I turn on {f}? I looked everywhere in settings.",          # trap: reads like how_to
        f"Where is {f}? A colleague said every app has it now.",
    ])
    return rng.choice(["Feature idea", f"Request: {f}", "Suggestion"]), body


def _howto(rng):
    f = rng.choice(EXISTING)
    body = rng.choice([
        f"Where do I turn on {f}? I can't find it in settings.",
        f"How do I set up {f} for a whole project at once?",
        f"Is there a guide for {f}? We just moved over from another tool.",
        f"We'd love to use {f} but can't work out where it lives. Is it on our plan?",
    ])
    return rng.choice(["How do I...", "Quick question", f"{f} help"]), body


def _outage(rng):
    body = rng.choice([
        "The whole app shows a blank page for everyone in our office, on every browser.",
        "Nothing loads. The status page says all fine, but none of us can open any project.",
        "Sync stopped for all our users about an hour ago. Mobile and web both stuck.",
        "Is it just us? Projects spin forever for the whole company since 9am, on phones and laptops.",
        "Everyone in our three offices gets a timeout when opening Larkspur. Started 20 minutes ago.",
    ])
    return rng.choice(["App down?", "Nothing loads", "URGENT: site down"]), body


def priority_for(category: str, severe: bool, plan: str) -> str:
    """The written labelling rules. See LABELS.md."""
    if category == "outage":
        return "P1"
    if category in ("bug", "billing", "account_access"):
        if severe:
            return "P1" if plan == "enterprise" else "P2"
        return "P3"
    if category == "how_to":
        return "P3" if plan == "enterprise" else "P4"
    return "P4"  # feature_request


def make_ticket(rng: random.Random, idx: int) -> dict:
    category = rng.choices(CATEGORIES, weights=[18, 24, 14, 16, 18, 10])[0]
    plan = rng.choices(PLANS, weights=[35, 35, 30])[0]
    severe = False
    if category == "bug":
        subject, body, severe = _bug(rng, rng.random() < 0.45)
    elif category == "billing":
        subject, body, severe = _billing(rng, rng.random() < 0.4)
    elif category == "account_access":
        subject, body, severe = _access(rng, rng.random() < 0.4)
    elif category == "feature_request":
        subject, body = _feature(rng)
    elif category == "how_to":
        subject, body = _howto(rng)
    else:
        subject, body = _outage(rng)

    traps = []
    # Trap: angry tone on a low-priority ticket, or calm tone on an urgent one.
    if severe or category == "outage":
        opener = rng.choice(OPENERS_CALM)
        if rng.random() < 0.5:
            traps.append("calm_but_urgent")
    else:
        if rng.random() < 0.3:
            opener = rng.choice(OPENERS_ANGRY)
            subject = subject.upper() + "!!!"
            traps.append("angry_but_minor")
        else:
            opener = rng.choice(OPENERS_CALM)
    # Trap: a second, minor topic tacked on. The label is the main issue (the first one).
    extra = ""
    if rng.random() < 0.2:
        _, extra_body = _feature(rng) if category != "feature_request" else _howto(rng)
        extra = " Also, unrelated: " + extra_body[0].lower() + extra_body[1:]
        traps.append("second_topic")

    text = f"{opener} {body}{extra} {rng.choice(CLOSERS)} {_sign(rng)}".strip()
    return {
        "id": f"t{idx:04d}",
        "input": {
            "subject": subject,
            "body": text,
            "customer_plan": plan,
            "channel": rng.choice(CHANNELS),
        },
        "expected": {"category": category, "priority": priority_for(category, severe, plan)},
        "meta": {"traps": traps},
    }


def generate(seed: str | int, n: int) -> list[dict]:
    rng = random.Random(f"brief00:{seed}")
    return [make_ticket(rng, i) for i in range(n)]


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
    print(f"wrote {args.n} tickets to {out}")


if __name__ == "__main__":
    main()
