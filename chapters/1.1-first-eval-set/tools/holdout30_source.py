"""30 more hand-written tickets, data/holdout30.jsonl.

Written after the step 2 rules were frozen, and never used to change any
solution. This is the honest number for steps 1 and 2: the first 50 were read
during error analysis, so scores on them are optimistic. Labels follow LABELS.md.
"""
import json
from pathlib import Path

T = [
("h01", "enterprise", "email", "Production issue", "Larkspur isn't loading for anyone at our Berlin or Austin sites. Getting a gateway error.", "outage", "P1", ["no_keyword"]),
("h02", "free", "chat", "help", "app stuck on loading screen for me and my 2 coworkers since lunch", "outage", "P1", ["casual_tone"]),
("h03", "team", "web_form", "Reports broken", "The reports page throws an error for me only, so I can't send the weekly numbers to my boss today.", "bug", "P2", ["no_keyword"]),
("h04", "enterprise", "email", "Missing tasks", "About 200 tasks in the Q1 project are gone. Nobody deleted them. Please restore.", "bug", "P1", []),
("h05", "free", "email", "minor", "The tooltip on the archive button has a typo ('arcive').", "bug", "P3", []),
("h06", "team", "chat", "WHY IS THIS SO BAD", "the checkbox animation is laggy on my phone. honestly embarrassing", "bug", "P3", ["angry_but_minor"]),
("h07", "enterprise", "web_form", "Attachments", "PDF previews are blurry in the task panel. Downloading them works fine.", "bug", "P3", []),
("h08", "team", "email", "Comments not posting", "Hi, comments on tasks don't post, they just disappear when I hit enter. My team can't discuss anything. Thanks, Rui", "bug", "P2", ["calm_but_urgent"]),
("h09", "enterprise", "email", "Overbilled", "We downgraded to 50 seats on the 1st but were billed for 75. Please correct and credit us.", "billing", "P1", []),
("h10", "free", "chat", "card", "how do i change the card on file?", "billing", "P3", ["how_to_wording"]),
("h11", "team", "email", "Payment declined loop", "Our payment keeps getting declined and the banner says the workspace closes on Friday. The card works everywhere else.", "billing", "P2", []),
("h12", "enterprise", "web_form", "Quote", "Could you send a quote for 300 seats for next year's budget?", "billing", "P3", ["no_keyword"]),
("h13", "team", "chat", "pricing", "what's the price difference between team and enterprise?", "billing", "P3", ["no_keyword"]),
("h14", "enterprise", "email", "No one can log in", "Since your SSO change this morning, none of our staff can sign in. We are completely blocked.", "outage", "P1", ["calm_but_urgent"]),
("h15", "free", "email", "Locked", "I typed my password wrong too many times and now I'm locked out. Can't open my tasks for a deadline tonight.", "account_access", "P2", []),
("h16", "team", "web_form", "remove ex-employee", "How do I take away access for someone who left last week?", "account_access", "P3", ["how_to_wording"]),
("h17", "enterprise", "chat", "2FA for all", "Can we make two-factor sign-in mandatory for the whole workspace?", "account_access", "P3", []),
("h18", "free", "email", "Email change", "Please update my login from my old work address to my personal one.", "account_access", "P3", []),
("h19", "team", "email", "Guests", "How do I invite a contractor so they only see one project?", "how_to", "P4", []),
("h20", "enterprise", "chat", "export", "Is there a way to export a project as CSV for our records?", "how_to", "P3", []),
("h21", "free", "web_form", "recurring", "can tasks repeat automatically every week?", "how_to", "P4", ["no_keyword"]),
("h22", "team", "email", "Slack integration", "Where do I connect Slack so the team gets pinged when a task is assigned?", "how_to", "P4", []),
("h23", "enterprise", "email", "Calendar", "Where can I set up calendar sync for our team leads? This is taking ages to find!!", "how_to", "P3", ["angry_but_minor"]),
("h24", "free", "chat", "time log", "how do i log hours on a task?", "feature_request", "P4", ["how_to_wording"]),
("h25", "team", "email", "Gantt?", "Where's the Gantt view? Our PM swears she saw one in a demo.", "feature_request", "P4", ["how_to_wording"]),
("h26", "enterprise", "web_form", "Integration request", "We would like an API webhook when a task moves columns. Our engineers are waiting on this.", "feature_request", "P4", ["calm_but_urgent"]),
("h27", "free", "chat", "dark", "pls add dark mode 🙏", "feature_request", "P4", []),
("h28", "team", "email", "Budget field", "It'd be useful to track spend against a budget per project.", "feature_request", "P4", ["no_keyword"]),
("h29", "enterprise", "email", "Offline", "Our auditors work in a basement with no signal. Does the app work offline?", "feature_request", "P4", ["how_to_wording"]),
("h30", "team", "web_form", "Invoice + idea", "Can you resend November's invoice? Also, a timer on tasks would be great.", "billing", "P3", ["second_topic"]),
]

if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "data" / "holdout30.jsonl"
    with out.open("w") as f:
        for (i, plan, ch, subj, body, cat, pri, traps) in T:
            f.write(json.dumps({"id": i, "input": {"subject": subj, "body": body, "customer_plan": plan, "channel": ch},
                                "expected": {"category": cat, "priority": pri}, "meta": {"traps": traps}}) + "\n")
    print(f"wrote {len(T)} tickets to {out}")
