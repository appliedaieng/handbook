"""Larkspur's help centre, grown up: data/articles.jsonl for chapter 3.2.

Chapter 3.1's 40 short articles, unchanged, plus 68 more written for this chapter
so that search has the problems a real help centre has:

- The same feature on four apps. Notifications, offline use, uploads, widgets,
  shortcuts and sign-in each have a web, iPhone, Android and desktop article that
  share almost every word. Only the platform decides which one is right.
- Long guides. Eight articles with sections (marked "## "), where the answer is
  one paragraph in a page about something broader.
- Release notes. Monthly change lists that mention many features in passing and
  answer almost nothing.
- More replaced versions, with the date they were replaced.

Larkspur is made up; the facts agree with chapter 3.1's articles. Written by the
editors, January 2027.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "3.1-rag-with-citations" / "tools"))
from corpus_source import A as BASE  # noqa: E402  chapter 3.1's 40 articles

NEW = [
# ---------- the same feature on four apps ----------
("notifications-web", "Notifications on the web app",
 "On the web, notifications appear under the bell at the top right. Choose which events notify you in Profile, then Notifications: assignments, mentions, comments on tasks you follow, and due dates. Browser pop-up notifications are off until you allow them when the web app asks. Muting a board from its menu stops every notification from that board for you only."),
("notifications-ios", "Notifications on iPhone and iPad",
 "The iPhone and iPad app sends push notifications for assignments, mentions and due dates. Turn each kind on or off in the app under Settings, then Notifications. If nothing arrives, check that notifications for Larkspur are allowed in the iPhone's own Settings app. Quiet hours in the app hold pushes between the times you choose and deliver them afterwards."),
("notifications-android", "Notifications on Android",
 "The Android app sends push notifications for assignments, mentions and due dates. Turn each kind on or off in the app under Settings, then Notifications. Android groups Larkspur's pushes into three channels, Assignments, Mentions and Reminders, which you can silence separately in the phone's system settings. Battery savers on some phones delay pushes; exclude Larkspur from battery optimisation if pushes arrive late."),
("notifications-desktop", "Notifications in the desktop app",
 "The desktop app for Windows and macOS shows system notifications for assignments, mentions and due dates while it's running, even when minimised. Choose the kinds in the app under Preferences, then Notifications. The desktop app doesn't notify you when it's closed; email notifications still arrive."),
("offline-ios", "Using the iPhone and iPad app offline",
 "Without a connection, the iPhone and iPad app shows the boards and tasks you opened in the last 7 days, read only. You can't create or edit tasks offline. A banner at the top says when you're offline, and the app reloads the board when the connection returns."),
("offline-android", "Using the Android app offline",
 "Without a connection, the Android app shows the boards and tasks you opened in the last 7 days, read only. You can't create or edit tasks offline. Files you opened are kept for offline viewing up to 200 MB in total; older ones are dropped first."),
("offline-desktop", "Using the desktop app offline",
 "The desktop app needs an internet connection, like the web app. It shows the last board you had open, read only, until the connection returns. It doesn't keep files for offline viewing."),
("upload-web", "Uploading files on the web",
 "Drag files onto a task, or use the paperclip button in the task. You can upload up to 20 files at once. File size limits follow your plan: 10 MB per file on Free, 100 MB on Team and Enterprise."),
("upload-ios", "Uploading files and photos on iPhone and iPad",
 "In a task, tap the paperclip, then Photo library, Camera or Files. Photos are uploaded at full resolution unless you turn on Reduce photo size in the app's Settings, which shrinks them to 2048 pixels on the long side. The plan's size limit per file applies: 10 MB on Free, 100 MB on Team and Enterprise."),
("upload-android", "Uploading files and photos on Android",
 "In a task, tap the paperclip, then Gallery, Camera or Files. Uploads continue in the background if you leave the app, and a notification shows their progress. The plan's size limit per file applies: 10 MB on Free, 100 MB on Team and Enterprise."),
("upload-desktop", "Uploading files in the desktop app",
 "Drag files from your computer onto a task, or paste a screenshot with Ctrl+V on Windows or Cmd+V on macOS. Pasted screenshots are saved as PNG files named with the date and time. The plan's size limit per file applies."),
("widgets-ios", "Home screen widgets on iPhone",
 "Larkspur has two iPhone widgets: My tasks due today, and one board's column of your choice. Add them from the home screen by touching and holding, then the plus button, then Larkspur. Widgets refresh about every 15 minutes, as iOS allows. There are no widgets for iPad lock screens."),
("shortcuts-web", "Keyboard shortcuts in the web app",
 "Press ? anywhere in the web app to see every shortcut. The most used: N creates a task, / jumps to search, E edits the open task, and Esc closes it. Shortcuts don't work while you're typing in a text box."),
("shortcuts-desktop", "Keyboard shortcuts in the desktop app",
 "The desktop app has the web app's shortcuts plus a few of its own: Ctrl+Shift+L on Windows or Cmd+Shift+L on macOS opens quick add from anywhere, even when the app is in the background, and Ctrl+1 to Ctrl+9 (Cmd on macOS) switch between your first nine boards."),
("signin-ios", "Signing in on iPhone and iPad",
 "Sign in with your email and password, or with SSO if your workspace uses it. The app can remember you with Face ID or Touch ID; turn it on in the app's Settings, then Security. If your workspace requires 2FA, you enter a code from your authenticator app once per device."),
("signin-android", "Signing in on Android",
 "Sign in with your email and password, or with SSO if your workspace uses it. The app can remember you with your phone's fingerprint or face unlock; turn it on in the app's Settings, then Security. If your workspace requires 2FA, you enter a code from your authenticator app once per device."),
("signin-desktop", "Signing in to the desktop app",
 "The desktop app opens your browser to sign in, then returns you to the app. This works with passwords, SSO and 2FA the same way as the web app. To switch workspace, use the workspace name at the top left."),
("search-web", "Searching on the web",
 "Press / or click the search box to search every board you can see. Search covers task titles, descriptions, comments and checklist items, but not the text inside attachments. Filters narrow it by board, assignee, label or due date."),
("search-mobile", "Searching in the mobile apps",
 "Tap the magnifier at the bottom of the iPhone, iPad or Android app. Mobile search covers task titles and descriptions only, not comments or checklist items; use the web app for a full search."),
("desktop-app", "The desktop app for Windows and macOS",
 "Download the desktop app from the Downloads page. It needs Windows 10 or newer, or macOS 13 or newer. It updates itself in the background and asks to restart when an update is ready. There is no Linux app; use the web app in any browser."),
("mobile-apps", "The mobile apps",
 "Larkspur has apps for iPhone and iPad (iOS 17 or newer) and for Android phones and tablets (Android 11 or newer). The apps include boards, tasks, comments, checklists, uploads and notifications. Board settings, custom fields, imports, exports and billing are on the web only."),

# ---------- long guides with sections ----------
("guide-new-workspace", "Admin guide: setting up a new workspace",
 "## Invite your team\nFrom Settings, then Members, invite people by email or share an invite link. Invite links expire after 7 days and can be turned off at any time. Everyone who joins with a link becomes a member, not an admin.\n\n"
 "## Choose roles\nMake at least two people admins, so someone can manage members when the owner is away. Only the owner manages billing. Guests can comment but not edit; use them for clients and contractors.\n\n"
 "## Create your first boards\nStart from a template or a blank board. Keep each board to one team or one project; people get lost in boards with more than about eight columns.\n\n"
 "## Set up security\nOn Enterprise, turn on required 2FA and SSO in Settings, then Security. On Team, ask everyone to turn on 2FA themselves; it can't be required.\n\n"
 "## Connect your tools\nCalendar, Slack and email-to-task are under Settings, then Integrations. Connect Slack per board, not per workspace."),
("guide-billing-faq", "Billing questions, answered",
 "## When am I charged?\nAnnual plans are charged once a year on the day you subscribed. Monthly plans are charged on the same day each month.\n\n"
 "## Which currencies can I pay in?\nUS dollars, euros and British pounds. The currency is chosen at checkout and can't be changed later without cancelling.\n\n"
 "## Can I pay by bank transfer?\nYes, on annual Team plans of 20 members or more and on Enterprise, with an invoice due in 30 days. Everyone else pays by card.\n\n"
 "## Do prices include tax?\nNo. Sales tax or VAT is added at checkout where it applies, based on your billing address. Businesses in the EU with a valid VAT number pay no VAT.\n\n"
 "## What happens when I switch from monthly to annual?\nYou're charged for the year straight away, minus the unused part of your current month."),
("guide-automations", "Automation rules",
 "## What rules do\nA rule does something when something happens on a board: when a task moves to Done, archive it after 7 days; when a task gets the label Urgent, assign it to a person. Board admins create rules from Board settings, then Automations.\n\n"
 "## Limits by plan\nFree boards can have 3 rules. Team boards can have 25. Enterprise boards can have 100. Each workspace can run up to 10,000 rule actions a month on Team, with no monthly limit on Enterprise.\n\n"
 "## What rules can't do\nRules can't send email to people outside the workspace, call other services, or create dependencies between tasks.\n\n"
 "## When a rule doesn't fire\nOpen the rule's history from Board settings, then Automations, then History. It lists each time the rule ran or was skipped, and why. A rule is paused automatically after it fails 20 times in a row."),
("guide-data-privacy", "Your data: where it's kept and how to get it back",
 "## Where your data is stored\nLarkspur stores workspace data in data centres in the United States and the European Union. Enterprise workspaces choose the region when the workspace is created; Free and Team workspaces are stored in the United States.\n\n"
 "## Backups\nEverything is backed up every day and backups are kept for 35 days. Backups restore the whole service after an outage; they can't be used to bring back a single task, so use the Trash for that.\n\n"
 "## Export everything\nThe owner can export a whole workspace from Settings, then Data, as a ZIP of CSV files with attachments. The link arrives by email and works for 7 days.\n\n"
 "## Deleting data\nDeleted workspaces are erased after 30 days, and backups that contain them expire 35 days after that.\n\n"
 "## Privacy requests\nSend requests to see or delete personal data to privacy@larkspur.example. We answer within 30 days."),
("guide-reports", "Reports and dashboards",
 "## Built-in reports\nEvery board has three reports under its Reports tab: tasks completed per week, tasks overdue by assignee, and time from created to done. Reports are on Team and Enterprise.\n\n"
 "## Dashboards\nA dashboard puts reports from several boards on one page. Each workspace can have up to 10 dashboards on Team and unlimited on Enterprise.\n\n"
 "## Sharing\nShare a dashboard with members from its Share button. Dashboards can't be shared with guests or made public.\n\n"
 "## Exporting a report\nEach report can be downloaded as a PNG image or a CSV of the numbers behind it."),
("guide-moving-from-spreadsheets", "Moving from spreadsheets to Larkspur",
 "## Before you import\nPut one task per row and one field per column. Dates work best as YYYY-MM-DD. Remove merged cells and totals rows.\n\n"
 "## Importing\nSave the sheet as CSV and import it from the board menu. Each column can become a task field or a custom field.\n\n"
 "## After the import\nCheck a few tasks by hand. Assignees are matched by email address; names that don't match a member are left blank.\n\n"
 "## Keeping the spreadsheet\nThere's no live sync with Google Sheets or Excel. Export to CSV whenever you need the spreadsheet again."),
("guide-security-overview", "Security at Larkspur",
 "## Encryption\nData is encrypted in transit with TLS 1.2 or newer and at rest with AES-256.\n\n"
 "## Certifications\nLarkspur has a SOC 2 Type II report, available to Enterprise customers under NDA from their named contact.\n\n"
 "## Audit log\nEnterprise workspaces have an audit log of sign-ins, member changes, exports and settings changes, kept for one year and exportable as CSV.\n\n"
 "## Sessions\nYou stay signed in for 30 days on each device. Admins on Enterprise can shorten that to as little as one day.\n\n"
 "## Reporting a vulnerability\nEmail security@larkspur.example. We reply within two working days."),
("guide-getting-help", "Getting help from Larkspur",
 "## Self-serve\nThe help centre and the community forum are open to everyone.\n\n"
 "## Email support\nFree workspaces get email support with a reply within three working days. Team workspaces get a reply within one working day.\n\n"
 "## Enterprise support\nEnterprise workspaces have a named contact and a reply within four hours on working days, plus phone support for outages.\n\n"
 "## What support can't do\nSupport can't reset two-factor sign-in, restore tasks deleted more than 30 days ago, or change the owner without the current owner's request."),

# ---------- release notes ----------
("release-2026-09", "Release notes: September 2026",
 "Android app: uploads now continue in the background. Web: the bell shows a count of unread notifications. Automations: new trigger when a checklist is completed. CSV import: column mapping remembers your last choices. Fixed: calendar sync skipped tasks due on the last day of the month."),
("release-2026-10", "Release notes: October 2026",
 "iPhone: two home screen widgets, My tasks due today and Board column. Reports: time from created to done. Desktop app: paste screenshots into tasks. Fixed: some Slack alerts were sent twice. Fixed: search missed checklist items on boards with more than 500 tasks."),
("release-2026-11", "Release notes: November 2026",
 "Search: filter by due date. Android: notification channels for assignments, mentions and reminders. Guests: up to 50 per workspace, up from 25. Automations: rule history shows why a rule was skipped. Enterprise: admins can shorten how long sessions last."),
("release-2026-12", "Release notes: December 2026",
 "Dashboards: up to 10 per workspace on Team. Desktop app: quick add from anywhere with Ctrl+Shift+L or Cmd+Shift+L. iPhone and iPad: Reduce photo size setting. Billing: pay in British pounds. Fixed: invite links sometimes expired after one day instead of seven."),

# ---------- more replaced versions ----------
("guests-2025", "Guest access (replaced)",
 "This article was replaced on 14 November 2026. Old limit: each workspace could have up to 25 guests. Guests could view and comment, not edit, and did not count toward seats."),
("automations-2025", "Automation rules (replaced)",
 "This article was replaced on 2 September 2026. Old limits: Free boards had no rules and Team boards could have 10."),
("dashboards-2026", "Dashboards (replaced)",
 "This article was replaced on 7 December 2026. Old limit: Team workspaces could have 3 dashboards."),
("desktop-app-2025", "The desktop app (replaced)",
 "This article was replaced on 20 May 2026. Old requirements: Windows 8 or newer, or macOS 11 or newer."),

# ---------- more single-topic articles ----------
("due-date-reminders", "Due-date reminders",
 "Larkspur reminds you of a task's due date by email the day before, at 8am in your time zone, and by push notification in the mobile apps at the same time. You can add a second reminder an hour before a due time from the task's due-date menu."),
("time-zones", "Time zones",
 "Each person's time zone comes from Profile, then Account. Due dates without a time are the same calendar day for everyone. Due dates with a time are shown in each viewer's own time zone."),
("task-links", "Linking tasks and boards",
 "Paste a task's link into another task's description or comment to show it as a card. Type # and a number to link a task on the same board. Links don't block or order tasks; Larkspur has no dependencies."),
("followers", "Following a task",
 "Follow a task from the eye button to get its comments and due-date reminders without being assigned. The assignee and anyone mentioned follow it automatically. Unfollow from the same button."),
("comments-editing", "Editing and deleting comments",
 "You can edit your own comments at any time; edited comments show 'edited'. You can delete your own comments for 24 hours after posting. Board admins can delete any comment on their boards."),
("mentions", "Mentioning people",
 "Type @ and a name in a comment or description to mention a member. They get a notification and start following the task. Guests can be mentioned only on boards they were invited to."),
("board-permissions", "Private and public boards",
 "A board is either open to every member of the workspace or private to the people added to it. Board admins change this in Board settings, then Access. Workspace admins can see every board, private ones included."),
("move-boards", "Moving a board to another workspace",
 "Boards can't be moved between workspaces. Export the board to CSV and import it in the other workspace; comments and attachments don't come across."),
("workspace-rename", "Renaming a workspace or changing its address",
 "Admins rename the workspace in Settings, then General. The workspace address (yourname.larkspur.example) can be changed once every 30 days; the old address redirects for 90 days."),
("multiple-workspaces", "Belonging to more than one workspace",
 "One login can belong to any number of workspaces. Switch between them from the workspace name at the top left. Each workspace is billed on its own; a seat in one doesn't cover another."),
("accessibility", "Accessibility",
 "The web app works with screen readers (NVDA, JAWS and VoiceOver) and can be used entirely from the keyboard. Colour is never the only way information is shown: labels have names as well as colours. Your device's high-contrast and reduced-motion settings are respected."),
("languages", "Languages",
 "Larkspur's apps are available in English, German, French, Spanish, Portuguese and Japanese. Choose yours in Profile, then Account, then Language. The help centre is in English only."),
("status-page", "Is Larkspur down?",
 "Check status.larkspur.example for outages and maintenance. Planned maintenance is announced there at least 48 hours ahead and happens on Sundays between 02:00 and 04:00 UTC. Subscribe on that page to get updates by email."),
("trial", "Trying Team for free",
 "New workspaces can try the Team plan free for 14 days, with no card. At the end of the trial the workspace moves to the Free plan's limits unless the owner subscribes. Nothing is deleted."),
("change-plan", "Changing plans",
 "Owners change plans from Settings, then Billing. Upgrading takes effect at once and you're charged the difference for the rest of the period. Downgrading to Free takes effect at the end of the paid period; boards over Free's limit become read only, not deleted."),
("enterprise-contract", "Enterprise contracts",
 "Enterprise is sold on an annual contract, for 50 members or more. Contact sales from the Pricing page. Enterprise adds SSO, required 2FA, the audit log, data region choice and a named contact."),
("education", "Larkspur for classrooms",
 "Teachers can use the Free plan with students. Schools get 50% off Team, as non-profits do. Student accounts need an email address; Larkspur isn't designed for children under 13 and doesn't allow them to sign up."),
("api-limits", "API limits and errors",
 "The API allows 60 requests a minute per token. Over that, it answers with status 429 and a Retry-After header saying how many seconds to wait. Tokens don't expire, but an admin can revoke any token from Settings, then Members."),
("zapier", "Zapier and other automation services",
 "Larkspur has no official Zapier, Make or IFTTT integration. You can connect them through the API on Team and Enterprise, polling for changes, since Larkspur doesn't send webhooks."),
("custom-domain-email", "Email from a custom domain",
 "Larkspur's emails come from notifications@larkspur.example. Sending them from your own domain isn't possible. Ask your IT team to allow that address if emails land in spam."),
("column-limits", "Columns and work-in-progress limits",
 "A board can have up to 30 columns. Board admins can set a work-in-progress limit on any column; the column turns amber when the limit is reached, but tasks can still be added."),
("sorting-filters", "Sorting and saved filters",
 "Sort a column by due date, priority or created date from its menu. Save a filter from the filter bar to reuse it; saved filters are personal and can't be shared."),
("priority-field", "Task priority",
 "Every task has a priority: none, low, medium, high or urgent. Priority can be shown as a coloured flag on cards and used in filters, sorting and automation rules."),
("recurring-limits", "Limits for recurring tasks",
 "A board can have up to 200 recurring tasks. A recurring task keeps its checklist, labels and assignee on each new copy; comments and attachments stay on the copy they were added to."),
("duplicate-task", "Duplicating a task",
 "Open a task's menu and choose Duplicate. The copy keeps the title, description, checklist, labels and custom fields. You choose whether it keeps the assignee and due date. Comments and attachments aren't copied."),
("print", "Printing a board",
 "Use your browser's print command on a board to print its columns and cards. To print one task with its comments, open the task's menu and choose Print."),
("audit-export", "Exporting the audit log",
 "On Enterprise, admins export the audit log from Settings, then Security, then Audit log, as a CSV of up to one year of events. Each row has the time, person, action and IP address."),
("emoji-reactions", "Reactions on comments",
 "React to a comment with any emoji from the smiley button. Reactions don't send notifications."),
("invite-links", "Invite links",
 "Admins create an invite link from Settings, then Members. Anyone with the link can join as a member until it expires after 7 days or is turned off. On Team, each person who joins adds a seat."),
("ownership-transfer", "Transferring workspace ownership",
 "The current owner transfers ownership from Settings, then Members, by choosing another admin and confirming with their password. The new owner takes over billing at once. If the owner has left and can't be reached, Enterprise customers can ask their named contact; on Free and Team, support can't change the owner."),
("sso-mobile", "SSO in the mobile apps",
 "If your workspace uses SSO, choose Sign in with SSO in the mobile app and enter your work email. The app opens your company's sign-in page, then returns you to Larkspur. If SSO is required, password sign-in is turned off in the apps too."),
]


def main() -> None:
    rows = [{"id": i, "title": t, "body": b} for (i, t, b) in BASE] + [{"id": i, "title": t, "body": b} for (i, t, b) in NEW]
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate article id"
    out = HERE / "data" / "articles.jsonl"
    with out.open("w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} articles ({len(BASE)} from chapter 3.1, {len(NEW)} new) to {out}")


if __name__ == "__main__":
    main()
