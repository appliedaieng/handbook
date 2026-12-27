"""30 new hand-written tickets for chapter 1.2, data/fresh30.jsonl.

Chapter 1.1's holdout was read in that chapter's last step, so it can no longer
give an honest number. These 30 were written and labelled by LABELS.md on
27 December 2026, before any step in this chapter was run on them. Same mix as
real support: mostly non-blocking questions, a few blocking problems, a few
outages, how-tos and feature ideas.
"""
import json
from pathlib import Path

T = [
# blocking: bug, billing, access (P1 enterprise, P2 free/team)
("f01", "enterprise", "email", "Board export failing", "Every CSV export from the board view comes back empty since yesterday. Our month-end report is due today and we can't produce it.", "bug", "P1", ["no_keyword"]),
("f02", "team", "chat", "tasks vanished", "half the tasks in our launch project disappeared overnight, nobody on my team deleted them", "bug", "P2", ["casual_tone"]),
("f03", "free", "email", "Charged twice", "Hello, I was charged $12 twice this month for the same plan. Could you refund one of them? Thank you, Lia", "billing", "P2", ["calm_but_urgent"]),
("f04", "enterprise", "web_form", "Admin locked out", "Our only workspace admin lost her phone and can't pass two-factor. Nobody can add the new hires starting Monday.", "account_access", "P1", ["no_keyword"]),
("f05", "team", "email", "Workspace closing?", "The banner says our workspace will be suspended tomorrow for non-payment, but we paid last week. Please fix before it locks.", "billing", "P2", []),
("f06", "free", "chat", "cant get in", "verification code never arrives so i cant log in at all, have a client call in an hour", "account_access", "P2", ["casual_tone"]),
# non-blocking: bug, billing, access (P3 for any plan)
("f07", "enterprise", "email", "Small display issue", "The project colour picker shows the old colour until you refresh. Not urgent.", "bug", "P3", []),
("f08", "free", "chat", "THIS IS SO ANNOYING", "the search box loses my text when i switch tabs. every. single. time.", "bug", "P3", ["angry_but_minor"]),
("f09", "team", "web_form", "Sorting", "Sorting by due date puts tasks with no date at the top. I'd expect them at the bottom.", "bug", "P3", ["no_keyword"]),
("f10", "enterprise", "chat", "Receipt format", "Can our receipts show the PO number? Finance asked.", "billing", "P3", ["no_keyword"]),
("f11", "team", "email", "Billing date", "Can we move our billing date from the 15th to the 1st?", "billing", "P3", []),
("f12", "free", "web_form", "Refund policy??", "Seriously, why is it so hard to find your refund policy? Where is it?", "billing", "P3", ["angry_but_minor", "how_to_wording"]),
("f13", "enterprise", "email", "Second admin", "Can you make Priya a second admin on our workspace? Our current admin leaves at the end of next month.", "account_access", "P3", []),
("f14", "team", "chat", "login email", "how do i change the email i log in with? it still has my maiden name", "account_access", "P3", ["how_to_wording"]),
("f15", "free", "email", "Unfamiliar login alert", "I got an email about a sign-in from a new device. It was me on my new laptop, just checking that's fine.", "account_access", "P3", []),
("f16", "team", "web_form", "UNACCEPTABLE", "The 'remember me' box on the login page doesn't remember me. Fix it already!!!", "account_access", "P3", ["angry_but_minor"]),
# outages (P1)
("f17", "team", "email", "Is Larkspur down?", "Nothing loads for me, my colleagues in two other offices, or a friend at another company who also uses Larkspur.", "outage", "P1", ["no_keyword"]),
("f18", "free", "chat", "sync", "calendar sync stopped for everyone in our group and on the status page forum people say the same", "outage", "P1", ["casual_tone"]),
("f19", "enterprise", "web_form", "Notifications", "Hi, no email notifications have gone out since 9am, and your status page lists a notifications incident. Regards, Tomas", "outage", "P1", ["calm_but_urgent"]),
# how-to (P3 enterprise, P4 free/team)
("f20", "enterprise", "email", "Custom fields", "How do I add a custom field for contract value to all tasks in a project?", "how_to", "P3", []),
("f21", "team", "chat", "slack", "where do i turn off slack alerts for one project only?", "how_to", "P4", []),
("f22", "free", "email", "Guest", "Can I let my accountant see one project without paying for another seat?", "how_to", "P4", ["no_keyword"]),
("f23", "enterprise", "chat", "Repeat", "Where is the setting for tasks that repeat on the last Friday of each month??", "how_to", "P3", ["angry_but_minor"]),
("f24", "team", "web_form", "Export", "Is there a way to download all our tasks as a spreadsheet?", "how_to", "P4", ["no_keyword"]),
# feature requests (P4)
("f25", "enterprise", "email", "Timesheets", "How do we log billable hours per task for client invoicing? Our account manager promised this.", "feature_request", "P4", ["how_to_wording", "calm_but_urgent"]),
("f26", "free", "chat", "night mode", "is there a dark theme somewhere? my eyes hurt", "feature_request", "P4", ["how_to_wording"]),
("f27", "team", "email", "Timeline view", "Where can I see tasks as bars on a timeline with dependencies, like a Gantt chart?", "feature_request", "P4", ["how_to_wording"]),
("f28", "enterprise", "web_form", "Webhooks please", "We need a webhook when a task is completed so our ERP updates. This blocks our rollout to 2,000 users.", "feature_request", "P4", ["calm_but_urgent"]),
("f29", "free", "email", "Offline on the train", "It would be great if I could edit tasks on the train without signal and sync later.", "feature_request", "P4", ["no_keyword"]),
# second topic
("f30", "team", "chat", "invoice + idea", "can you send me our december invoice as pdf? also a budget column per project would be amazing", "billing", "P3", ["second_topic"]),
]

if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "data" / "fresh30.jsonl"
    with out.open("w") as f:
        for (i, plan, ch, subj, body, cat, pri, traps) in T:
            f.write(json.dumps({"id": i, "input": {"subject": subj, "body": body, "customer_plan": plan, "channel": ch},
                                "expected": {"category": cat, "priority": pri}, "meta": {"traps": traps}}) + "\n")
    print(f"wrote {len(T)} tickets to {out}")
