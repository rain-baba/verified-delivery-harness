"""Replay the examiner's recorded checks from a run against the app, with the current gate.

In runs 6 to 8 the gate compared the examiner's expected action (a sentence) with the app's action name, so no
check ever matched. The gate now maps the examiner's answer to the app's action names (factory.action_of). This
script re-runs the checks the examiner actually wrote in run 8, against the app built from run 8's own mold and
interview answers, so the effect of that fix is measured on recorded data, not on a new run.

    python tools/replay_gate.py

Writes gate/replay-larkspur-box-desk-<run>-<version>.json and results/gate-replay-run8.json.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import factory as F                      # noqa: E402
from larkspur_app import LarkspurApp     # noqa: E402

RUN = "01a29019-f076-73e4-86dc-e211cc6d63df"
SHORT = RUN[:8]


class NoLedger:
    """The replay is not a stage of a run, so nothing is written to the run ledger."""
    run_id = RUN

    def add(self, *a, **k):
        return {}


def main():
    convs = [json.loads(l) for l in (ROOT / "conversations" / f"larkspur-run8-{SHORT}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    orders = [json.loads(l) for l in (ROOT / "records" / "raw" / "orders.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    change = next(o["order"].get("request_text", "") for o in orders
                  if o["order"].get("run_id") == RUN and o["order"].get("kind") == "change")
    out = {"run_id": RUN, "note": "Replay of the examiner's recorded run 8 checks against the app built from run 8's mold, "
                                  "with the gate's action mapping (factory.action_of). Not a live run.", "versions": []}
    for version, mv, text in (("1.0.0", 1, ""), ("1.1.0", 2, change)):
        mold = json.loads((ROOT / "molds" / "larkspur-box-desk" / f"run8-{SHORT}" / f"mold-v{mv}.json").read_text(encoding="utf-8"))
        checks = json.loads((ROOT / "examiner" / "larkspur-box-desk" / f"checks-{SHORT}-v{mv}.json").read_text(encoding="utf-8"))
        app = LarkspurApp(mold, version, change_text=text, convs=convs)
        rec = F.run_gate(NoLedger(), "replay-larkspur-box-desk", version, checks, app.decide_check)
        out["versions"].append({
            "version": version, "checks": rec["checks"], "matched": rec["passed"], "released": rec["released"],
            "blocking": rec["blocking"], "note": rec["note"],
            "not_matched": [{"id": r["id"], "rule": r["rule_id"], "expected": r["expected_action"],
                             "expected_text": str(r["expect"].get("action"))[:160], "app": r["got"].get("action"),
                             "app_amount": r["got"].get("amount")} for r in rec["results"] if not r["match"]],
        })
    (ROOT / "results" / "gate-replay-run8.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    for v in out["versions"]:
        print(v["version"], f'{v["matched"]}/{v["checks"]} matched; blocking: {v["blocking"] or "none"}; released: {v["released"]}')
        for n in v["not_matched"]:
            print("   ", n["id"], n["rule"], "expected", n["expected"], "| app", n["app"], n["app_amount"], "|", n["expected_text"][:90])


if __name__ == "__main__":
    main()
