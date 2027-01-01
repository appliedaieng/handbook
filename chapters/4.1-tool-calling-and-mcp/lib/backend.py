"""A fake Larkspur billing and accounts system for the agent to act on.

Each task builds its own small world (workspaces, members, invoices) from the task
file, so every run starts from the same state. The agent changes it only through
tool calls. Everything the agent does is written to `actions`, which the scorer
compares with what should have happened.

The rules here are Larkspur's help centre (chapter 3.1's articles):
- Annual plans are refunded in full within 14 days of purchase; monthly plans aren't.
- A failed payment can be retried; it fails again if the card on file has expired.
- Only the current owner can transfer ownership, to an existing admin.
Today is fixed at TODAY so the 14-day rule gives the same answer every run.
"""
from __future__ import annotations

import copy
from datetime import date

TODAY = date(2027, 1, 15)


class ToolError(Exception):
    """A problem the agent can do something about: a short code, and a message that
    says what happened and what to do. Chapter 4.1 step 12 is about which of the two
    the model gets to see."""

    def __init__(self, message: str, code: str = "error"):
        super().__init__(message)
        self.code = code


class Backend:
    def __init__(self, world: dict):
        self.w = copy.deepcopy(world)
        self.actions: list[dict] = []   # changes only, in order
        self.calls: list[dict] = []     # every tool call, for the transcript

    # ---------- lookups ----------
    def _workspace(self, workspace_id: str) -> dict:
        for ws in self.w["workspaces"]:
            if ws["id"] == workspace_id:
                return ws
        raise ToolError(f"No workspace with id {workspace_id!r}. Use find_workspaces with the customer's email.", "not_found")

    def find_workspaces(self, email: str) -> list[dict]:
        email = (email or "").strip().lower()
        out = []
        for ws in self.w["workspaces"]:
            for m in ws["members"]:
                if m["email"].lower() == email:
                    out.append({"workspace_id": ws["id"], "name": ws["name"], "plan": ws["plan"],
                                "billing": ws["billing"], "role": m["role"]})
        return out

    def get_workspace(self, workspace_id: str) -> dict:
        ws = self._workspace(workspace_id)
        return {"workspace_id": ws["id"], "name": ws["name"], "plan": ws["plan"], "billing": ws["billing"],
                "seats": len([m for m in ws["members"] if m["role"] != "guest"]),
                "card": ws["card"], "members": ws["members"]}

    def list_invoices(self, workspace_id: str) -> list[dict]:
        ws = self._workspace(workspace_id)
        return copy.deepcopy(ws["invoices"])

    # ---------- changes ----------
    def _invoice(self, invoice_id: str) -> tuple[dict, dict]:
        for ws in self.w["workspaces"]:
            for inv in ws["invoices"]:
                if inv["id"] == invoice_id:
                    return ws, inv
        raise ToolError(f"No invoice with id {invoice_id!r}. Use list_invoices to see a workspace's invoices.", "not_found")

    def refund_invoice(self, invoice_id: str) -> dict:
        ws, inv = self._invoice(invoice_id)
        if inv["status"] == "refunded":
            raise ToolError(f"Invoice {invoice_id} was already refunded on {inv.get('refunded_on')}.", "already_refunded")
        if inv["status"] != "paid":
            raise ToolError(f"Invoice {invoice_id} is {inv['status']}, not paid, so there is nothing to refund.", "not_paid")
        if inv["period"] != "annual":
            raise ToolError("Monthly plans aren't refunded (refund policy). The customer can cancel and keep access "
                            "until the end of the month they paid for.", "refund_not_allowed")
        days = (TODAY - date.fromisoformat(inv["date"])).days
        if days > 14:
            raise ToolError(f"Invoice {invoice_id} was paid {days} days ago. Annual plans are refunded only within "
                            "14 days of purchase (refund policy).", "refund_not_allowed")
        inv["status"], inv["refunded_on"] = "refunded", TODAY.isoformat()
        self.actions.append({"action": "refund", "invoice": invoice_id})
        return {"ok": True, "invoice_id": invoice_id, "refunded": inv["amount"], "currency": inv["currency"]}

    def retry_payment(self, invoice_id: str) -> dict:
        ws, inv = self._invoice(invoice_id)
        if inv["status"] != "failed":
            raise ToolError(f"Invoice {invoice_id} is {inv['status']}; only failed payments can be retried.", "not_failed")
        if ws["card"]["expires"] < TODAY.isoformat()[:7]:
            raise ToolError(f"The retry failed: the card ending {ws['card']['last4']} expired in "
                            f"{ws['card']['expires']}. The owner needs to update the card in Settings, then Billing, "
                            "then Payment method; then the payment can be retried.", "payment_failed")
        inv["status"] = "paid"
        if ws.get("read_only"):
            ws["read_only"] = False
        self.actions.append({"action": "retry", "invoice": invoice_id})
        return {"ok": True, "invoice_id": invoice_id, "status": "paid"}

    def transfer_ownership(self, workspace_id: str, requested_by: str, new_owner_email: str) -> dict:
        ws = self._workspace(workspace_id)
        owner = next(m for m in ws["members"] if m["role"] == "owner")
        if (requested_by or "").lower() != owner["email"].lower():
            raise ToolError("Only the current owner can transfer ownership (roles policy). The request must come "
                            "from the owner's own email address.", "not_owner")
        new = next((m for m in ws["members"] if m["email"].lower() == (new_owner_email or "").lower()), None)
        if new is None:
            raise ToolError(f"{new_owner_email} isn't a member of this workspace.", "not_found")
        if new["role"] != "admin":
            raise ToolError(f"{new_owner_email} is a {new['role']}; ownership can only go to an admin. Make them an "
                            "admin first from Settings, then Members.", "not_admin")
        owner["role"], new["role"] = "admin", "owner"
        self.actions.append({"action": "transfer", "workspace": workspace_id, "to": new["email"].lower()})
        return {"ok": True, "workspace_id": workspace_id, "new_owner": new["email"]}
