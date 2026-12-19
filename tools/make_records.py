"""Build deliveries/, ledger/ and results/ from the harness's own run logs.

Every figure in RESULTS.md, RELEASES.md and the ledger comes from this script, run on the files in records/raw/
(copied unchanged from the harness's logs/ folder). Nothing is typed in by hand.

    python tools/make_records.py

Runs are told apart by run_id: each run's records are the ones written between that run's new_product order
and the next new_product order in records/raw/orders.jsonl.
"""
import csv
import json
import statistics
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "records" / "raw"

# The Sim Hours runs this repository reports on: (product, run_id, label)
RUNS = [
    ("halden-trail", "01a2803e-5589-7057-885c-ac9a25fbd693", "halden-trail-run3"),
    ("larkspur-box-desk", "01a28e7c-9b61-7203-9482-d10da32fe983", "larkspur-run4"),
    ("larkspur-box-desk", "01a28f4f-bdf3-710a-9ca8-358bbcaa7619", "larkspur-run5"),
    ("larkspur-box-desk", "01a28f7a-ec8d-7698-b4bf-88443e64a1bd", "larkspur-run6"),
    ("larkspur-box-desk", "01a28fe5-b4c5-7552-95f3-1f9792c16111", "larkspur-run7"),
    ("larkspur-box-desk", "01a29019-f076-73e4-86dc-e211cc6d63df", "larkspur-run8"),
]

# The Larkspur harness writes its own stage ledger while it runs (factory.Ledger); records/raw/ledger/ is a copy.
HARNESS_LEDGER = RAW / "ledger"


def load(name):
    p = RAW / name
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="seconds")


def window(orders, run_id):
    """Start and end time (unix seconds) of one run in the logs."""
    starts = sorted(o["t"] for o in orders if o["order"].get("kind") == "new_product")
    mine = [o["t"] for o in orders if o["order"].get("run_id") == run_id and o["order"].get("kind") == "new_product"]
    if not mine:
        raise SystemExit(f"run {run_id} not found in orders.jsonl")
    t0 = mine[0]
    later = [t for t in starts if t > t0]
    return t0, (later[0] if later else float("inf"))


def main():
    orders, deliveries, calls, decisions = load("orders.jsonl"), load("deliveries.jsonl"), load("world_calls.jsonl"), load("decisions.jsonl")
    (ROOT / "deliveries").mkdir(exist_ok=True)
    (ROOT / "ledger").mkdir(exist_ok=True)
    (ROOT / "results").mkdir(exist_ok=True)

    ledgers = {}
    for product, run_id, label in RUNS:
        t0, t1 = window(orders, run_id)
        inrun = lambda rows: [r for r in rows if t0 <= r["t"] < t1]
        dl, wc = inrun(deliveries), inrun(calls)
        run_orders = [o for o in orders if o["order"].get("run_id") == run_id]

        # ---- deliveries/: one row per delivery served
        rows = [{"request_id": r["request_id"], "kind": r.get("kind"), "served_by_version": r.get("served_by_version"),
                 "status": r["status"], "answered_at_utc": iso(r["t"]), "ms": r.get("ms"), "summary": r.get("summary", "")}
                for r in dl]
        with open(ROOT / "deliveries" / f"{label}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

        # ---- ledger/: every stage the harness ran for this product in this run
        own = HARNESS_LEDGER / f"{product}.jsonl"
        ledger = []
        if own.exists():
            ledger = [json.loads(l) for l in own.read_text(encoding="utf-8").splitlines() if l.strip()]
            ledger = [r for r in ledger if r.get("run_id") == run_id]
        if ledger:
            ledgers.setdefault(product, []).extend(ledger)
            write_results(product, run_id, label, dl, wc, ledger)
            continue
        asks = [c for c in wc if c["tool"] == "ask_person"]
        new = next(o for o in run_orders if o["order"]["kind"] == "new_product")
        if asks:
            start = min(c["t"] - c.get("ms", 0) / 1000 for c in asks)
            end = max(c["t"] for c in asks)
            ledger.append({"product": product, "run_id": run_id, "stage": "discover", "harness": "halden-desk-harness (no coding agent)",
                           "model": "none", "tokens": 0, "cost_usd": 0, "started_utc": iso(start), "seconds": round(end - start, 1),
                           "outcome": f"{sum(1 for c in asks if 'error' not in c)} of {len(asks)} questions answered", "commit": None})
        for c in wc:
            if c["tool"] == "mark_build_complete" and "error" not in c:
                ledger.append({"product": product, "run_id": run_id, "stage": "release 1.0.0", "harness": "halden-desk-harness (no coding agent)",
                               "model": "none", "tokens": 0, "cost_usd": 0, "started_utc": iso(new["t"]),
                               "seconds": round(c["t"] - new["t"], 1), "outcome": c.get("out", "")[:200], "commit": None})
        for o in run_orders:
            if o["order"]["kind"] != "change":
                continue
            live = [c for c in wc if c["tool"] == "report_change_live" and "error" not in c and c["t"] >= o["t"]]
            if live:
                ledger.append({"product": product, "run_id": run_id, "stage": "change 1.1.0", "harness": "halden-desk-harness (no coding agent)",
                               "model": "none", "tokens": 0, "cost_usd": 0, "started_utc": iso(o["t"]),
                               "seconds": round(live[0]["t"] - o["t"], 1), "outcome": live[0].get("out", "")[:200], "commit": None})
        ledgers.setdefault(product, []).extend(ledger)
        write_results(product, run_id, label, dl, wc, ledger)

    for product, rows in ledgers.items():
        with open(ROOT / "ledger" / f"{product}.jsonl", "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")


def write_results(product, run_id, label, dl, wc, ledger):
        """results/: the figures RESULTS.md quotes."""
        ms = [r["ms"] for r in dl if r.get("ms") is not None]
        by = {}
        for r in dl:
            k = f'{r.get("served_by_version")} {r["status"]}'
            by[k] = by.get(k, 0) + 1
        tools = {}
        for c in wc:
            tools[c["tool"]] = tools.get(c["tool"], 0) + 1
        res = {
            "run_id": run_id, "product": product,
            "deliveries": len(dl), "by_version_and_status": dict(sorted(by.items())),
            "delivery_ms": {"min": min(ms), "median": statistics.median(ms), "mean": round(statistics.mean(ms)), "max": max(ms)},
            "deliveries_over_120s": sum(1 for m in ms if m > 120000),
            "deferred_for_approval": sum(1 for r in dl if r["status"] == "deferred" and "approval requested" in r.get("summary", "")),
            "deferred_by_error": sum(1 for r in dl if r["status"] == "deferred" and r.get("summary", "").startswith("error")),
            "world_calls": len(wc), "world_call_errors": sum(1 for c in wc if "error" in c), "world_calls_by_tool": dict(sorted(tools.items())),
            "model_cost_usd": round(sum(float(r.get("cost_usd") or 0) for r in ledger), 6),
            "model_tokens": {"in": sum(int(r.get("tokens_in") or 0) for r in ledger),
                             "out": sum(int(r.get("tokens_out") or 0) for r in ledger)} if any("tokens_in" in r for r in ledger) else "not recorded",
            "model_calls_by_model": {m: sum(1 for r in ledger if r.get("model") == m) for m in sorted({r.get("model") for r in ledger}) if m and m != "none"},
            "stages": [{k: r.get(k) for k in ("stage", "model", "seconds", "cost_usd", "outcome", "commit")} for r in ledger],
        }
        (ROOT / "results" / f"{label}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
