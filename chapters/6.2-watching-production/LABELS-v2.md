# Larkspur labelling rules, version 2 (day 20)

Version 2 of chapter 1.1's rules: on day 20 Larkspur shipped a Gantt view, so
questions about it are now `how_to`, not `feature_request`. Nothing else changed.

Every ticket is labelled by these rules. They are part of the brief: read them
the way you'd read a support team's runbook.

## Category: the main issue

The main issue is the first problem the customer describes. A second topic
added with "also" doesn't change the category.

| Category | Means |
|---|---|
| `outage` | The app or sync is down for many users at once |
| `bug` | Something in the app behaves wrongly for this customer |
| `billing` | Charges, invoices, payment, plan changes |
| `account_access` | Signing in, 2FA, admins, login email |
| `how_to` | "How do I" or "where is", for something that exists |
| `feature_request` | Asks for something the app doesn't do, even when phrased "how do I" |

Billing and sign-in questions stay `billing` and `account_access`, even when
phrased "how do I" or "where do I".

## What Larkspur has, and doesn't

- **Has:** recurring tasks, CSV export, calendar sync, custom fields, guest access, Slack alerts, Gantt view (since day 20).
- **Doesn't have:** time tracking, dark mode, API webhooks, offline mode, budget tracking.

## Priority

| Priority | When |
|---|---|
| `P1` | Any outage. A blocking bug, billing or access problem for an **enterprise** customer. |
| `P2` | A blocking bug, billing or access problem for a **free** or **team** customer. |
| `P3` | A non-blocking bug, billing or access question, for any plan. A how-to from an **enterprise** customer. |
| `P4` | A how-to from a **free** or **team** customer. Any feature request. |

"Blocking" means the customer or their team can't work, lost data, was charged
wrongly, or is about to be locked out. Tone doesn't count: an angry message
about a cosmetic glitch is still P3, and a calm message about lost data is
still urgent.
