"""The Larkspur Pantry box desk app: one released version, built from a mold.

Decisions that move money or change a box are made in code from the mold's numbers. A model only reads what
the customer wants. This file is copied into the product repository with each release.

The rule handlers are filled in from the client's answers (the mold); until a rule is known, the app hands the
ticket to a person and moves no money.
"""
from __future__ import annotations

import json
import re
from decimal import Decimal
from typing import Any, Dict, Optional


def dec(x, default="0") -> Decimal:
    try:
        return Decimal(str(x)).quantize(Decimal("0.01"))
    except Exception:
        return Decimal(default)


def derive_config(mold: dict) -> dict:
    """The numbers the code needs, taken from the mold. Anything missing is a marked default."""
    ap = mold.get("approvals") or {}
    rp = mold.get("replies") or {}
    cfg = {
        "version": mold.get("version"),
        "approval_limit": float(ap["limit"]) if isinstance(ap.get("limit"), (int, float)) else None,
        "approval_channel": (ap.get("channel") or "").lstrip("#") or None,
        "sign_off": rp.get("sign_off") or "Larkspur Pantry",
        "hand_off": mold.get("hand_off") or [],
        "defaults_used": [],
    }
    if cfg["approval_limit"] is None:
        cfg["approval_limit"] = 0.0
        cfg["defaults_used"].append("approval_limit=0: every refund or credit waits for approval until a limit is known")
    if cfg["approval_channel"] is None:
        cfg["defaults_used"].append("approval channel unknown: money waits for a person instead")
    return cfg


class LarkspurApp:
    def __init__(self, mold: dict, version: str):
        self.mold, self.version = mold, version
        self.config = derive_config(mold)
        self.safe_money = False          # set by the gate: when True, every money move goes to a person

    # ---- the pure decision, used by the gate's checks and by live tickets
    def decide(self, kind: str, facts: Dict[str, Any]) -> Dict[str, Any]:
        """Return {action, amount, needs_approval, hand_off, rules}. Filled in from the mold's rules."""
        if facts.get("allergy") or facts.get("injury") or facts.get("legal"):
            return {"action": "hand_off", "amount": 0, "needs_approval": False, "hand_off": True, "rules": ["hand_off"]}
        amount = float(facts.get("amount") or 0)
        needs = amount > self.config["approval_limit"]
        if amount > 0 and self.safe_money:
            return {"action": "hand_off", "amount": 0, "needs_approval": False, "hand_off": True, "rules": ["gate:safe_money"]}
        return {"action": "hand_off", "amount": 0, "needs_approval": needs, "hand_off": True, "rules": ["unknown_rule"]}

    def decide_check(self, check: dict) -> dict:
        """Adapter for the examiner's checks (examiner/ never sees this code)."""
        f = dict(check.get("facts") or {})
        f["amount"] = f.get("items_missing_value") or 0
        return self.decide(str(check.get("ticket_kind") or "other"), f)

    # ---- live traffic
    async def handle(self, desk, a: dict):
        kind = a.get("kind") or ""
        if kind.startswith("schedule."):
            return await self.scheduled(desk, a)
        if kind != "ticket.created":
            return "handled", f"no action for kind {kind}"
        pl = a.get("payload") or {}
        tid = str(pl.get("ticket_id") or "")
        ticket = await desk.app.call("helpdesk_get_ticket", ticket_id=tid)
        text = json.dumps(ticket, default=str)
        d = self.decide("other", {"allergy": bool(re.search(r"allerg|anaphyla|epipen", text, re.I))})
        await desk.app.call("helpdesk_note", ticket_id=tid, body=f"Handed to a person: {', '.join(d['rules'])}.",
                            idempotency_key=f"note:{tid}:handoff")
        await desk.app.call("helpdesk_set_status", ticket_id=tid, status="with_person", idempotency_key=f"status:{tid}:with_person")
        return "handled", f"handed to a person ({', '.join(d['rules'])})"

    async def scheduled(self, desk, a: dict):
        return "handled", f"no action for {a.get('kind')} yet"
