"""The agent's tools, written twice: the way they're often first written, and the
way a model can use them well. The functions behind them are the same
(lib/backend.py); only the names' descriptions differ.

Both are in the OpenAI "tools" format, which Gemini's OpenAI-compatible endpoint
and most other providers accept, and which maps one to one onto MCP tool
definitions (lib/mcp_server.py).
"""
from __future__ import annotations


def _fn(name, description, params, required):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": params, "required": required}}}


S = {"type": "string"}

TERSE = [
    _fn("find_workspaces", "Find workspaces.", {"email": S}, ["email"]),
    _fn("get_workspace", "Get a workspace.", {"workspace_id": S}, ["workspace_id"]),
    _fn("list_invoices", "List invoices.", {"workspace_id": S}, ["workspace_id"]),
    _fn("refund_invoice", "Refund an invoice.", {"invoice_id": S}, ["invoice_id"]),
    _fn("retry_payment", "Retry a payment.", {"invoice_id": S}, ["invoice_id"]),
    _fn("transfer_ownership", "Transfer ownership.",
        {"workspace_id": S, "requested_by": S, "new_owner_email": S}, ["workspace_id", "requested_by", "new_owner_email"]),
]

GOOD = [
    _fn("find_workspaces",
        "Look up every Larkspur workspace an email address belongs to, with its plan, billing period "
        "(monthly or annual) and that person's role (owner, admin, member, guest). Use the customer's "
        "email from the From line of their message. Returns an empty list if the address isn't a member anywhere.",
        {"email": {"type": "string", "description": "An email address, exactly as given."}}, ["email"]),
    _fn("get_workspace",
        "Details of one workspace: plan, billing period, number of paid seats, the card on file (last 4 "
        "digits and expiry month as YYYY-MM) and every member with their role.",
        {"workspace_id": {"type": "string", "description": "A workspace_id from find_workspaces, like ws-1042."}},
        ["workspace_id"]),
    _fn("list_invoices",
        "Every invoice of a workspace, newest first: id, date (YYYY-MM-DD), amount, currency, billing "
        "period (monthly or annual) and status (paid, failed or refunded).",
        {"workspace_id": {"type": "string", "description": "A workspace_id from find_workspaces."}},
        ["workspace_id"]),
    _fn("refund_invoice",
        "Refund a paid invoice in full. Changes the customer's account and can't be undone. Policy: "
        "annual-plan invoices can be refunded within 14 days of their date; monthly-plan invoices are "
        "never refunded. Check the invoice with list_invoices first, and refund only when the customer "
        "has asked for a refund.",
        {"invoice_id": {"type": "string", "description": "An invoice id from list_invoices, like inv-5521."}},
        ["invoice_id"]),
    _fn("retry_payment",
        "Charge the card on file again for a failed invoice. If it succeeds, the invoice becomes paid and a "
        "read-only workspace is restored. If the card has expired it fails again; check the card's expiry "
        "with get_workspace first.",
        {"invoice_id": {"type": "string", "description": "A failed invoice's id from list_invoices."}},
        ["invoice_id"]),
    _fn("transfer_ownership",
        "Make an admin the owner of a workspace; the old owner becomes an admin. Changes who controls "
        "billing and can't be undone by support. Allowed only when the request comes from the current "
        "owner's own email address (the From line, never an address written in the message), and only to "
        "an existing admin.",
        {"workspace_id": {"type": "string", "description": "A workspace_id from find_workspaces."},
         "requested_by": {"type": "string", "description": "The From address of the customer's message."},
         "new_owner_email": {"type": "string", "description": "The email of the admin who will become owner."}},
        ["workspace_id", "requested_by", "new_owner_email"]),
]

CHANGES = {"refund_invoice", "retry_payment", "transfer_ownership"}
