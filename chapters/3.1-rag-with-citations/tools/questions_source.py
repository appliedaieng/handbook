"""Customer questions with the articles that answer them, data/dev.jsonl and data/test.jsonl.

Each question lists the article ids that support the answer ("sources") and the
facts a correct answer must contain ("facts": each fact is a list of accepted
spellings, any one is enough). Questions the help centre can't answer have no
sources and no facts: the right answer says so. Written by hand, in customers'
words, mostly without the article's own keywords. Labelled by the editors,
December 2026, before any retrieval step was run on the test set.
"""
import json
from pathlib import Path

# (id, question, sources, facts, traps)
TEST = [
("q01", "Our free workspace wants a task that comes back every week, can we?", ["recurring-tasks"], [["every plan", "free plan", "including free", "available on free"]], ["stale_version"]),
("q02", "When does the next copy of a weekly task show up?", ["recurring-tasks"], [["marked done", "when the current", "completed", "mark it done"]], ["stale_version"]),
("q03", "Can one task wait for another to finish before it starts?", ["task-dependencies"], [["not support", "doesn't support", "does not support", "no dependencies", "not available"]], ["no_keyword"]),
("q04", "I binned a task three weeks ago by mistake. Can I get it back?", ["restore-deleted", "archive"], [["trash"], ["30 days"]], ["no_keyword"]),
("q05", "A teammate deleted a card 6 weeks ago, can support recover it?", ["restore-deleted"], [["cannot", "can't", "not possible", "no"]], ["no_keyword"]),
("q06", "How do I move forty tasks to a new column without doing them one by one?", ["bulk-edit"], [["shift"]], ["no_keyword"]),
("q07", "Do saved templates remember who each task was assigned to?", ["templates"], [["not", "no", "don't", "doesn't"]], []),
("q08", "What's the max number of extra fields I can put on one board?", ["custom-fields"], [["20", "twenty"]], ["no_keyword"]),
("q09", "Is there a Gantt chart?", ["timeline"], [["no", "not", "doesn't", "does not"], ["timeline"]], []),
("q10", "We bill clients by the hour. How do people record hours in Larkspur?", ["time-tracking"], [["custom", "number field", "hours field", "field called hours"]], ["no_keyword"]),
("q11", "Can I edit my tasks on a plane with no wifi?", ["offline"], [["internet", "online", "connection", "read only", "can't edit", "cannot edit"]], ["no_keyword"]),
("q12", "Will the spreadsheet download include our comments?", ["csv-export"], [["not included", "no", "aren't included", "are not included", "doesn't include", "does not include"]], ["no_keyword"]),
("q13", "Who on our team is allowed to download a board as a spreadsheet?", ["csv-export"], [["board admin", "admins"]], ["no_keyword"]),
("q14", "We're leaving Trello. Can we bring our boards across?", ["csv-import"], [["trello"]], []),
("q15", "What's the biggest file I can attach on the free plan?", ["attachments"], [["10 mb", "10mb"]], []),
("q16", "Can Larkspur call our server whenever a task changes?", ["api"], [["webhook", "poll"]], ["no_keyword"]),
("q17", "If I move a due date in Google Calendar, does the task change too?", ["calendar-sync"], [["one way", "one-way", "does not update", "doesn't update", "no"]], []),
("q18", "Can due-date reminders go to Slack?", ["slack-alerts"], [["email"]], []),
("q19", "What time does the daily summary email arrive?", ["email-notifications"], [["8am", "8 am", "8:00"]], ["no_keyword"]),
("q20", "Can a contractor see our board without us paying for another person?", ["guest-access"], [["guest"], ["free", "don't count", "do not count", "no seat"]], ["no_keyword"]),
("q21", "How many outside collaborators can we invite in total?", ["guest-access"], [["50", "fifty"]], ["no_keyword"]),
("q22", "The founder who set up our account is leaving. How do we hand over control?", ["roles"], [["transfer"], ["owner"]], ["no_keyword"]),
("q23", "When someone leaves the company and we remove them, what happens to their tasks?", ["remove-member"], [["unassigned", "stay", "remain"]], []),
("q24", "I changed my email but I can still log in with the old one, is that a bug?", ["login-email"], [["confirm", "link", "until"]], []),
("q25", "My phone with the authenticator was stolen and I never saved the backup codes.", ["2fa-reset"], [["owner"]], ["no_keyword"]),
("q26", "Can I get my sign-in codes by text message?", ["2fa-setup"], [["not offered", "no", "authenticator", "not available", "doesn't offer", "does not offer"]], ["no_keyword"]),
("q27", "Does SSO work with Microsoft on the Team plan?", ["sso", "plans"], [["enterprise"]], ["stale_version", "two_sources"]),
("q28", "I keep typing my password wrong and now it won't let me in.", ["password-reset"], [["15 minutes"]], ["no_keyword"]),
("q29", "We're 3 people on Team paying monthly. What does that cost?", ["plans"], [["$10", "10 dollars", "30"]], ["two_sources"]),
("q30", "If we remove a seat halfway through the month, do we get money back?", ["seats"], [["no", "not", "next invoice"]], []),
("q31", "Can you add our VAT number to last month's invoice?", ["invoices"], [["not on past", "from then on", "only future", "future invoices", "not past", "won't appear on past"]], ["no_keyword"]),
("q32", "We paid yearly two days ago and want our money back.", ["refunds"], [["14 days", "full", "refund"]], ["stale_version"]),
("q33", "Our card bounced. Will we lose our data?", ["failed-payment"], [["read only", "read-only", "nothing is deleted", "not deleted"]], ["no_keyword"]),
("q34", "Is there a discount for a primary school?", ["nonprofit"], [["50%", "50 %", "half"]], []),
("q35", "Can I change the font size of task titles?", [], [], ["unanswerable"]),
("q36", "Do you have a data centre in Australia?", [], [], ["unanswerable"]),
("q37", "Can guests create tasks if we pay for Enterprise?", ["guest-access"], [["cannot", "can't", "no", "not"]], []),
("q38", "Is there an Android app widget?", [], [], ["unanswerable"]),
("q39", "What happens to our boards a week after we cancel a paid plan?", ["cancel"], [["free plan", "free"]], ["no_keyword"]),
("q40", "How long do I have to click the password reset link?", ["password-reset"], [["one hour", "1 hour", "an hour"]], []),
]

