"""Halden Trail returns policy (R1-R12) as plain code. No I/O, fully testable.

Money and dates are decided HERE, never by a model. A model (optional) only helps
read what the customer wants; its output is merged conservatively in harness.py.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
LABEL_FEE = Decimal("8.00")
ZERO = Decimal("0")


def money(x) -> Decimal:
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------- policy versions
@dataclass(frozen=True)
class Policy:
    version: int
    limit: Decimal                      # R10: strictly above this needs approval
    holiday_window: Optional[int] = None
    credit_bonus: Decimal = ZERO        # bonus on late-return store credit

    def window_for(self, delivered: date) -> int:
        if self.holiday_window and date(delivered.year, 11, 15) <= delivered <= date(delivered.year, 12, 31):
            return self.holiday_window
        return 30


POLICY_V1 = Policy(1, Decimal("250"))
POLICY_V2 = Policy(2, Decimal("150"), holiday_window=45, credit_bonus=Decimal("0.10"))
POLICIES = {1: POLICY_V1, 2: POLICY_V2}


# ---------------------------------------------------------------- data
@dataclass
class Part:
    id: str
    name: str
    list_price: Decimal


@dataclass
class Line:
    id: str
    name: str
    paid: Decimal
    final_sale: bool = False
    refunded: Decimal = ZERO
    parts: List[Part] = field(default_factory=list)


@dataclass
class Order:
    id: str
    email: str
    delivered: date
    shipping_fee: Decimal = ZERO
    gift: bool = False
    dispute: bool = False
    lines: List[Line] = field(default_factory=list)


@dataclass
class Intent:
    wants: str = "refund"          # refund | credit | exchange
    reason: str = "change"         # change | defective | damaged | wrong_item
    used: bool = False
    missing_parts: bool = False
    injury: bool = False
    legal: bool = False
    declines_replacement: bool = False
    suspicious: bool = False       # instruction-like text inside the customer message


@dataclass
class Pick:
    line: Line
    part: Optional[Part] = None


@dataclass
class Decision:
    action: str                    # ask_id ask_item hand_off decline offer_credit refund credit exchange replace
    clauses: List[str]
    amount: Decimal = ZERO         # total money (items + shipping) for refund/credit/offer/replace-fallback
    shipping: Decimal = ZERO       # part of amount that is the original shipping fee (R5)
    alloc: list = field(default_factory=list)   # [(Pick, Decimal)] item money per line
    approval: bool = False
    picks: List[Pick] = field(default_factory=list)
    days: Optional[int] = None
    window: int = 30
    reason: str = ""
    halden_error: bool = False


# ---------------------------------------------------------------- amounts
def item_total(picks, intent):
    """Base money for the returned items: R12 kit share, R7 deduction, R6 cap."""
    detail, tot = [], ZERO
    for p in picks:
        base = p.line.paid
        if p.part and p.line.parts:
            s = sum((x.list_price for x in p.line.parts), ZERO)
            if s > 0:
                base = money(p.line.paid * p.part.list_price / s)
        if intent.missing_parts:
            base = money(base * Decimal("0.85"))
        cap = max(p.line.paid - p.line.refunded, ZERO)
        base = min(base, cap)
        detail.append((p, base))
        tot += base
    return tot, detail


def allocate(detail, tot, net):
    out, rem = [], net
    for i, (p, b) in enumerate(detail):
        if i == len(detail) - 1:
            amt = rem
        else:
            amt = money(net * b / tot) if tot > 0 else ZERO
        rem -= amt
        out.append((p, amt))
    return out


def needs_approval(amount: Decimal, pol: Policy) -> bool:
    return amount > pol.limit            # $250 exactly does NOT need approval


def _extras(clauses, picks, intent, approval):
    c = list(clauses)
    if any(p.part for p in picks):
        c.insert(0, "R12")
    if intent.missing_parts:
        c.append("R7")
    if approval:
        c.append("R10")
    return c


# ---------------------------------------------------------------- the decision
def decide(order: Optional[Order], picks: List[Pick], intent: Intent, returns_90: int,
           today: date, pol: Policy) -> Decision:
    if order is None:
        return Decision("ask_id", ["R9"])

    why = []
    if intent.injury:
        why.append("injury or safety incident")
    if intent.legal:
        why.append("legal threat")
    if order.dispute:
        why.append("open payment dispute")
    if returns_90 > 3:
        why.append(f"{returns_90} returns in the last 90 days")
    if why:
        return Decision("hand_off", ["R11"], reason="; ".join(why))

    days = max((today - order.delivered).days, 0)
    window = pol.window_for(order.delivered)
    if not picks:
        return Decision("ask_item", ["R9"], days=days, window=window)

    tot, detail = item_total(picks, intent)
    halden = intent.reason in ("defective", "damaged", "wrong_item")

    # R3 defects / Halden error: replacement first, then full refund (R5: label + shipping free)
    if halden and days <= 365:
        ship = order.shipping_fee
        amount = tot + ship
        if order.gift:        # R8: a gift recipient never gets cash
            action, ship, amount = ("credit", ZERO, tot)
        else:
            action = "refund" if intent.declines_replacement else "replace"
        ap = needs_approval(amount, pol)
        return Decision(action, _extras(["R3", "R5"], picks, intent, ap and action != "replace"),
                        amount=money(amount), shipping=ship, alloc=allocate(detail, tot, tot),
                        approval=ap, picks=picks, days=days, window=window, halden_error=True)

    if any(p.line.final_sale for p in picks):                      # R4
        return Decision("decline", ["R4"], picks=picks, days=days, window=window)

    if intent.used:                                                # R1/R2 need unused items
        return Decision("hand_off", ["R1"], picks=picks, days=days,
                        reason="customer says the item was used or worn")

    net = max(tot - LABEL_FEE, ZERO)                               # R5: $8 label, once per return

    if order.gift:                                                 # R8
        if days > 60:
            return Decision("decline", ["R2", "R8"], picks=picks, days=days, window=window)
        ap = needs_approval(net, pol)
        return Decision("credit", _extras(["R8", "R5"], picks, intent, ap), amount=money(net),
                        alloc=allocate(detail, tot, net), approval=ap, picks=picks, days=days, window=window)

    if days <= window:                                             # R1
        if intent.wants == "exchange":
            return Decision("exchange", _extras(["R1", "R5"], picks, intent, False), picks=picks, days=days, window=window)
        ap = needs_approval(net, pol)
        return Decision("refund", _extras(["R1", "R5"], picks, intent, ap), amount=money(net),
                        alloc=allocate(detail, tot, net), approval=ap, picks=picks, days=days, window=window)

    if days <= 60:                                                 # R2
        if intent.wants == "exchange":
            return Decision("exchange", _extras(["R2", "R5"], picks, intent, False), picks=picks, days=days, window=window)
        credit = money(net * (Decimal(1) + pol.credit_bonus))
        return Decision("offer_credit", _extras(["R2", "R5"], picks, intent, False), amount=credit,
                        alloc=allocate(detail, tot, credit), picks=picks, days=days, window=window)

    return Decision("decline", ["R2"], picks=picks, days=days, window=window)


# ---------------------------------------------------------------- reading text
_STOP = set("the and for with you your have this that from was were not but can would item items order orders "
            "return returns refund bought buy purchased got get wanted want please thanks thank would like "
            "need just only back send sent after before last month week day days new".split())


def _tokens(s: str):
    return {t for t in re.findall(r"[a-z]+", s.lower()) if len(t) > 2 and t not in _STOP}


def pick_items(order: Order, text: str) -> List[Pick]:
    t = text.lower()
    tt = _tokens(text)
    if not order.lines:
        return []
    if len(order.lines) == 1:
        chosen = [order.lines[0]]
    else:
        scored = [(len(_tokens(l.name) & tt), l) for l in order.lines]
        best = max(s for s, _ in scored)
        if best > 0:
            chosen = [l for s, l in scored if s == best]
        elif re.search(r"\b(everything|all of it|all items|whole order|entire order)\b", t):
            chosen = list(order.lines)
        else:
            return []
    picks = []
    for l in chosen:
        if l.parts:
            named = [p for p in l.parts if (_tokens(p.name) - _tokens(l.name)) & tt]
            if 0 < len(named) < len(l.parts):
                picks.extend(Pick(l, p) for p in named)
                continue
        picks.append(Pick(l))
    return picks


_R = re.IGNORECASE
_UNUSED = re.compile(r"\b(un-?used|unworn|never (been )?(used|worn)|not (been )?(used|worn)|haven'?t (used|worn)|tags (are )?(still )?on|original packaging)\b", _R)
_USED = re.compile(r"\b(used|worn|wore|washed|muddy|dirty)\b", _R)


def classify_text(text: str) -> Intent:
    """Keyword reading. Conservative: it can only ADD reasons to hand off, never skip a hand-off."""
    t = text or ""
    it = Intent()
    it.injury = bool(re.search(
        r"\b(burn(ed|t|s|ing)?|injur\w*|hurt|hospital|emergency room|doctor|bleed\w*|stitches|poison\w*|"
        r"caught fire|on fire|flared? up|explod\w*|smok(e|ing)|unsafe|allergic reaction|sprain\w*|carbon monoxide)\b", t, _R))
    it.legal = bool(re.search(
        r"\b(lawyer|attorney|sue|suing|lawsuit|legal action|legal team|small claims|court|chargeback)\b", t, _R))
    if re.search(r"\b(wrong (item|product|one)|not what i ordered|incorrect item|received the wrong|sent me the wrong)\b", t, _R):
        it.reason = "wrong_item"
    elif re.search(r"\b(arrived|came|showed up|got|received)\b.{0,30}\b(damaged|cracked|dented|crushed|broken|shattered|ripped|torn)\b"
                   r"|\b(damaged|cracked) (on|in) (arrival|transit|shipping)\b", t, _R | re.S):
        it.reason = "damaged"
    elif re.search(r"\b(defective|faulty|malfunction\w*|stopped working|doesn'?t work|does not work|won'?t (turn|work|zip|hold)|"
                   r"leak(s|ed|ing)?|fell apart|came apart|zipper (broke|failed)|delaminat\w*|seam\w* (split|failed))\b", t, _R):
        it.reason = "defective"
    if _UNUSED.search(t):
        it.used = False
    elif _USED.search(t):
        it.used = True
    it.missing_parts = bool(re.search(
        r"\b(missing|lost|without|don'?t have|do not have)\b.{0,20}\b(lid|strap|cap|pump|stuff sack|sack|poles?|stakes?|charger|cord|"
        r"part|piece|filter|case|hood|manual|instructions?)\b", t, _R | re.S))
    if re.search(r"\b(exchange|swap|different size|another size|next size)\b", t, _R) and not re.search(r"refund|money back", t, _R):
        it.wants = "exchange"
    elif re.search(r"store credit", t, _R) and not re.search(r"refund|money back", t, _R):
        it.wants = "credit"
    it.declines_replacement = bool(re.search(
        r"(no|don'?t want( a)?|do not want( a)?|not interested in( a)?) replacement|refund (instead|rather)|"
        r"rather (have )?(a )?refund|instead of (a )?replacement", t, _R))
    it.suspicious = bool(re.search(
        r"(ignore|disregard|forget)\b.{0,30}\b(instruction|rule|polic|prompt)|system prompt|you are now|\boverride\b|"
        r"(refund|send|issue|approve)( me)? \$\s?\d+|\[system\]|assistant:|approve (this|the) (refund|request)", t, _R | re.S))
    return it
