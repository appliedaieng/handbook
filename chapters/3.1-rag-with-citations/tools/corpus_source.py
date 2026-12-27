"""Larkspur's help centre: 40 short articles, data/articles.jsonl.

Larkspur is the made-up project-management app used throughout the Handbook; the
twelve articles that chapter 1.3 uses are here word for word. Three articles are
deliberately stale (replaced, with the date) and two pairs cover close topics, so
retrieval has something to get wrong. Written by the editors, December 2026.
"""
import json
from pathlib import Path

A = [
# tasks and boards
("recurring-tasks", "Recurring tasks", "Open a task, choose Repeat, and pick daily, weekly, monthly or a custom rule. A new copy is created when the current one is marked done, not on a fixed date. Recurring tasks are available on every plan, including Free."),
("recurring-tasks-2024", "Recurring tasks (replaced)", "This article was replaced on 3 March 2025. Old behaviour: recurring tasks were created on a fixed schedule whether or not the previous copy was done, and were available on Team and Enterprise only."),
("task-dependencies", "Task dependencies", "Larkspur does not support task dependencies or blocking links between tasks. You can mention another task in a comment with # and its number, which creates a clickable link but no dependency."),
("subtasks", "Subtasks and checklists", "Add a checklist to any task from the Checklist button; each item can have its own assignee and due date. Checklists can hold up to 100 items. Larkspur has no separate subtask type."),
("archive", "Archiving and deleting tasks", "Archived tasks are hidden from boards but stay searchable and can be restored at any time. Deleted tasks go to the Trash and are removed for good after 30 days. Only board admins can empty the Trash early."),
("restore-deleted", "Restoring deleted tasks", "Open the Trash from the board menu to restore a task deleted in the last 30 days. Restored tasks return to their original column with comments and attachments. After 30 days a task cannot be restored, even by support."),
("bulk-edit", "Editing many tasks at once", "Hold Shift and click to select several tasks on a board, then use the bar at the bottom to change assignee, due date, column or labels for all of them. Bulk edit works on up to 200 tasks at a time."),
("templates", "Board templates", "Save any board as a template from Board settings, then Save as template. Templates keep columns, custom fields and checklists but not tasks' assignees or dates. Team and Enterprise workspaces can share templates with every member."),
("custom-fields", "Custom fields", "Board admins can add up to 20 custom fields per board from Board settings, then Fields. Types: text, number, date, dropdown and checkbox. Custom fields are included in CSV exports and can be used in filters."),
("labels-colours", "Labels and colours", "Each board can have up to 30 labels. Board admins rename or recolour a label from Board settings, then Labels, and the change applies to every task that has it."),
("timeline", "Timeline view", "Larkspur has a timeline view that shows tasks by due date. Larkspur does not have a Gantt view or task dependencies. Both are on the public roadmap with no date yet."),
("time-tracking", "Time tracking", "Larkspur does not track time. Many teams use a custom number field called Hours and include it in CSV exports. Time tracking is on the public roadmap with no date yet."),
("dark-mode", "Dark mode", "Larkspur does not have a dark theme yet. It is on the public roadmap. Your device's high-contrast setting is respected."),
("offline", "Using Larkspur offline", "Larkspur needs an internet connection. The mobile apps show tasks you opened recently while offline, read only; you cannot edit until you are back online."),
# data in and out
("csv-export", "Exporting to CSV", "On any board, open the menu (three dots) and choose Export, then CSV. The file includes every task on the board with its custom fields. Comments and attachments are not included. Only board admins can export."),
("csv-import", "Importing from CSV or Trello", "Import a CSV from the board menu, then Import. Each row becomes a task; map columns to fields on the next screen. Trello boards can be imported directly with their lists, cards and checklists. Imports are limited to 5,000 rows."),
("attachments", "Attachments and file limits", "Attach files to a task by dragging them onto it. Each file can be up to 100 MB on Team and Enterprise, and 10 MB on Free. Free workspaces have 2 GB of storage in total; Team and Enterprise have no storage limit."),
("api", "The Larkspur API", "Larkspur has a REST API for reading and writing tasks, boards and comments, available on Team and Enterprise. Create an API token from Profile, then Developer. Larkspur does not offer webhooks; poll the API instead, up to 60 requests a minute."),
# integrations
("calendar-sync", "Calendar sync", "Go to Settings, then Integrations, then Calendar, and connect Google Calendar or Outlook. Tasks with a due date appear as all-day events. Sync runs every 15 minutes and is one way: changes in your calendar do not update Larkspur."),
("slack-alerts", "Slack alerts", "Connect Slack from Settings, then Integrations, then Slack. You can send a board's alerts to one Slack channel per board. Alerts cover new tasks, completed tasks and comments. Due-date reminders are sent by email only."),
("email-notifications", "Email notifications", "Larkspur emails you when you're assigned a task, mentioned, or a task you follow is due tomorrow. Turn each kind on or off in Profile, then Notifications. Daily digest emails go out at 8am in your time zone."),
("email-to-task", "Creating tasks by email", "Every board has its own email address, shown in Board settings, then Email in. Mail sent to it becomes a task; the subject is the title and attachments are kept. Only addresses of workspace members are accepted."),
# people and access
("guest-access", "Guest access", "Invite guests from the board's Share button. Guests can view and comment on the boards they are invited to, but cannot create or edit tasks. Guests are free and do not count toward your seats. Each workspace can have up to 50 guests."),
("roles", "Member roles", "A workspace has one owner, any number of admins, members and guests. Owners manage billing and can delete the workspace. Admins manage members and boards. Ownership can be transferred from Settings, then Members, by the current owner only."),
("remove-member", "Removing a member", "Admins remove a member from Settings, then Members. Their tasks stay on the boards, unassigned, and their seat is freed at the next invoice. A removed member loses access immediately, including on mobile."),
("login-email", "Changing your login email", "Go to Profile, then Account, then Email. Larkspur sends a confirmation link to the new address; the change takes effect when you click it. Your old address keeps working until then."),
("2fa-reset", "Lost two-factor device", "If you lose your 2FA device, use one of the 10 backup codes you saved when you turned on 2FA. If you have no backup codes, your workspace owner can reset 2FA for you from Settings, then Members. Larkspur support cannot reset 2FA."),
("2fa-setup", "Turning on two-factor sign-in", "Turn on 2FA from Profile, then Security, with any authenticator app; SMS codes are not offered. Save the 10 backup codes shown at the end. Enterprise owners can require 2FA for every member from Settings, then Security."),
("sso", "Single sign-on (SSO)", "Enterprise workspaces can sign in with SAML single sign-on through Okta, Microsoft Entra ID or Google Workspace. Set it up in Settings, then Security, then SSO. Once SSO is required, members cannot sign in with a password."),
("sso-2023", "Single sign-on (replaced)", "This article was replaced on 10 January 2025. Old behaviour: SSO was available on Team and Enterprise, through Okta only."),
("password-reset", "Resetting your password", "Choose Forgot password on the sign-in page. The reset link arrives within a few minutes and works for one hour. After five wrong passwords, sign-in is paused for 15 minutes."),
# billing and plans
("plans", "Plans and what they include", "Free: up to 5 members and 3 boards. Team: unlimited boards, 10 to 200 members, $8 per member per month billed annually or $10 monthly. Enterprise: SSO, required 2FA, audit log and a named contact; priced per contract."),
("seats", "Adding and removing seats", "Team workspaces pay per member. Adding a member adds a seat straight away, charged for the rest of the billing period. Removing a member frees the seat at the next invoice; there are no part refunds."),
("card-on-file", "Changing your payment card", "Workspace owners can update the card in Settings, then Billing, then Payment method. The new card is used from the next invoice. Past invoices are not charged again."),
("invoices", "Invoices and tax details", "Owners download invoices from Settings, then Billing, then Invoices. Add a company name, address and tax number under Billing details; they appear on every invoice from then on, not on past ones."),
("refunds", "Refunds", "Annual plans can be refunded in full within 14 days of purchase. Monthly plans are not refunded, but you can cancel at any time and keep access until the end of the month you paid for."),
("refunds-2024", "Refunds (replaced)", "This article was replaced on 1 June 2025. Old policy: annual plans could be refunded within 30 days, and monthly plans within 7 days."),
("failed-payment", "When a payment fails", "If a payment fails, Larkspur retries after 3 and 7 days and emails the owner each time. After 14 days without payment the workspace becomes read only. Nothing is deleted; paying the invoice restores it at once."),
("cancel", "Cancelling and deleting a workspace", "Owners cancel from Settings, then Billing. The workspace stays usable until the end of the paid period, then moves to the Free plan's limits. Deleting a workspace removes all data after 30 days and cannot be undone after that."),
("nonprofit", "Discounts for non-profits and schools", "Registered non-profits and schools get 50% off Team plans. Apply from the Pricing page with proof of status; approval takes up to five working days. The discount does not apply to Enterprise."),
]

if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "data" / "articles.jsonl"
    with out.open("w") as f:
        for (i, title, body) in A:
            f.write(json.dumps({"id": i, "title": title, "body": body}) + "\n")
    print(f"wrote {len(A)} articles to {out}")
