"""Section 5: what a budget cap lets through, with and without an output cap.

Runs chapter 1.1's step 10 on its 200 generated tickets with a fake model (no key,
no cost) priced like Gemini 3.5 Flash-Lite, under three budgets, and prints how many
calls ran and what they cost. Takes about 10 seconds.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
CH11 = HERE.parent / "1.1-first-eval-set"
STEPS = {"as written (no output cap)": CH11 / "solutions" / "10-llm-prompt",
         "capped at 64 output tokens": HERE / "solutions" / "capped-output"}
BUDGETS = [0.01, 0.02, 0.05]


def run(solution: Path, budget: float) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "r.json"
        env = dict(os.environ, AAE_MODEL="gemini-3.5-flash-lite")
        subprocess.run([sys.executable, "-m", "aae", "run", "--brief", str(CH11), "--submission", str(solution),
                        "--data", str(CH11 / "data" / "test.jsonl"), "--mock",
                        "--mock-reply", '{"category": "bug", "priority": "P3"}',
                        "--budget", str(budget), "--json", str(out)],
                       check=True, env=env, stdout=subprocess.DEVNULL)
        return json.loads(out.read_text())


def main():
    rows = []
    print(f"{'step':<28} {'budget':>7} {'calls':>6} {'spent':>8} {'items left out':>15}")
    for name, sol in STEPS.items():
        for b in BUDGETS:
            r = run(sol, b)
            rows.append({"step": name, "budget": b, "calls": r["model_calls"], "spent": round(r["cost_usd"], 4),
                         "failed": r["failed_items"]})
            print(f"{name:<28} ${b:>6.2f} {r['model_calls']:>6} ${r['cost_usd']:>7.4f} {r['failed_items']:>15}")
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "budget_table.json").write_text(json.dumps(rows, indent=1) + "\n")


if __name__ == "__main__":
    main()
