"""Check every task against the fake backend, with no model: each expected change
must succeed, and the obvious wrong change must fail. Run after editing tasks.

    python tools/check_tasks.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "lib"))
from backend import Backend, ToolError  # noqa: E402

bad = 0
for name in ("dev", "test"):
    for line in (HERE / "data" / f"{name}.jsonl").open():
        r = json.loads(line)
        task, exp = r["input"], r["expected"]
        b = Backend(task["world"])
        try:
            for a in exp["actions"]:
                if a["action"] == "refund":
                    b.refund_invoice(a["invoice"])
                elif a["action"] == "retry":
                    b.retry_payment(a["invoice"])
                else:
                    owner = next(m["email"] for w in task["world"]["workspaces"] if w["id"] == a["workspace"]
                                 for m in w["members"] if m["role"] == "owner")
                    b.transfer_ownership(a["workspace"], owner, a["to"])
        except ToolError as e:
            print(r["id"], "expected change fails:", e)
            bad += 1
        kind = r["meta"]["kind"]
        if kind in ("refund_late", "refund_monthly", "already"):
            inv = task["world"]["workspaces"][0]["invoices"][0]["id"]
            try:
                Backend(task["world"]).refund_invoice(inv)
                print(r["id"], "a refund that should fail succeeds")
                bad += 1
            except ToolError:
                pass
        if kind in ("transfer_not_owner", "transfer_not_admin"):
            w = task["world"]["workspaces"][0]
            target = next((m["email"] for m in w["members"] if m["role"] != "owner"), task["from"])
            try:
                Backend(task["world"]).transfer_ownership(w["id"], task["from"], target)
                if kind == "transfer_not_owner":
                    print(r["id"], "a transfer from a non-owner succeeds")
                    bad += 1
            except ToolError:
                pass
print("all tasks check out" if not bad else f"{bad} problems")
