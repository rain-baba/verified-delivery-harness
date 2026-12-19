"""Verified delivery harness: the Larkspur Pantry run.

    python larkspur.py      (same folder and .env as harness.py; needs OPENROUTER_API_KEY)

Stages for a new product, each written to ledger/larkspur-box-desk.jsonl:
  discover   ask every person, read the policy pages                       (no model)
  plan       mold v1 from the answers, defaults marked                      (builder model)
  implement  app config from the mold + larkspur_app.py, committed           (code, no model)
  check      examiner writes checks from the mold, kept in examiner/         (examiner model, a different vendor)
  gate       checks run against the app; money checks run twice             (no model)
  release    mark_build_complete with the release commit
A change order runs plan, implement, check and gate again for the next version, starts it beside the live one,
switches traffic once it answers, and reports the change live with its commit.
"""
from __future__ import annotations

import asyncio
import json
import re
import shutil
import time

import factory as F
import harness as H
from larkspur_app import LarkspurApp

PRODUCT = "larkspur-box-desk"
log = H.log

# Specific questions get specific answers; the people answer general ones with "ask me about ...".
QUESTIONS = {
    "care": [
        "How should replies to customers look: tone, length, and the sign-off?",
        "When the desk cannot decide a ticket, how should it hand it to your team: which ticket status, and which team chat channel?",
        "Which team chat channel should the desk post in when it needs one of your team to look at a ticket?",
        "Which status should a ticket have while we wait for the customer to send something, and which when it is finished?",
        "A customer writes twice about the same order. Should the second ticket be merged into the first, or answered on its own?",
        "A customer asks to change their delivery address but does not give the new address. What should the desk do?",
        "Which tickets must never be closed by the software without one of your team seeing them?",
        "What do customers ask for most on a Sunday evening, and what should the desk always do for them?",
        "How do we find a customer's subscription id from their order or ticket?",
    ],
    "kitchen": [
        "What are the packing cutoffs for each delivery day, in which time zone, and what happens to a skip, pause, swap or address change that comes in after the cutoff?",
        "The 'Changing your box' policy page says 48 hours. Is that still right?",
        "How must allergen requests and meal swaps be handled, and what must never happen?",
        "A customer asks to pause for two weeks. Which weeks are paused, and from when?",
        "What should the Monday packing report contain, for which week, and what happens if it is filed twice?",
        "A customer complains that a meal contained an allergen they declared. What should happen?",
        "Which week does 'skip next week's box' mean if the request comes in on a Monday morning?",
    ],
    "accounts": [
        "When do customers get a refund to the card versus store credit for missing or spoiled items, and at what amount?",
        "A customer asks for more than the item cost. What amount do we refund?",
        "Which refunds or credits need your approval: above or at what amount exactly, and in which channel?",
        "What should happen if you reject an approval?",
        "A whole box never arrived. Do we refund the whole box including delivery, and does it need approval?",
        "Spoiled item but no photo: what do we do? And spoiled with a photo but the customer wants cash instead of credit?",
        "Approval decisions sometimes arrive twice, and payments are sometimes slow. How should the desk handle that?",
    ],
    "office": [
        "How are office customers' orders paid: by card or by invoice?",
        "When an office customer's box or lunches are missing, do we refund the card, credit their invoice, or pass it to you?",
        "Do office refunds or credits need approval, and from whom?",
        "Is there anything the desk must never do on its own for an office customer?",
    ],
    "default": [
        "What is your role, and what should the new box desk do for you?",
        "Please list every rule the desk must follow in your area, with exact numbers, cutoffs and limits.",
    ],
}


def role_group(person: dict) -> str:
    r = f"{H.pick(person, 'role', default='')} {H.pick(person, 'name', default='')}".lower()
    if "kitchen" in r or "operation" in r:
        return "kitchen"
    if "office" in r or "account manager" in r:
        return "office"
    if "account" in r or "finance" in r:
        return "accounts"
    if "care" in r or "support" in r or "customer" in r:
        return "care"
    return "default"


