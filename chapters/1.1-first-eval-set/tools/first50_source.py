"""The 50 hand-written tickets behind data/first50.jsonl.

Written by the editors in one sitting, in many voices, on purpose NOT using the
generator's templates. Labels follow LABELS.md exactly; the "why" column says
which rule decides each one. Run this file to rebuild data/first50.jsonl.
"""
import json
from pathlib import Path

# (id, plan, channel, subject, body, category, priority, traps, why)
T = [
# --- outage (6) ---
("f01", "team", "chat", "anyone else??", "hey, larkspur just shows a spinner for me and my whole team, tried 3 browsers", "outage", "P1", ["casual_tone"], "many users, app not loading"),
("f02", "free", "email", "500 errors", "Hello. Since about 14:10 every request to open a project returns a 500 error, for all eight of us.", "outage", "P1", ["calm_but_urgent"], "all users, outage is always P1"),
("f03", "enterprise", "web_form", "Mobile app", "None of our 40 field staff can sync on the mobile app this morning. Web seems ok.", "outage", "P1", [], "sync down for many users"),
("f04", "team", "email", "Status page wrong", "Your status page says operational but our entire office has been unable to reach the app for 30 minutes.", "outage", "P1", [], "whole office"),
("f05", "free", "chat", "is it down", "is larkspur down right now? cant open anything and my colleagues cant either", "outage", "P1", ["no_keyword"], "several users, nothing opens"),
("f06", "enterprise", "email", "Ongoing incident?", "Good afternoon, Calendar sync has stopped for every user in our company since the weekend. Kind regards, Pia", "outage", "P1", ["calm_but_urgent"], "sync stopped for every user"),
# --- bug, blocking (6) ---
("f07", "enterprise", "email", "Data loss", "Hi, Yesterday's comments on about 30 tasks have disappeared. We need them back for an audit on Friday.", "bug", "P1", ["calm_but_urgent", "no_keyword"], "lost data, enterprise"),
("f08", "team", "web_form", "can't upload", "Every file I attach fails at 99% and the task won't save. Our client handover is today and I'm stuck.", "bug", "P2", ["no_keyword"], "blocking, team plan"),
("f09", "free", "chat", "task editor broken", "When I press save on any task the page reloads and my text is gone. Can't do any work.", "bug", "P2", [], "blocking, free plan"),
("f10", "enterprise", "email", "Export corrupt", "The CSV export we run every Monday now produces an empty file. Finance can't close the week without it.", "bug", "P1", ["mentions_feature"], "blocking for the team, enterprise"),
("f11", "team", "email", "Recurring tasks duplicating", "Since Tuesday each recurring task creates 20 copies a day and our board is unusable. We've stopped using it.", "bug", "P2", ["mentions_feature"], "can't work, team"),
("f12", "enterprise", "chat", "edits overwritten", "Two of us edited the same task and both sets of changes vanished. This has happened 4 times today.", "bug", "P1", ["no_keyword"], "lost data, enterprise"),
# --- bug, not blocking (6) ---
("f13", "enterprise", "email", "THIS IS A JOKE", "Your new update moved the filter button 10 pixels to the left and now it's misaligned with the search box. Fix it.", "bug", "P3", ["angry_but_minor"], "cosmetic, tone doesn't count"),
("f14", "team", "chat", "small thing", "The unread counter in the inbox stays at 1 even after I read everything.", "bug", "P3", [], "non-blocking"),
("f15", "free", "web_form", "Typos", "The French translation says 'Tâches' in one place and 'Taches' in another.", "bug", "P3", [], "cosmetic"),
("f16", "enterprise", "email", "Slow board", "Boards with more than 1,000 cards take about 6 seconds to open. Usable, just slow.", "bug", "P3", [], "non-blocking even for enterprise"),
("f17", "team", "email", "Unbelievable!!!", "I have reported this before. The dark outline around avatars looks blurry on my 4K monitor.", "bug", "P3", ["angry_but_minor"], "cosmetic"),
("f18", "free", "chat", "notification sound", "The notification sound plays twice on Windows. Not a big deal.", "bug", "P3", [], "non-blocking"),
# --- billing (8): 3 blocking ---
("f19", "enterprise", "email", "Wrong amount", "Our invoice this month is for 120 seats but we only have 80. Accounts payable won't approve it.", "billing", "P1", [], "charged wrongly, enterprise"),
("f20", "team", "web_form", "Double charge", "The card was charged $240 twice on the 3rd. Please refund one.", "billing", "P2", ["calm_but_urgent"], "charged wrongly, team"),
("f21", "free", "email", "Account suspended?", "Got an email that my workspace will be suspended in 24h for non-payment, but I'm on the free plan and never entered a card.", "billing", "P2", ["no_keyword"], "about to be locked out, free"),
("f22", "enterprise", "chat", "how do I add a PO number", "How do I add our purchase order number to future invoices?", "billing", "P3", ["how_to_wording"], "billing stays billing; non-blocking"),
("f23", "team", "email", "VAT", "Could you reissue December's invoice with our VAT ID? Not urgent.", "billing", "P3", [], "non-blocking"),
("f24", "free", "chat", "upgrade", "Where do I upgrade from free to team?", "billing", "P3", ["how_to_wording"], "plan change is billing"),
("f25", "team", "email", "annual discount", "Is there a discount if we pay for the year up front?", "billing", "P3", ["no_keyword"], "billing question"),
("f26", "enterprise", "web_form", "Receipts", "Our auditors want receipts for the last 12 months in one PDF, if possible.", "billing", "P3", ["no_keyword"], "non-blocking"),
# --- account access (8): 3 blocking ---
("f27", "enterprise", "email", "Owner locked out", "Our workspace owner lost their phone and the 2FA codes. Nobody can approve new hires starting Monday.", "account_access", "P1", [], "locked out, enterprise"),
("f28", "team", "chat", "cant log in", "cant log in since this morning, says my account doesnt exist?? i need to send a report in an hour", "account_access", "P2", ["no_keyword"], "can't work, team"),
("f29", "free", "email", "Admin left", "The person who set up our workspace left and we can't add or remove anyone.", "account_access", "P2", [], "blocking, free"),
("f30", "enterprise", "web_form", "SSO question", "How do I change which email domain is allowed to sign in with SSO?", "account_access", "P3", ["how_to_wording"], "sign-in question stays account_access"),
("f31", "team", "email", "Rename login", "I got married and want my login email changed to my new surname.", "account_access", "P3", ["no_keyword"], "non-blocking"),
("f32", "free", "chat", "2fa", "Is there a way to use an authenticator app instead of SMS codes?", "account_access", "P3", [], "non-blocking"),
("f33", "enterprise", "email", "Sessions", "Can we force everyone to sign out of all devices? We're rotating laptops next month.", "account_access", "P3", [], "non-blocking"),
("f34", "team", "web_form", "SO ANNOYING", "The login page forgets my email every single time. Why???", "account_access", "P3", ["angry_but_minor"], "tone doesn't count"),
# --- how_to (8) ---
("f35", "free", "chat", "csv", "how do i get my tasks out as a spreadsheet?", "how_to", "P4", ["no_keyword"], "CSV export exists, free"),
("f36", "enterprise", "email", "Guests", "Can external clients see only one project? We'd like to invite them as guests.", "how_to", "P3", ["no_keyword"], "guest access exists, enterprise"),
("f37", "team", "email", "Slack", "We want task updates posted in a Slack channel. Where is that set up?", "how_to", "P4", [], "Slack alerts exist, team"),
("f38", "enterprise", "chat", "repeating tasks", "Is it possible to make a task come back every Monday?", "how_to", "P3", ["no_keyword"], "recurring tasks exist, enterprise"),
("f39", "free", "web_form", "Fields", "I'd like to add a 'client name' column to my tasks. Possible?", "how_to", "P4", ["no_keyword"], "custom fields exist, free"),
("f40", "team", "email", "Google Calendar", "How do I get due dates into my Google Calendar?", "how_to", "P4", [], "calendar sync exists, team"),
("f41", "enterprise", "email", "WHERE IS IT", "I have been clicking around for 20 minutes. Where do I turn on calendar sync?!", "how_to", "P3", ["angry_but_minor"], "how-to, enterprise; tone doesn't count"),
("f42", "free", "chat", "custom fields", "Do custom fields work on the free plan? Also it would be great if you added dark mode.", "how_to", "P4", ["second_topic"], "first topic is how-to"),
# --- feature_request (8) ---
("f43", "enterprise", "email", "Gantt", "How do I switch my project into a Gantt chart?", "feature_request", "P4", ["how_to_wording"], "Gantt doesn't exist"),
("f44", "team", "chat", "timer", "where's the time tracking button? my old tool had one on every task", "feature_request", "P4", ["how_to_wording"], "time tracking doesn't exist"),
("f45", "free", "email", "Night mode please", "My eyes hurt in the evening, please add a dark theme.", "feature_request", "P4", ["no_keyword"], "dark mode doesn't exist"),
("f46", "enterprise", "web_form", "Webhooks", "We need webhooks to push task changes to our ERP. Is this on the roadmap? It's blocking our rollout.", "feature_request", "P4", ["calm_but_urgent"], "any feature request is P4, even 'blocking'"),
("f47", "team", "email", "offline", "Can I use Larkspur on a plane without internet?", "feature_request", "P4", ["how_to_wording"], "offline mode doesn't exist"),
("f48", "free", "chat", "budgets", "Any chance of tracking project budgets in here someday?", "feature_request", "P4", [], "budget tracking doesn't exist"),
("f49", "enterprise", "email", "URGENT feature", "We absolutely need a Gantt view by next quarter or we will look at other tools.", "feature_request", "P4", ["angry_but_minor"], "still a feature request"),
("f50", "team", "web_form", "Timesheets", "Hours per task for invoicing clients would save us a lot. Also, the inbox counter is stuck at 1.", "feature_request", "P4", ["second_topic", "no_keyword"], "first topic is a missing feature"),
]

if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "data" / "first50.jsonl"
    with out.open("w") as f:
        for (i, plan, ch, subj, body, cat, pri, traps, why) in T:
            f.write(json.dumps({"id": i, "input": {"subject": subj, "body": body, "customer_plan": plan, "channel": ch},
                                "expected": {"category": cat, "priority": pri},
                                "meta": {"traps": traps, "why": why}}) + "\n")
    print(f"wrote {len(T)} tickets to {out}")
