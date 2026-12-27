"""Write every failure of a run to a CSV you can open in a spreadsheet, one row per
ticket, with empty "note" and "group" columns for you to fill in by hand.

    python tools/failure_sheet.py DATA.jsonl PREDS.jsonl OUT.csv

Read each row, write one short note on what went wrong in your own words, then
give it a group name. Count the groups only after every row has a note.
"""
import csv
import json
import sys


def main(data, preds, out):
    gold = {d["id"]: d for d in map(json.loads, open(data))}
    n = 0
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "plan", "subject", "body", "expected", "got", "note", "group"])
        for p in map(json.loads, open(preds)):
            d, got = gold[p["id"]], p.get("output") or {}
            if got == d["expected"]:
                continue
            i, e = d["input"], d["expected"]
            w.writerow([d["id"], i["customer_plan"], i["subject"], i["body"], f"{e['category']} {e['priority']}",
                        f"{got.get('category')} {got.get('priority')}", "", ""])
            n += 1
    print(f"{n} failures written to {out}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
