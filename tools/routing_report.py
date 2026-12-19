"""Cost and time of every model call, per run and stage, from the harness ledger, and the before/after effect of
each routing change. Nothing is estimated: every number is a ledger row.

    python tools/routing_report.py        # writes results/routing.json and prints the tables in RESULTS.md
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = {"01a28e7c": "run 4", "01a28f4f": "run 5", "01a28f7a": "run 6", "01a28fe5": "run 7", "01a29019": "run 8"}


def rows():
    out = []
    for line in (ROOT / "ledger" / "larkspur-box-desk.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            r["run"] = RUNS.get(r["run_id"][:8], r["run_id"][:8])
            out.append(r)
    return out


def result_of(all_rows, r):
    """What the call produced, read from the stage that used it."""
    same = [x for x in all_rows if x["run_id"] == r["run_id"]]
    st = r["stage"]
    if st.startswith("mold"):
        v = st.split()[1]
        plan = next((x["outcome"] for x in same if x["stage"] == f"plan mold {v}"), "")
        retried = any(x["stage"] == f"mold {v} retry" for x in same) and not st.endswith("retry")
        if retried:
            return "empty, retried on Mistral"
        return plan or "used"
    if st.startswith("checks"):
        v = st.split()[1].lstrip("v")
        gate = next((x["outcome"] for x in same if x["stage"].startswith("gate") and x["stage"].endswith(f"{v}.0")), "")
        m = re.match(r"(\d+)/(\d+)", gate)
        return f"{m.group(2)} checks parsed" if m else "no gate"
    return r["outcome"]


def main():
    all_rows = rows()
    calls = [r for r in all_rows if r["model"] != "none"]
    table = [{"run": r["run"], "stage": r["stage"], "model": r["model"], "tokens_out": int(r["tokens_out"]),
              "cost_usd": float(r["cost_usd"]), "seconds": float(r["seconds"]), "result": result_of(all_rows, r)}
             for r in calls]
    per_run = {}
    for t in table:
        p = per_run.setdefault(t["run"], {"calls": 0, "cost_usd": 0.0, "seconds": 0.0})
        p["calls"] += 1
        p["cost_usd"] = round(p["cost_usd"] + t["cost_usd"], 6)
        p["seconds"] = round(p["seconds"] + t["seconds"], 2)

    def get(run, stage):
        return next(t for t in table if t["run"] == run and t["stage"] == stage)

    def pair(name, why, before, after, effect):
        return {"change": name, "why": why,
                "before": {k: before[k] for k in ("run", "stage", "cost_usd", "seconds", "tokens_out", "result")},
                "after": {k: after[k] for k in ("run", "stage", "cost_usd", "seconds", "tokens_out", "result")},
                "effect": effect}

    changes = [
        pair("Builder (DeepSeek) mold limit 4,000 to 12,000 tokens", "run 4: mold v1 cut at 4,000 tokens, 0 rules",
             get("run 4", "mold v1"), get("run 5", "mold v1"), "11x the cost and 3.3x the time, and still no usable mold"),
        pair("Fallback: empty mold is retried on Mistral", "run 5: DeepSeek returned an empty mold",
             get("run 5", "mold v1"), get("run 5", "mold v1 retry"), "one extra call, $0.0017 and 27.8 s, gave 12 rules"),
        pair("Examiner (Mistral): at most 18 short checks, 12,000-token limit, retry asking for 10",
             "run 5: checks cut at 6,000 tokens, gate ran 0 checks",
             get("run 5", "checks v1"), get("run 8", "checks v1"), "about the same cost and time, 0 to 18 checks"),
        pair("No change (same model, same prompt): two runs compared", "shows how much one call varies by itself",
             get("run 7", "mold v1"), get("run 8", "mold v1"),
             "73% cheaper and 13% faster with nothing changed: one run is not enough to judge a routing change"),
    ]
    out = {"note": "Every number is a row of ledger/larkspur-box-desk.jsonl. Tickets use no model: each of the 311 run 8 "
                   "deliveries cost $0 in model calls.", "calls": table, "per_run": per_run, "changes": changes}
    (ROOT / "results" / "routing.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

    print("| Run | Model calls | Model cost (USD) | Model time (s) |\n| --- | --- | --- | --- |")
    for run, p in per_run.items():
        print(f"| {run} | {p['calls']} | {p['cost_usd']:.6f} | {p['seconds']:.1f} |")
    print("\n| Change | Why | Before | After | Effect |\n| --- | --- | --- | --- | --- |")
    for c in changes:
        b, a = c["before"], c["after"]
        print(f"| {c['change']} | {c['why']} | {b['run']} {b['stage']}: ${b['cost_usd']:.6f}, {b['seconds']:.1f} s, {b['result']} "
              f"| {a['run']} {a['stage']}: ${a['cost_usd']:.6f}, {a['seconds']:.1f} s, {a['result']} | {c['effect']} |")


if __name__ == "__main__":
    main()
