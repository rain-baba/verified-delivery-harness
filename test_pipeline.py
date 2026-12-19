"""End-to-end test of the Larkspur pipeline against a fake world and fake models (no network).

Checks that one order runs discover, plan, implement, check, gate and release; that the product repository
gets commits by the harness identity naming their issue; that the checks land outside the product repository;
that a change order builds the next version, switches traffic and reports the change live with its commit; and
that every delivery records the version that served it.

    python -m pytest -q test_pipeline.py
"""
import asyncio
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent


@pytest.fixture()
def pipeline(tmp_path, monkeypatch):
    for f in ("harness.py", "factory.py", "larkspur.py", "larkspur_app.py", "policy.py"):
        shutil.copy(HERE / f, tmp_path / f)
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(str(tmp_path))
    for m in ("harness", "factory", "larkspur", "larkspur_app", "policy"):
        sys.modules.pop(m, None)
    import harness as H
    import factory as F
    import larkspur as L

    calls = []

    async def fake_call(self, tool, retries=6, **kw):
        calls.append((tool, kw))
        if tool == "view":
            return {"people": [{"id": "roisin", "role": "Customer care lead"}, {"id": "aoife", "role": "accounts"}], "brief": "box desk"}
        if tool == "ask_person":
            return {"persona_id": kw["persona_id"], "reply": "answer"}
        if tool == "mark_build_complete":
            return {"version": kw["release"]["version"], "seq": 1}
        if tool == "report_change_live":
            return {"version": kw["version"], "seq": 2}
        return {"ok": True}

    async def fake_ensure(self):
        self.schemas = {"helpdesk_get_ticket": {"required": ["ticket_id"]}}

    async def fake_chat(ledger, stage, model, system, user, **k):
        ledger.add(stage, model=model, tokens_in=10, tokens_out=5, cost_usd=0.00001, outcome="ok")
        if stage.startswith("mold"):
            return {"product": "x", "rules": [{"id": "M1", "rule": "r", "source": "aoife", "quote": "q"}],
                    "defaults": [{"id": "D1", "rule": "d", "reason": "nobody said"}], "approvals": {"limit": 40, "channel": "#refunds"}}
        return {"checks": [{"id": "C1", "rule_id": "M1", "money": True, "ticket_kind": "missing",
                            "facts": {"items_missing_value": 10}, "expect": {"action": "hand_off", "amount": 0, "needs_approval": False}}]}

    monkeypatch.setattr(H.World, "call", fake_call)
    monkeypatch.setattr(H.World, "ensure", fake_ensure)
    monkeypatch.setattr(F, "chat", fake_chat)
    desk = L.LarkspurDesk()
    H.desk = desk
    return desk, calls, tmp_path


def test_order_to_change(pipeline):
    desk, calls, root = pipeline
    world = {"mcp_url": "u", "factory_token": "f", "app_token": "a"}

    async def run():
        await desk.submit_order({"order_id": "o1", "run_id": "RUN1", "kind": "new_product", "world": world})
        for _ in range(50):
            await asyncio.sleep(0.05)
            if desk.order_status({"order_id": "o1"})["state"] == "live":
                break
        first = await desk.deliver({"request_id": "q1", "kind": "ticket.created", "payload": {"ticket_id": "T1"}, "virtual_now": "x"})
        again = await desk.deliver({"request_id": "q1", "kind": "ticket.created", "payload": {"ticket_id": "T1"}, "virtual_now": "x"})
        await desk.submit_order({"order_id": "c1", "run_id": "RUN1", "kind": "change", "request_text": "limit 30", "world": world})
        for _ in range(50):
            await asyncio.sleep(0.05)
            if desk.order_status({"order_id": "c1"})["state"] == "live":
                break
        after = await desk.deliver({"request_id": "q2", "kind": "schedule.packing_report", "payload": {}, "virtual_now": "x"})
        return first, again, after

    first, again, after = asyncio.run(run())
    assert first["served_by_version"] == "1.0.0" and again == first          # a repeated request_id returns the first answer
    assert after["served_by_version"] == "1.1.0"                             # traffic switched to the new version

    stages = [json.loads(l)["stage"] for l in (root / "ledger" / "larkspur-box-desk.jsonl").read_text().splitlines()]
    for s in ("discover", "mold v1", "plan mold v1", "implement 1.0.0", "checks v1", "gate 1.0.0", "release 1.0.0",
              "mold v2", "implement 1.1.0", "gate 1.1.0", "change live 1.1.0"):
        assert s in stages, s

    repo = root / "products" / "larkspur-box-desk"
    log = subprocess.run(["git", "log", "--format=%an|%s"], cwd=repo, capture_output=True, text=True, check=True).stdout.splitlines()
    assert all(l.startswith("segenet-harness|#") for l in log)               # harness identity, every commit names its issue
    assert not list(repo.rglob("checks-*.json"))                              # checks are not in the product repository
    assert (root / "examiner" / "larkspur-box-desk" / "checks-RUN1-v1.json").exists()
    assert (root / "molds" / "larkspur-box-desk" / "RUN1/MOLD-v1.md").exists()

    released = [kw["release"] for t, kw in calls if t == "mark_build_complete"][0]
    live = [kw for t, kw in calls if t == "report_change_live"][0]
    heads = subprocess.run(["git", "log", "--format=%H"], cwd=repo, capture_output=True, text=True).stdout.split()
    assert released["commit_sha"] in heads and live["commit_sha"] in heads    # releases name commits in the product repo
