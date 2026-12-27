"""How good is lib/checks.check() at spotting wrong answers, without the answer key?

For one set of predictions: how many documents the check flags, how many of
those really have a wrong field (precision), and how many wrong documents it
catches (recall). A retry only helps on the documents the check flags.

    python tools/checker.py data/test.jsonl results/01-regex-normalised.test.preds.jsonl
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "lib"))
from checks import check  # noqa: E402

spec = importlib.util.spec_from_file_location("score", HERE / "score.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)


def stats(data_path, preds_path):
    rows = {r["id"]: r for r in map(json.loads, open(data_path))}
    flagged = wrong = both = docs = 0
    for p in map(json.loads, open(preds_path)):
        docs += 1
        gold, out = rows[p["id"]]["expected"], p["output"]
        bad = not isinstance(out, dict) or any(not S.field_correct(f, out.get(f), gold[f]) for f in S.FIELDS)
        flag = bool(check(out))
        flagged += flag
        wrong += bad
        both += flag and bad
    return {"docs": docs, "wrong_docs": wrong, "flagged": flagged,
            "precision": round(100 * both / flagged, 1) if flagged else None,
            "recall": round(100 * both / wrong, 1) if wrong else None}


if __name__ == "__main__":
    print(json.dumps(stats(sys.argv[1], sys.argv[2])))
