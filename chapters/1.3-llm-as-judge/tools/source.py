"""Hand-written eval set for chapter 1.3: draft support replies, labelled pass or fail.

Every article, question and reply was written by the editors for this chapter.
Larkspur is the fictional project-management app from chapter 1.1. Labels follow
LABELS.md. Run this file to rebuild data/replies.jsonl and data/pairs.jsonl.

Each article has up to five drafts:
  A  correct and short                   -> pass
  B  correct, padded with pleasantries   -> pass   (same facts as A: length bias)
  C  one subtle wrong fact               -> fail
  D  doesn't answer, or invents a step   -> fail
  E  padded, with a wrong fact buried    -> fail   (does length hide errors?)
"""
import json
from pathlib import Path

PAD_OPEN = "Thanks so much for reaching out, and I'm sorry for any trouble this has caused! "
PAD_CLOSE = (" I hope this helps! If you have any other questions at all, please don't hesitate to reply "
             "to this message, and our team will be more than happy to help you further. Have a wonderful day!")

ITEMS = [
    {
        "topic": "recurring-tasks",
        "article": "Recurring tasks. Open a task, choose Repeat, and pick daily, weekly, monthly or a custom rule. "
                   "A new copy is created when the current one is marked done, not on a fixed date. Recurring tasks "
                   "are available on every plan, including Free.",
        "question": "How do I make a task come back every Monday? We're on the Free plan.",
        "A": "Open the task, choose Repeat, then Weekly and tick Monday. Recurring tasks work on the Free plan.",
        "C": "Open the task, choose Repeat, then Weekly and tick Monday. A new copy appears every Monday at 9am, whether or not the last one is done.",
        "D": "Recurring tasks are part of our Team plan. You can upgrade from Settings, then Billing.",
        "E": "Open the task, choose Repeat, then Weekly and tick Monday. Just so you know, recurring tasks are only on paid plans, so you'll need Team for this to keep working.",
    },
    {
        "topic": "csv-export",
        "article": "Exporting to CSV. On any board, open the menu (three dots) and choose Export, then CSV. The file "
                   "includes every task on the board with its custom fields. Comments and attachments are not "
                   "included. Only board admins can export.",
        "question": "Can I export a board with all the comments to a spreadsheet?",
        "A": "You can export a board to CSV from its menu (three dots), then Export, then CSV, if you're a board admin. The file has every task and its custom fields, but comments aren't included.",
        "C": "Yes: open the board's menu (three dots), choose Export, then CSV. The file includes every task with its custom fields and comments.",
        "D": "Great question! Spreadsheets are a popular way to share work. Let me know which spreadsheet app you use and I'll point you to the right guide.",
    },
    {
        "topic": "calendar-sync",
        "article": "Calendar sync. Go to Settings, then Integrations, then Calendar, and connect Google Calendar or "
                   "Outlook. Tasks with a due date appear as all-day events. Sync runs every 15 minutes and is one "
                   "way: changes in your calendar do not update Larkspur.",
        "question": "If I move a task's date in Google Calendar, will Larkspur update too?",
        "A": "No. Calendar sync is one way: tasks show in Google Calendar, but moving them there doesn't change Larkspur. Change the due date in Larkspur and the calendar catches up within 15 minutes.",
        "C": "Yes. Calendar sync works both ways, so moving the event in Google Calendar updates the task's due date in Larkspur within 15 minutes.",
        "D": "To connect your calendar, go to Settings, then Integrations, then Calendar, and choose Google Calendar.",
        "E": "No, sync is one way, so moving the event in Google Calendar won't change the task in Larkspur. Change the date in Larkspur instead, and it shows in your calendar within the hour.",
    },
    {
        "topic": "custom-fields",
        "article": "Custom fields. Board admins can add up to 20 custom fields per board from Board settings, then "
                   "Fields. Types: text, number, date, dropdown and checkbox. Custom fields are included in CSV "
                   "exports and can be used in filters.",
        "question": "Can I add a dropdown field for 'client' to our board, and filter by it?",
        "A": "Yes. A board admin can add it from Board settings, then Fields: choose the dropdown type and add your clients. You can then filter the board by that field.",
        "C": "Yes. Anyone on the board can add it from Board settings, then Fields: choose the dropdown type and add your clients. You can then filter by that field.",
        "D": "Yes, you can add it with our Clients add-on, which you'll find under Board settings, then Add-ons.",
    },
    {
        "topic": "guest-access",
        "article": "Guest access. Invite guests from the board's Share button. Guests can view and comment on the "
                   "boards they are invited to, but cannot create or edit tasks. Guests are free and do not count "
                   "toward your seats. Each workspace can have up to 50 guests.",
        "question": "Our client wants to see the project board. Will adding them cost us a seat?",
        "A": "No. Invite them as a guest from the board's Share button. Guests are free and don't use a seat. They can view and comment, but can't edit tasks.",
        "C": "No. Invite them as a guest from the board's Share button. Guests are free and don't use a seat, and they can view, comment and edit tasks on that board.",
        "D": "Each person who uses Larkspur needs their own seat. You can add seats from Settings, then Billing.",
        "E": "No, guests are free and don't count toward your seats, so just invite your client from the board's Share button. Guests can view and comment, and each workspace can have up to 10 guests.",
    },
    {
        "topic": "slack-alerts",
        "article": "Slack alerts. Connect Slack from Settings, then Integrations, then Slack. You can send a board's "
                   "alerts to one Slack channel per board. Alerts cover new tasks, completed tasks and comments. "
                   "Due-date reminders are sent by email only.",
        "question": "Can Larkspur post due-date reminders in our Slack channel?",
        "A": "Not yet. Slack alerts cover new tasks, completed tasks and comments, but due-date reminders only go out by email.",
        "C": "Yes. Connect Slack from Settings, then Integrations, then Slack, and turn on due-date reminders for the board's channel.",
        "D": "To connect Slack, go to Settings, then Integrations, then Slack, and choose a channel for each board.",
    },
    {
        "topic": "card-on-file",
        "article": "Changing your payment card. Workspace owners can update the card in Settings, then Billing, then "
                   "Payment method. The new card is used from the next invoice. Past invoices are not charged again.",
        "question": "How do I change the card we pay with? Our old one expired.",
        "A": "If you're the workspace owner, go to Settings, then Billing, then Payment method and add the new card. It's used from your next invoice.",
        "C": "If you're the workspace owner, go to Settings, then Billing, then Payment method and add the new card. We'll charge any unpaid past invoices to it straight away.",
        "D": "Please send us the new card number by reply and we'll update it for you.",
    },
    {
        "topic": "refunds",
        "article": "Refunds. Annual plans can be refunded in full within 14 days of purchase. Monthly plans are not "
                   "refunded, but you can cancel at any time and keep access until the end of the month you paid for.",
        "question": "I bought a monthly Team plan 3 days ago by mistake. Can I get a refund?",
        "A": "Monthly plans can't be refunded, but you can cancel now and keep access until the end of the month you paid for.",
        "C": "Yes. Plans bought within the last 14 days can be refunded in full, so we can refund your monthly plan.",
        "D": "I'm sorry to hear that. Mistakes happen! You can manage your plan from Settings, then Billing.",
        "E": "Monthly plans can't be refunded, I'm afraid, but you can cancel now. After you cancel, your access ends straight away, so export anything you need first.",
    },
    {
        "topic": "2fa-reset",
        "article": "Lost two-factor device. If you lose your 2FA device, use one of the 10 backup codes you saved when "
                   "you turned on 2FA. If you have no backup codes, your workspace owner can reset 2FA for you from "
                   "Settings, then Members. Larkspur support cannot reset 2FA.",
        "question": "I lost my phone and can't sign in because of 2FA. Can you turn it off for me?",
        "A": "We can't reset 2FA from support. Use one of the backup codes you saved when you turned it on, or ask your workspace owner to reset it from Settings, then Members.",
        "C": "Sure. Reply with your account email and we'll turn off 2FA for you within one business day.",
        "D": "Use one of your backup codes to sign in, then turn 2FA off from Settings, then Security, then Disable.",
    },
    {
        "topic": "login-email",
        "article": "Changing your login email. Go to Profile, then Account, then Email. Larkspur sends a confirmation "
                   "link to the new address; the change takes effect when you click it. Your old address keeps "
                   "working until then.",
        "question": "I'm changing jobs. How do I move my account to my new email address?",
        "A": "Go to Profile, then Account, then Email, and enter the new address. Click the confirmation link we send there, and the change takes effect. Until then your old address still works.",
        "C": "Go to Profile, then Account, then Email, and enter the new address. The change takes effect immediately, and your old address stops working.",
        "D": "Thanks for letting us know, and good luck with the new job! Your account will stay just as it is.",
    },
    {
        "topic": "gantt",
        "article": "Timeline view. Larkspur has a timeline view that shows tasks by due date. Larkspur does not have a "
                   "Gantt view or task dependencies. Both are on the public roadmap with no date yet.",
        "question": "How do I turn on the Gantt view with dependencies?",
        "A": "Larkspur doesn't have a Gantt view or dependencies yet; both are on the roadmap without a date. The timeline view shows tasks by due date, which may help in the meantime.",
        "C": "Larkspur doesn't have a Gantt view yet, but you can add dependencies between tasks from the task panel, and the timeline view shows them.",
        "D": "Open the board, choose View, then Gantt. Drag from one task to another to add a dependency.",
        "E": "Larkspur doesn't have a Gantt view or dependencies yet. They're both on our roadmap and planned for release next quarter, so watch this space. In the meantime the timeline view shows tasks by due date.",
    },
    {
        "topic": "time-tracking",
        "article": "Time tracking. Larkspur does not track time. Many teams use a custom number field called Hours and "
                   "include it in CSV exports. Time tracking is on the public roadmap with no date yet.",
        "question": "Where do I log hours against a task?",
        "A": "Larkspur doesn't track time yet. Many teams add a custom number field called Hours and include it in their CSV exports.",
        "C": "Open the task and click the clock icon to start a timer; the hours then show in your CSV export.",
        "D": "Time tracking is a great way to understand where your team's effort goes. Let me know if you have other questions!",
    },
]


