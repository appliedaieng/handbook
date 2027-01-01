"""Customer questions for chapter 3.2, data/dev.jsonl and data/test.jsonl.

Same format as chapter 3.1: each question lists the article ids that support the
answer ("sources") and the facts a right answer must contain (each fact is a list
of accepted spellings; any one is enough). Unanswerable questions have neither.

Traps, in "meta":
  platform        the answer depends on which app the customer uses
  in_section      the answer is one section of a long guide
  release_note    a release note mentions the feature but doesn't answer (where a
                  release note does answer, it is listed among the sources)
  stale_version   a replaced article says something different
  no_keyword      the customer's words aren't the article's
  two_sources     the answer needs two articles
  unanswerable    the help centre doesn't cover it

Written by hand, in customers' words, and labelled by the editors in January 2027
before any search step was run on the test set.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]

# (id, question, sources, facts, traps)
TEST = [
# platform
("t01", "My Android phone shows Larkspur alerts hours late. Why?", ["notifications-android"], [["battery"]], ["platform"]),
("t02", "Can I silence just the reminder pings on my Pixel and keep mentions?", ["notifications-android"], [["channel"]], ["platform", "no_keyword"]),
("t03", "On my iPhone, can Larkspur stop buzzing at night and catch me up in the morning?", ["notifications-ios"], [["quiet hours"]], ["platform", "no_keyword"]),
("t04", "Will I get Larkspur pop-ups on my laptop when the app isn't open?", ["notifications-desktop"], [["doesn't notify", "does not notify", "no", "not", "email"]], ["platform", "no_keyword"]),
("t05", "How far back can I read tasks on the Android app with no signal?", ["offline-android"], [["7 days", "seven days", "last week"]], ["platform", "no_keyword"]),
("t06", "Does the Windows app keep attachments so I can open them on a flight?", ["offline-desktop"], [["doesn't keep", "does not keep", "no", "not"]], ["platform", "no_keyword"]),
("t07", "Photos from my iPhone are huge in Larkspur. Can I make them smaller?", ["upload-ios", "release-2026-12"], [["reduce photo size"]], ["platform"]),
("t08", "If I switch apps on Android, does my upload stop?", ["upload-android", "release-2026-09"], [["background", "continue"]], ["platform", "no_keyword"]),
("t09", "How do I get a screenshot into a task quickly on my Mac?", ["upload-desktop", "release-2026-10"], [["paste", "cmd+v", "cmd v"]], ["platform", "no_keyword"]),
("t10", "What widgets are there for the iPhone home screen?", ["widgets-ios", "release-2026-10"], [["due today", "my tasks"], ["column"]], ["platform"]),
("t11", "Is there a shortcut to add a task from anywhere on Windows without opening Larkspur?", ["shortcuts-desktop", "release-2026-12"], [["ctrl+shift+l", "ctrl shift l"]], ["platform"]),
("t12", "Can I open the Larkspur app on my phone with my face instead of typing my password?", ["signin-ios", "signin-android"], [["face id", "face unlock", "fingerprint", "touch id"]], ["platform", "two_sources"]),
("t13", "Why can't I find a word from a comment when I search on my phone?", ["search-mobile"], [["titles and descriptions", "not comments", "only", "web app"]], ["platform", "no_keyword"]),
("t14", "Is there a Larkspur app for Ubuntu?", ["desktop-app"], [["no linux", "no", "not", "web app"]], ["platform", "no_keyword"]),
("t15", "Can I add a custom field from the Android app?", ["mobile-apps"], [["web only", "web", "not"]], ["platform", "no_keyword"]),
("t16", "On the website, how do I stop hearing about one noisy board?", ["notifications-web"], [["mute"]], ["platform", "no_keyword"]),
("t17", "My company uses Okta. How do I get into the iPad app?", ["sso-mobile", "signin-ios"], [["sso", "sign in with sso", "single sign-on"]], ["platform", "two_sources"]),
# in a section of a long guide
("t18", "Can we pay Larkspur by bank transfer instead of card?", ["guide-billing-faq"], [["20 members", "twenty members", "enterprise"]], ["in_section"]),
("t19", "We're in Germany with a VAT number. Do we get charged VAT?", ["guide-billing-faq"], [["no vat", "pay no vat", "no", "not"]], ["in_section"]),
("t20", "Can I change our billing currency from dollars to euros?", ["guide-billing-faq"], [["can't", "cannot", "not", "cancel"]], ["in_section", "no_keyword"]),
("t21", "How many automation rules can a board on the Team plan have?", ["guide-automations"], [["25", "twenty-five"]], ["in_section", "stale_version", "release_note"]),
("t22", "One of my automations stopped working. How can I see what happened?", ["guide-automations", "release-2026-11"], [["history"]], ["in_section", "no_keyword"]),
("t23", "Can a rule email our client when a task is done?", ["guide-automations"], [["can't", "cannot", "not", "no"]], ["in_section", "release_note"]),
("t24", "Do you keep our data in Europe?", ["guide-data-privacy"], [["european union", "eu"], ["enterprise"]], ["in_section", "no_keyword"]),
("t25", "Can you restore one task from your backups?", ["guide-data-privacy"], [["can't", "cannot", "not", "trash"]], ["in_section"]),
("t26", "How long does the download link for a full workspace export last?", ["guide-data-privacy"], [["7 days", "seven days"]], ["in_section"]),
("t27", "How many dashboards can a Team workspace make?", ["guide-reports", "release-2026-12"], [["10", "ten"]], ["in_section", "stale_version"]),
("t28", "Can I share a dashboard with our client who's a guest?", ["guide-reports"], [["can't", "cannot", "not", "no"]], ["in_section"]),
("t29", "Will my Google Sheet stay in sync after I import it?", ["guide-moving-from-spreadsheets"], [["no live sync", "no sync", "not", "no"]], ["in_section", "no_keyword"]),
("t30", "Do you have SOC 2?", ["guide-security-overview"], [["type ii", "type 2", "yes", "soc 2"]], ["in_section"]),
("t31", "How long do I stay logged in on my laptop?", ["guide-security-overview"], [["30 days", "thirty days"]], ["in_section", "no_keyword"]),
("t32", "How fast does support answer on the Team plan?", ["guide-getting-help"], [["one working day", "1 working day", "one business day"]], ["in_section"]),
("t33", "When inviting people with a link, how long does the link work?", ["guide-new-workspace", "invite-links", "release-2026-12"], [["7 days", "seven days"]], ["in_section"]),
("t34", "Can I force everyone on our Team plan to use two-factor?", ["guide-new-workspace", "2fa-setup"], [["can't", "cannot", "not", "enterprise"]], ["in_section", "two_sources"]),
# release-note distractors and stale versions
("t35", "How many guests can our workspace have now?", ["guest-access", "release-2026-11"], [["50", "fifty"]], ["stale_version"]),
("t36", "Can a Free board have any automation rules?", ["guide-automations"], [["3", "three"]], ["stale_version", "in_section", "release_note"]),
("t37", "Does the desktop app run on macOS 12?", ["desktop-app"], [["13", "no", "not"]], ["stale_version"]),
("t38", "Can I pay in pounds?", ["guide-billing-faq", "release-2026-12"], [["british pounds", "pounds", "yes"]], ["in_section"]),
("t39", "Do Android notifications have separate categories I can control?", ["notifications-android", "release-2026-11"], [["channel"]], ["platform"]),
# no keyword / ordinary
("t40", "I set a task to happen every week. Does the new one keep its checklist?", ["recurring-limits"], [["keeps", "keep", "yes"]], ["no_keyword"]),
("t41", "Can I delete a comment I posted last week?", ["comments-editing"], [["24 hours", "can't", "cannot", "no"]], ["no_keyword"]),
("t42", "Can we move a board from our old workspace to the new one?", ["move-boards"], [["can't", "cannot", "export", "csv"]], []),
("t43", "Can one email address be in two workspaces?", ["multiple-workspaces"], [["any number", "yes", "can"]], ["no_keyword"]),
("t44", "Does Larkspur work with a screen reader?", ["accessibility"], [["nvda", "jaws", "voiceover", "yes"]], []),
("t45", "Can I use Larkspur in Japanese?", ["languages"], [["japanese", "yes"]], []),
("t46", "When do you do maintenance?", ["status-page"], [["sunday"]], []),
("t47", "What happens when the free Team trial ends and we don't pay?", ["trial"], [["free plan", "free"]], ["no_keyword"]),
("t48", "If we drop from Team to Free, do we lose the extra boards?", ["change-plan"], [["read only", "read-only", "not deleted"]], ["no_keyword"]),
("t49", "What's the minimum size for an Enterprise plan?", ["enterprise-contract"], [["50", "fifty"]], []),
("t50", "Can my 11-year-old use Larkspur for a school project?", ["education"], [["13", "thirteen", "no", "not"]], ["no_keyword"]),
("t51", "What does it mean when the API tells us 429?", ["api-limits"], [["60", "retry-after", "too many", "wait"]], []),
("t52", "Can I hook Larkspur up to Zapier?", ["zapier"], [["no official", "api"]], []),
("t53", "Can Larkspur's emails come from our own company address?", ["custom-domain-email"], [["isn't possible", "not possible", "can't", "cannot", "no"]], ["no_keyword"]),
("t54", "Can I stop people adding more cards to a column once it's full?", ["column-limits"], [["can still", "still be added", "amber", "no", "not"]], ["no_keyword"]),
("t55", "Can I share my saved filter with the team?", ["sorting-filters"], [["can't", "cannot", "personal", "no"]], []),
("t56", "Our owner quit and won't answer. We're on Team. Can support make me owner?", ["ownership-transfer"], [["can't", "cannot", "not", "no"]], ["no_keyword"]),
("t57", "If I copy a task, do the comments come with it?", ["duplicate-task"], [["aren't copied", "not copied", "no", "don't"]], ["no_keyword"]),
# unanswerable
("t58", "Is there a Larkspur widget for Android?", [], [], ["unanswerable", "platform"]),
("t59", "Can I pay with PayPal?", [], [], ["unanswerable"]),
("t60", "Does Larkspur have an Apple Watch app?", [], [], ["unanswerable", "platform"]),
]

DEV = [
("v01", "Do iPhone notifications work if Larkspur isn't allowed in my phone settings?", ["notifications-ios"], [["settings", "allowed", "no"]], ["platform"]),
("v02", "How many files can I upload at once on the website?", ["upload-web"], [["20", "twenty"]], ["platform"]),
("v03", "Which keyboard key shows me all the shortcuts in the browser?", ["shortcuts-web"], [["?", "question mark"]], ["platform"]),
("v04", "How do I sign in to the Mac app with SSO?", ["signin-desktop"], [["browser"]], ["platform"]),
("v05", "Does search look inside PDFs I attached?", ["search-web"], [["not", "no", "doesn't"]], ["no_keyword"]),
("v06", "What iOS version do I need?", ["mobile-apps"], [["17"]], ["platform"]),
("v07", "When are annual plans charged?", ["guide-billing-faq"], [["once a year", "day you subscribed", "yearly"]], ["in_section"]),
("v08", "Does a rule pause if it keeps failing?", ["guide-automations"], [["20", "twenty"]], ["in_section"]),
("v09", "How long are backups kept?", ["guide-data-privacy"], [["35 days", "thirty-five days"]], ["in_section"]),
("v10", "What charts does each board have?", ["guide-reports"], [["completed", "overdue", "created to done"]], ["in_section"]),
("v11", "Is data encrypted at rest?", ["guide-security-overview"], [["aes-256", "aes 256", "yes"]], ["in_section"]),
("v12", "How many boards should a team make?", ["guide-new-workspace"], [["one team", "one project"]], ["in_section"]),
("v13", "What was the old guest limit?", ["guests-2025"], [["25", "twenty-five"]], ["stale_version"]),
("v14", "When do I get a due-date reminder email?", ["due-date-reminders"], [["day before"], ["8am", "8 am", "8:00"]], []),
("v15", "Do reactions notify people?", ["emoji-reactions"], [["don't", "do not", "no"]], []),
("v16", "How many columns can a board have?", ["column-limits"], [["30", "thirty"]], []),
("v17", "Can I print a single task?", ["print"], [["print"]], []),
("v18", "Who can see private boards?", ["board-permissions"], [["workspace admins", "admins"]], []),
("v19", "Do you have a Linux desktop app?", ["desktop-app"], [["no linux", "no", "not"]], ["platform"]),
("v20", "Can I change the workspace web address every week?", ["workspace-rename"], [["30 days", "every 30"]], ["no_keyword"]),
("v21", "Can I put a photo as the background of a board?", [], [], ["unanswerable"]),
]


def write(name, rows):
    out = HERE / "data" / f"{name}.jsonl"
    with out.open("w") as f:
        for (i, q, sources, facts, traps) in rows:
            f.write(json.dumps({"id": i, "input": {"question": q},
                                "expected": {"sources": sources, "facts": facts, "answerable": bool(sources)},
                                "meta": {"traps": traps}}) + "\n")
    print(f"wrote {len(rows)} questions to {out}")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(HERE / "tools"))
    ids = {json.loads(l)["id"] for l in (HERE / "data" / "articles.jsonl").open()}
    for (i, q, sources, facts, traps) in TEST + DEV:
        assert all(s in ids for s in sources), (i, sources)
        assert bool(sources) == bool(facts), i
    write("test", TEST)
    write("dev", DEV)