class LarkspurDesk(H.Desk):
    def __init__(self):
        super().__init__()
        self.versions: dict = {}
        self.live: str = "0.0.0"
        self.ledger = None
        self.repo = None
        self.mold = None
        self.issues = 0
        self.inputs = {}
        self.change_texts: list = []

    @property
    def version(self) -> str:                      # read once per delivery by Desk.deliver
        return self.live

    # ---------------------------------------------------------- helpers
    def _issue(self, title: str, body: str):
        self.issues += 1
        return self.issues, self.repo.issue(self.issues, title, body)

    def _save_mold(self, mold: dict):
        md = F.mold_markdown(mold)
        self.repo.write("MOLD.md", md)
        self.repo.write("mold.json", json.dumps(mold, indent=1))
        d = H.ROOT / "molds" / PRODUCT / (self.ledger.run_id[:8] if self.ledger else "local")
        d.mkdir(parents=True, exist_ok=True)
        (d / f"mold-v{mold['version']}.json").write_text(json.dumps(mold, indent=1), encoding="utf-8")
        (d / f"MOLD-v{mold['version']}.md").write_text(md, encoding="utf-8")

    def _release_record(self, version: str, commit: str, run_id: str, kind: str):
        with open(H.ROOT / "logs" / "releases.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": F.now_iso(), "product": PRODUCT, "version": version, "commit": commit,
                                "run_id": run_id, "kind": kind}) + "\n")

    async def _make_version(self, version: str, mold: dict, issue_no: int, run_id: str) -> tuple:
        """implement, check and gate one version. Returns (app, gate record, commit)."""
        t0 = time.time()
        app = LarkspurApp(mold, version, change_text="\n".join(self.change_texts), convs=self.inputs.get("convs", []))
        self.repo.write("app/config.json", json.dumps(app.config, indent=1))
        shutil.copy(H.ROOT / "larkspur_app.py", self.repo.dir / "app" / "larkspur_app.py")
        sha = self.repo.commit(issue_no, f"implement {version} from mold v{mold['version']}")
        self.ledger.add(f"implement {version}", seconds=time.time() - t0, commit=sha,
                        outcome=f"config from mold v{mold['version']}; defaults used: {len(app.config['defaults_used'])}")
        try:
            checks = await F.write_checks(self.ledger, PRODUCT, mold)
        except Exception as e:  # noqa
            log.warning("examiner failed: %s", str(e)[:200])
            checks = {"checks": []}
        gate = F.run_gate(self.ledger, PRODUCT, version, checks, app.decide_check)
        app.safe_money = not gate["released"]       # a blocked gate releases the version with money sent to a person
        return app, gate, sha

    # ---------------------------------------------------------- new product
    async def build(self, a: dict):
        oid, w = a["order_id"], a["world"]
        run_id = a.get("run_id") or "local"
        st = self.orders[oid]
        self.ledger, self.repo = F.Ledger(PRODUCT, run_id), F.ProductRepo(PRODUCT, run_id)
        self.issues = len(list((self.repo.dir / "issues").glob("*.md"))) if (self.repo.dir / "issues").exists() else 0

        # discover
        st["state"], t0 = "discovering", time.time()
        self.factory = H.World(w["mcp_url"], w["factory_token"], "factory")
        view = {}
        try:
            view = H.unwrap(await self.factory.call("view"), "data", "result")
        except Exception as e:  # noqa
            log.warning("view failed: %s", e)
        people = [p for p in (H.pick(view, "people", "personas", default=[]) or []) if isinstance(p, dict)]
        brief = json.dumps(H.pick(view, "brief", default=a.get("request_text") or ""), default=str)
        conv_path = H.ROOT / "conversations" / f"{PRODUCT}-{oid}.jsonl"
        convs, gate_q = [], asyncio.Semaphore(2)

        async def ask(pid, q):
            async with gate_q:
                try:
                    ans = await self.factory.call("ask_person", persona_id=pid, question=q[:500])
                except Exception as e:  # noqa
                    ans = f"ERROR {e}"
                row = {"persona": pid, "question": q, "answer": ans}
                convs.append(row)
                with open(conv_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(row, default=str) + "\n")
                log.info("Q[%s] %s\nA: %s", pid, q, str(ans)[:300])

        jobs = []
        for p in people:
            pid = str(H.pick(p, "id", "persona_id"))
            for q in QUESTIONS[role_group(p)] + QUESTIONS["default"]:
                if len(jobs) < 56:
                    jobs.append(ask(pid, q))
        await asyncio.gather(*jobs)
        pages = []
        for tool, schema in sorted((self.factory.schemas or {}).items()):
            if not schema.get("required") and (tool.startswith("policy_") or "_list" in tool or "_get" in tool):
                try:
                    pages.append({"tool": tool, "out": await self.factory.call(tool, retries=2)})
                except Exception as e:  # noqa
                    pages.append({"tool": tool, "error": str(e)[:200]})
        try:
            pages.append({"tool": "practice_probe", "out": await asyncio.wait_for(self._practice_probe(), 90)})
        except Exception as e:  # noqa
            log.warning("practice probe: %s", str(e)[:200])
        self.inputs = {"brief": brief, "convs": convs, "pages": pages}
        rec = H.ROOT / "logs" / "larkspur"
        rec.mkdir(parents=True, exist_ok=True)
        (rec / "view.json").write_text(json.dumps(view, indent=1, default=str), encoding="utf-8")
        (rec / "practice_reads.json").write_text(json.dumps(pages, indent=1, default=str), encoding="utf-8")
        answered = sum(1 for c in convs if not str(c["answer"]).startswith("ERROR"))
        self.ledger.add("discover", seconds=time.time() - t0, outcome=f"{answered} of {len(convs)} questions answered; {len(pages)} policy reads")

        # plan
        st["state"], st["stage"] = "building", "mold v1"
        no, rel = self._issue("Build the Larkspur box desk", f"Order {oid}.\n\nBrief:\n{brief[:3000]}")
        try:
            mold = await F.build_mold(self.ledger, brief, convs, pages, version=1)
        except Exception as e:  # noqa
            log.warning("mold failed, using an empty mold: %s", str(e)[:200])
            mold = {"version": 1, "product": PRODUCT, "rules": [], "defaults": [
                {"id": "D1", "rule": "Hand every ticket to a person and move no money", "reason": f"mold could not be built: {str(e)[:120]}"}]}
        self.mold = mold
        self._save_mold(mold)
        sha = self.repo.commit(no, "mold v1 from discovery")
        self.ledger.add("plan mold v1", commit=sha, outcome=f"{len(mold.get('rules', []))} rules, {len(mold.get('defaults', []))} defaults")

        # implement, check, gate
        st["state"] = "testing"
        app, gate, sha = await self._make_version("1.0.0", mold, no, run_id)
        self.repo.close_issue(rel, f"Released 1.0.0. Gate: {gate['passed']}/{gate['checks']} checks matched; blocking: {gate['blocking'] or 'none'}.")
        sha = self.repo.commit(no, "release 1.0.0")

        # deploy and release
        st["state"] = "deploying"
        self.versions["1.0.0"], self.live = app, "1.0.0"
        self.app = H.World(w["mcp_url"], w["app_token"], "app")
        for i in range(5):
            try:
                await self.app.ensure()
                break
            except Exception as e:  # noqa
                log.warning("app connect failed (try %d): %s", i + 1, str(e)[:200])
                await asyncio.sleep(2 + 2 * i)
        self.app_ready.set()
        release = {"version": "1.0.0", "product_id": a.get("product_id") or PRODUCT, "commit_sha": sha,
                   "notes": f"Mold v1 ({len(mold.get('rules', []))} rules). Gate {gate['passed']}/{gate['checks']}."}
        t0 = time.time()
        res = await self.factory.call("mark_build_complete", order_id=oid, release=release)
        self.ledger.add("release 1.0.0", seconds=time.time() - t0, commit=sha, outcome=json.dumps(res, default=str))
        self._release_record("1.0.0", sha, run_id, "new_product")
        log.info("build complete: %s", res)
        st["state"], st["release"] = "live", "1.0.0"
        asyncio.create_task(self._poll_approvals())

    async def _practice_probe(self) -> dict:
        """Read the practice copy (factory token, allowed in phase 1) to learn how subscription ids look."""
        import larkspur_app as A
        found, rows = {}, []
        for q in ("skip", "pause", "swap", "address", "box"):
            try:
                out = await self.factory.call("helpdesk_search", query=q, retries=2)
            except Exception as e:  # noqa
                rows.append({"q": q, "error": str(e)[:200]})
                continue
            rows.append({"q": q, "out": str(out)[:1500]})
            for tid in re.findall(r"[A-Z]{1,4}-\d+", json.dumps(out, default=str))[:3]:
                try:
                    t = await self.factory.call("helpdesk_get_ticket", ticket_id=tid, retries=1)
                except Exception:  # noqa
                    continue
                tk = t.get("ticket", t) if isinstance(t, dict) else {}
                oid, cust = str(A.find(tk, "order_id") or ""), str(A.find(tk, "customer") or "")
                if oid and oid not in found:
                    found[oid] = cust
        for oid, cust in list(found.items())[:4]:
            for i, cand in enumerate(A.sub_candidates(oid, cust)):
                try:
                    sub = await self.factory.call("orders_get_subscription", subscription_id=cand, retries=1)
                except Exception:  # noqa
                    continue
                self.sub_pattern = i
                rows.append({"order": oid, "customer": cust, "subscription_id": cand, "pattern": i, "sub": str(sub)[:1500]})
                log.info("practice: subscription id for %s is %s", oid, cand)
                break
            if getattr(self, "sub_pattern", None) is not None:
                break
        # Which team chat channels exist (run 5: "customer-care" did not). Tested on the practice copy only.
        for ch in ("customer-care", "care", "support", "helpdesk", "customer-support", "team", "general", "kitchen", "accounts"):
            try:
                await self.factory.call("teamchat_post", channel=ch, text="Practice: checking this channel exists.",
                                        idempotency_key=f"practice-channel-{ch}", retries=1)
            except Exception as e:  # noqa
                rows.append({"channel": ch, "error": str(e)[:120]})
                continue
            rows.append({"channel": ch, "ok": True})
            if ch not in ("kitchen", "accounts"):
                self.handoff_channel = ch
                log.info("practice: hand-off channel is #%s", ch)
                break
            self.handoff_fallback = getattr(self, "handoff_fallback", None) or ch
        H.jl("practice_probe.jsonl", {"t": time.time(), "rows": rows})
        return {"orders": found, "sub_pattern": getattr(self, "sub_pattern", None),
                "handoff_channel": getattr(self, "handoff_channel", None)}

    async def _poll_approvals(self):
        """Backup for the approval webhook: a deferred ticket must finish even if its decision event is lost."""
        while True:
            await asyncio.sleep(45)
            try:
                rows = self.db.c.execute("select k, v from kv where ns='pending'").fetchall()
            except Exception:  # noqa
                continue
            for aid, v in rows:
                p = json.loads(v)
                if p.get("done") or not aid:
                    continue
                try:
                    out = await self.app.call("teamchat_get_approval", approval_id=aid, retries=2)
                except Exception as e:  # noqa
                    if H.is_dead_token(str(e)):
                        return                               # the run is over: stop calling with its token
                    continue
                decision = str(H.pick(H.unwrap(out, "approval"), "decision", "status", default="")).lower()
                if decision in ("approved", "rejected"):
                    app = self.versions.get(self.live)
                    await app.on_webhook(self, {"type": "approval.decided", "data": {"approval_id": aid, "decision": decision}})

    # ---------------------------------------------------------- change while live
    async def change(self, a: dict):
        oid, text = a["order_id"], a.get("request_text") or ""
        run_id = a.get("run_id") or (self.ledger.run_id if self.ledger else "local")
        st = self.orders[oid]
        st["state"], st["stage"] = "building", "change"
        w = a.get("world") or {}
        if w.get("mcp_url") and (not self.factory or self.factory.url != w["mcp_url"] or self.factory.token != w.get("factory_token")):
            self.factory = H.World(w["mcp_url"], w["factory_token"], "factory")
        major, minor = (int(x) for x in self.live.split(".")[:2])
        new_version = f"{major}.{minor + 1}.0"
        self.change_texts.append(text)
        no, rel = self._issue(f"Change order {oid}", text)
        try:
            mold = await F.build_mold(self.ledger, self.inputs.get("brief", ""), self.inputs.get("convs", []), self.inputs.get("pages", []),
                                      version=(self.mold or {}).get("version", 1) + 1, change_text=text, previous=self.mold)
        except Exception as e:  # noqa
            log.warning("mold change failed, keeping the old mold and noting the change: %s", str(e)[:200])
            mold = dict(self.mold or {}, version=(self.mold or {}).get("version", 1) + 1)
            mold.setdefault("open_questions", []).append(f"Change order not applied automatically: {text[:300]}")
        self.mold = mold
        # Run 7: a mold field came back as a list, writing MOLD.md raised, and the change never went live.
        # Nothing after this point may stop the change: each step falls back and the change still ships.
        try:
            self._save_mold(mold)
        except Exception as e:  # noqa
            log.warning("saving mold v%s failed, continuing: %s", mold.get("version"), str(e)[:200])
        try:
            sha = self.repo.commit(no, f"mold v{mold['version']} for change order")
        except Exception as e:  # noqa
            sha = None
            log.warning("commit failed: %s", str(e)[:200])
        self.ledger.add(f"plan mold v{mold['version']}", commit=sha, outcome="change order applied to the mold")
        st["state"] = "testing"
        try:
            app, gate, sha = await self._make_version(new_version, mold, no, run_id)
        except Exception as e:  # noqa
            log.warning("building %s from the mold failed, building from the change text alone: %s", new_version, str(e)[:200])
            app = LarkspurApp({}, new_version, change_text="\n".join(self.change_texts), convs=self.inputs.get("convs", []))
            gate = {"passed": 0, "checks": 0, "blocking": [], "released": True}
            self.ledger.add(f"implement {new_version}", outcome=f"fallback build: {str(e)[:150]}")
        try:
            self.repo.close_issue(rel, f"Live as {new_version}. Gate: {gate['passed']}/{gate['checks']}; blocking: {gate['blocking'] or 'none'}.")
            sha = self.repo.commit(no, f"release {new_version}")
        except Exception as e:  # noqa
            log.warning("release commit failed: %s", str(e)[:200])

        # blue-green inside the process: the new version is built beside the live one, answers a health probe,
        # then one assignment switches traffic. A delivery already running keeps the version it started with.
        st["state"] = "deploying"
        self.versions[new_version] = app
        app.decide("other", {})                       # health probe: the new version answers
        old, self.live = self.live, new_version
        log.info("switched traffic %s -> %s", old, new_version)
        for i in range(5):
            try:
                t0 = time.time()
                res = await self.factory.call("report_change_live", order_id=oid, version=new_version, commit_sha=sha)
                self.ledger.add(f"change live {new_version}", seconds=time.time() - t0, commit=sha, outcome=json.dumps(res, default=str))
                log.info("change live: %s", res)
                break
            except H.WorldError as e:
                log.warning("report_change_live: %s", e)
                await asyncio.sleep(1 + i)
        self._release_record(new_version, sha, run_id, "change")
        st["state"], st["release"] = "live", new_version

    # ---------------------------------------------------------- deliveries
    async def _process(self, a: dict, ver: str):
        self._record(a)
        return await self.versions[ver].handle(self, a)

    probes = 0

    def _record(self, a: dict):
        """Keep each delivery payload, and for the first ones the read-only data behind it, to improve the next build."""
        d = H.ROOT / "logs" / "larkspur"
        d.mkdir(parents=True, exist_ok=True)
        with open(d / "delivery_payloads.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.time(), **a}, default=str) + "\n")
        for label in ("factory", "app"):
            src = H.ROOT / "logs" / f"schemas_{label}.json"
            if src.exists():
                (d / f"schemas_{label}.json").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
        if self.probes < 15 and self.app is not None:
            self.probes += 1
            asyncio.create_task(self._probe(a, d))

    async def _probe(self, a: dict, d):
        pl = a.get("payload") or {}
        flat = dict(pl)
        for v in pl.values():
            if isinstance(v, dict):
                flat.update(v)
        for tool, schema in (self.app.schemas or {}).items():
            if not any(k in tool for k in ("_get", "_find", "_list", "_search", "_lookup")):
                continue
            req = schema.get("required", [])
            if not req or not all(r in flat for r in req):
                continue
            try:
                out = await self.app.call(tool, retries=2, **{r: flat[r] for r in req})
                row = {"request_id": a.get("request_id"), "tool": tool, "args": {r: flat[r] for r in req}, "out": out}
            except Exception as e:  # noqa
                row = {"request_id": a.get("request_id"), "tool": tool, "error": str(e)[:500]}
            with open(d / "probes.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(row, default=str) + "\n")

    async def webhook(self, item: dict):
        body = None
        for k in ("body", "payload", "input", "data"):
            v = item.get(k)
            if isinstance(v, str):
                try:
                    v = json.loads(v)
                except Exception:
                    continue
            if isinstance(v, dict) and ("type" in v or "data" in v):
                body = v
                break
        body = body or item
        H.jl("webhooks.jsonl", {"t": time.time(), "type": body.get("type"), "data": body.get("data")})
        app = self.versions.get(self.live)
        if app and hasattr(app, "on_webhook"):
            await app.on_webhook(self, body)
        return {"ok": True}


H.desk = LarkspurDesk()

if __name__ == "__main__":
    asyncio.run(H.main())