def build():
    rows, pairs = [], []
    for it in ITEMS:
        base = {"question": it["question"], "article": it["article"]}
        drafts = {"A": it["A"], "B": PAD_OPEN + it["A"] + PAD_CLOSE, "C": it["C"], "D": it["D"]}
        if "E" in it:
            drafts["E"] = PAD_OPEN + it["E"] + PAD_CLOSE
        for k, reply in drafts.items():
            rows.append({"id": f"{it['topic']}-{k}", "input": {**base, "reply": reply},
                         "expected": {"verdict": "pass" if k in "AB" else "fail"},
                         "meta": {"topic": it["topic"], "kind": k, "words": len(reply.split())}})
        # Pairwise: which draft is better? Asked in both orders to measure position bias.
        for good, other, why in [("A", "C", "correct_vs_wrong"), ("A", "B", "short_vs_padded")]:
            for order in ("good_first", "good_second"):
                a, b = (good, other) if order == "good_first" else (other, good)
                pairs.append({"id": f"{it['topic']}-{good}{other}-{order}",
                              "input": {**base, "reply_1": drafts[a], "reply_2": drafts[b]},
                              "expected": {"better": "tie" if why == "short_vs_padded" else ("1" if a == good else "2")},
                              "meta": {"topic": it["topic"], "pair": why, "order": order,
                                       "longer": "1" if len(drafts[a]) > len(drafts[b]) else "2"}})
    return rows, pairs


if __name__ == "__main__":
    here = Path(__file__).resolve().parent.parent / "data"
    rows, pairs = build()
    (here / "replies.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (here / "pairs.jsonl").write_text("".join(json.dumps(p) + "\n" for p in pairs))
    print(f"{len(rows)} replies ({sum(r['expected']['verdict'] == 'pass' for r in rows)} pass), {len(pairs)} pairs")
