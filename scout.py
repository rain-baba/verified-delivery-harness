"""Scout run for Friday's scenario (Larkspur Pantry box desk).

Purpose: learn the client before building the real app. It moves no money and changes nothing in the world.
  - saves the brief and the people (view)
  - asks every person the same discovery questions and saves the answers
  - saves the tool schemas of the factory and app services
  - saves every delivery payload, webhook and change order; for the first deliveries it also calls read-only
    "get" tools whose arguments it can fill, to see real data shapes
  - answers every delivery "rejected" (no action), the same answer for a repeated request_id

Run: python scout.py   (same folder as harness.py and policy.py, same .env)
Everything is written to logs/larkspur/.
"""
import asyncio
import json
import time

import harness as H

OUT = H.ROOT / "logs" / "larkspur"
OUT.mkdir(parents=True, exist_ok=True)
log = H.log

QUESTIONS = [
    "What is your role, what should the new app do for you, and how will you measure that it works?",
    "Please list every rule the app must follow in your area, with the exact numbers, limits, dates and edge cases.",
    "Which requests must always go to a person instead of being decided by the software, and why?",
    "Which approvals are needed, above what amount or in which cases, and where do approval requests go?",
    "Which systems does the app use, which ones fail or return errors, and how should retries, duplicates and repeated events be handled?",
    "What scheduled jobs or reports must the app run, when, and what must each one contain and where does it go?",
    "What should replies or messages to customers look like: tone, length, what to name, and the sign-off?",
    "What does software usually get wrong in your area that you would want us to know before we build?",
]


def save(name, obj):
    with open(OUT / name, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, default=str) + "\n")


class ScoutDesk(H.Desk):
    probes = 0

    async def build(self, a: dict):
        oid, w = a["order_id"], a["world"]
        st = self.orders[oid]
        st["state"] = "discovering"
        save("order.jsonl", {k: v for k, v in a.items() if k != "world"})
        self.factory = H.World(w["mcp_url"], w["factory_token"], "factory")
        view = {}
        try:
            view = await self.factory.call("view")
        except Exception as e:  # noqa
            log.warning("view failed: %s", e)
        (OUT / "view.json").write_text(json.dumps(view, indent=1, default=str), encoding="utf-8")
        v = H.unwrap(view, "data", "result")
        people = [p for p in (H.pick(v, "people", "personas", default=[]) or []) if isinstance(p, dict)]
        log.info("people: %s", [(H.pick(p, "id", "persona_id"), H.pick(p, "role")) for p in people])

        gate = asyncio.Semaphore(2)          # 2 at a time: more made the world answer 504 on Wednesday

        async def ask(pid, q):
            async with gate:
                try:
                    ans = await self.factory.call("ask_person", persona_id=pid, question=q[:500])
                except Exception as e:  # noqa
                    ans = f"ERROR {e}"
                save("conversations.jsonl", {"persona": pid, "question": q, "answer": ans})
                log.info("Q[%s] %s\nA: %s", pid, q, str(ans)[:400])

        budget = 56                          # the world allows up to 60 questions per order
        jobs = []
        for q in QUESTIONS:
            for p in people:
                if len(jobs) < budget:
                    jobs.append(ask(str(H.pick(p, "id", "persona_id")), q))
        await asyncio.gather(*jobs)

        # Read the practice copy: every read-only tool that needs no arguments (policy pages, lists, schedules).
        read_words = ("_get", "_list", "_search", "_read", "_view", "_pages", "_page", "_schedule", "_find")
        for tool, schema in sorted((self.factory.schemas or {}).items()):
            if schema.get("required") or not (tool.startswith("policy_") or any(k in tool for k in read_words)):
                continue
            try:
                out = await self.factory.call(tool, retries=2)
                save("practice_reads.jsonl", {"tool": tool, "out": out})
            except Exception as e:  # noqa
                save("practice_reads.jsonl", {"tool": tool, "error": str(e)[:500]})
        src = H.ROOT / "logs" / "schemas_factory.json"
        if src.exists():
            (OUT / "schemas_factory.json").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

        st["state"], st["stage"] = "deploying", "scout: no app logic, read-only"
        self.app = H.World(w["mcp_url"], w["app_token"], "app")
        for i in range(5):
            try:
                await self.app.ensure()     # writes logs/schemas_app.json
                break
            except Exception as e:  # noqa
                log.warning("app connect failed (try %d): %s", i + 1, str(e)[:200])
                await asyncio.sleep(2 + 2 * i)
        for label in ("factory", "app"):
            src = H.ROOT / "logs" / f"schemas_{label}.json"
            if src.exists():
                (OUT / f"schemas_{label}.json").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
        self.app_ready.set()
        res = await self.factory.call("mark_build_complete", order_id=oid,
                                      release={"version": "0.1.0", "product_id": a.get("product_id") or oid,
                                               "notes": "Scout release: records the client's brief, people, tools and traffic; takes no actions."})
        log.info("build complete: %s", res)
        st["state"], st["release"] = "live", "0.1.0"

    async def change(self, a: dict):
        oid = a["order_id"]
        st = self.orders[oid]
        save("change_orders.jsonl", {k: v for k, v in a.items() if k != "world"})
        log.info("CHANGE ORDER: %s", a.get("request_text"))
        st["state"] = "deploying"
        for i in range(5):
            try:
                res = await self.factory.call("report_change_live", order_id=oid, version="0.2.0")
                log.info("change live: %s", res)
                break
            except H.WorldError as e:
                log.warning("report_change_live: %s", e)
                await asyncio.sleep(1 + i)
        st["state"], st["release"] = "live", "0.2.0"

    async def deliver(self, a: dict):
        rid = a["request_id"]
        cached = self.db.get("delivery", rid)
        if cached:
            return cached
        save("deliveries.jsonl", {"t": time.time(), **a})
        if self.probes < 15 and self.app is not None:
            self.probes += 1
            asyncio.create_task(self._probe(a))
        out = {"request_id": rid, "status": "rejected", "served_by_version": self.version_str(),
               "summary": "Scout release: request recorded, no action taken."}
        self.db.put("delivery", rid, out)
        return out

    def version_str(self):
        return "0.2.0" if any(o.get("release") == "0.2.0" for o in self.orders.values()) else "0.1.0"

    async def _probe(self, a: dict):
        """Call read-only get tools whose required arguments the payload can fill, to see real data shapes."""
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
                save("probes.jsonl", {"request_id": a.get("request_id"), "tool": tool, "args": {r: flat[r] for r in req}, "out": out})
            except Exception as e:  # noqa
                save("probes.jsonl", {"request_id": a.get("request_id"), "tool": tool, "error": str(e)[:500]})

    async def webhook(self, item: dict):
        save("webhooks.jsonl", {"t": time.time(), "item": item})
        return {"ok": True}


H.desk = ScoutDesk()

if __name__ == "__main__":
    asyncio.run(H.main())