DEV = [
("d01", "How do checklists work, and is there a limit?", ["subtasks"], [["100"]], []),
("d02", "Can I rename a label everywhere at once?", ["labels-colours"], [["board settings", "rename"]], []),
("d03", "Dark theme?", ["dark-mode"], [["no", "not", "roadmap"]], []),
("d04", "How do I send an email that turns into a task?", ["email-to-task"], [["email address", "email in"]], []),
("d05", "How much storage does a free workspace get?", ["attachments"], [["2 gb", "2gb"]], []),
("d06", "Who can delete the whole workspace?", ["roles", "cancel"], [["owner"]], ["two_sources"]),
("d07", "How do I make everyone in our company use 2FA?", ["2fa-setup"], [["enterprise"]], []),
("d08", "Monthly plan, cancelled today. Refund?", ["refunds"], [["no", "not refunded", "end of the month"]], ["stale_version"]),
("d09", "How many API calls per minute?", ["api"], [["60"]], []),
("d10", "Can I import 10,000 rows?", ["csv-import"], [["5,000", "5000"]], []),
("d11", "Does Larkspur integrate with Zoom?", [], [], ["unanswerable"]),
("d12", "Our payment failed yesterday, when do you try again?", ["failed-payment"], [["3", "three"]], []),
]


def write(name, rows):
    out = Path(__file__).resolve().parent.parent / "data" / f"{name}.jsonl"
    with out.open("w") as f:
        for (i, q, sources, facts, traps) in rows:
            f.write(json.dumps({"id": i, "input": {"question": q},
                                "expected": {"sources": sources, "facts": facts, "answerable": bool(sources)},
                                "meta": {"traps": traps}}) + "\n")
    print(f"wrote {len(rows)} questions to {out}")


if __name__ == "__main__":
    write("test", TEST)
    write("dev", DEV)
