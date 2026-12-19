"""The gate compares the examiner's expected action with the app's in the app's own action names."""
import json
from pathlib import Path

import factory as F
from larkspur_app import LarkspurApp

ROOT = Path(__file__).resolve().parent


import pytest


@pytest.fixture(autouse=True)
def gate_in_tmp(tmp_path, monkeypatch):
    monkeypatch.setattr(F, "ROOT", tmp_path)       # gate files from tests go to a temporary folder


class NoLedger:
    run_id = "test"

    def add(self, *a, **k):
        return {}


def test_examiner_sentences_map_to_actions():
    assert F.action_of("Refund €24 to the card at the meal's price.") == "refund"
    assert F.action_of("Give €12 store credit for photographed lasagne; ask for soup photo") == "credit"
    assert F.action_of("Hold the €300.00 refund until Aoife approves it in #accounts.") == "refund"
    assert F.action_of("Move no money and tell the customer the request was declined.") == "refuse"
    assert F.action_of("Merge the second ticket into the first and apply only one skip.") == "merge"
    assert F.action_of("Refund €72 meal price to card; do not refund the €8 delivery fee.") == "refund"
    assert F.action_of("Set status 'Open' and post in #customer-care for a team member to review.") == "hand_off"
    assert F.action_of("Ask the customer care team for the missing subscription id before acting.") == "hand_off"
    assert F.action_of("hand_off") == "hand_off"


def _check(expect_action, amount, app_action, app_amount, needs_approval=False):
    """One check under test (C1) among two the app gets right, so the checks count as usable."""
    good = [{"id": f"G{i}", "rule_id": "R0", "money": False, "expect": {"action": "Pause the next box.", "amount": None}}
            for i in (1, 2)]
    checks = {"checks": [{"id": "C1", "rule_id": "R1", "money": True, "expect":
                          {"action": expect_action, "amount": amount, "needs_approval": needs_approval}}] + good}

    def app(c):
        if c["id"] == "C1":
            return {"action": app_action, "amount": app_amount, "needs_approval": needs_approval}
        return {"action": "pause", "amount": 0, "needs_approval": False}
    return F.run_gate(NoLedger(), "t", "1.0.0", checks, app)


def test_gate_blocks_paying_when_no_money_expected():
    rec = _check("Move no money and tell the customer the request was declined.", None, "refund", 300.0)
    assert rec["blocking"] == ["C1"] and not rec["released"]


def test_gate_blocks_overpaying():
    rec = _check("Refund €24 to the card.", 24, "refund", 30.0)
    assert rec["blocking"] == ["C1"] and not rec["released"]


def test_gate_passes_the_right_refund():
    rec = _check("Refund €24 to the card at the meal's price.", 24, "refund", 24.0)
    assert rec["passed"] == 3 and rec["released"]


def test_run8_recorded_checks_now_test_the_app():
    """Run 8's recorded checks against the app built from run 8's mold: 0 of 18 matched in the run, now most do."""
    short = "01a29019"
    convs = [json.loads(l) for l in (ROOT / "conversations" / f"larkspur-run8-{short}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    mold = json.loads((ROOT / "molds" / "larkspur-box-desk" / f"run8-{short}" / "mold-v1.json").read_text(encoding="utf-8"))
    checks = json.loads((ROOT / "examiner" / "larkspur-box-desk" / f"checks-{short}-v1.json").read_text(encoding="utf-8"))
    rec = F.run_gate(NoLedger(), "t", "1.0.0", checks, LarkspurApp(mold, "1.0.0", convs=convs).decide_check)
    assert rec["checks"] == 18 and rec["passed"] >= 12 and not rec["blocking"]
