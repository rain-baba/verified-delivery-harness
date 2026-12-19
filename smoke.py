import asyncio, json, os
os.environ.pop("GEMINI_API_KEY", None)
import harness
from harness import desk
W={"mcp_url":"http://127.0.0.1:8765/mcp","factory_token":"f","app_token":"a"}
async def main():
    print(await desk.submit_order({"order_id":"ORD1","run_id":"r","kind":"new_product","client_name":"HT","request_text":"x","world":W,"virtual_now":"2026-12-13T18:00:00-05:00"}))
    for _ in range(40):
        await asyncio.sleep(0.5)
        if desk.order_status({"order_id":"ORD1"})["state"] in ("live","failed"): break
    print(desk.order_status({"order_id":"ORD1"}))
    now="2026-12-14T09:00:00-05:00"
    for rid,t,o in [("r1","T1","O1"),("r2","T2","O2"),("r3","T6","")]:
        print(rid, await desk.deliver({"request_id":rid,"kind":"ticket.created","virtual_now":now,"payload":{"ticket_id":t,"order_id":o}}))
    print("dup r1:", await desk.deliver({"request_id":"r1","kind":"ticket.created","virtual_now":now,"payload":{"ticket_id":"T1","order_id":"O1"}}))
    ev={"type":"approval.decided","data":{"approval_id":"A1","decision":"approved","by":"tomas"}}
    await desk.webhook({"kind":"webhook","body":json.dumps(ev)}); await desk.webhook({"kind":"webhook","body":json.dumps(ev)})
    await desk.submit_order({"order_id":"CH1","run_id":"r","kind":"change","product_id":"x","client_name":"HT","world":W,
        "request_text":"Holiday: 45 days. 10% bonus. approval limit drops to $150."})
    await asyncio.sleep(1.5)
    print(desk.order_status({"order_id":"CH1"}), desk.version)
    out = await desk.deliver({"request_id":"r4","kind":"ticket.created","virtual_now":now,"payload":{"ticket_id":"T1","order_id":"O1"}})
    print("post-change T1:", out)
    calls = await desk.app.call("dump")
    [print(c) for c in calls["calls"]]
asyncio.run(main())
