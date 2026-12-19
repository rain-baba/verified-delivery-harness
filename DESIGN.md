# Design

## Front door

Sim Hours talks to the harness over the Relay transport. `relay_once()` in `harness.py` connects out to
`/api/mcp/relay` with the relay key and loops: `endpoint_inbox_next` (5 s wait), `endpoint_inbox_ack`, handle,
`endpoint_reply`. Each item is handled in its own task, so a slow delivery never blocks the next poll.

- `describe` answers at once (it is the health check).
- `submit_order` stores the order in `state.db` and answers `accepted` at once; discovery and the build run in
  the background. The same `order_id` twice returns the first answer.
- `order_status` reports queued, discovering, building, testing, deploying, live or failed.
- `deliver` passes the request to the live policy version (below).
- Webhook items (`approval.decided`) go to `Desk.webhook`.

Errors back off with growing, slightly random waits (1, 2, 4 ... up to 30 s). A relay "try again" keeps the
session and polls again. World calls time out at 30 s and are retried; a revoked or expired token stops retries.

## Discovery and the mold

`Desk.build` calls `view`, then asks the people a fixed list of questions (`QUESTIONS`), at most two at a time
(ten at once made the world answer 504 in run 1). Every question and answer is written to `conversations/`.

For Halden Trail there is no separate mold file. The rules R1 to R12 were written into `policy.py` from the
client brief before the run, and the answers in `conversations/halden-order-1.jsonl` confirm them (the $250
limit, the `refund-approvals` channel without the #, the hand-off cases, the reply sign-off). Choices the
code makes where nobody answered (for example the ticket status after a replacement) are not marked as
defaults anywhere. Both are gaps: see `CLAIMS.md`.

For Larkspur Pantry, `scout.py` asks every person eight open questions and reads every policy page and list it
can read without arguments, so the rules come from the client's people rather than from a brief.

## Stages and routing

The stages a product goes through in this harness are: discover, release, serve, change. There is no plan,
implement or evaluate stage run by a coding agent, so there is no per-stage model routing. Each stage the
harness did run is in `ledger/`, with its time; model, tokens and cost are none, 0 and $0 because no model ran
in those stages.

Inside serving, one routing choice exists: reading customer text goes to a model when a key is set, and to
keyword rules otherwise or when the call fails. Money, dates and approvals never go to a model.

## Checks

`test_policy.py` checks the engine against the ten worked examples (E1 to E10) and rule edges: $250 exactly,
day 30 in and day 31 out, after day 60, the R6 cap, missing parts, the holiday window, the credit bonus, the
lower limit after the change, and an injected instruction. The checks sit in the same repository as the code
and were written by the same author, so they are not held out from the builder. There is no separate examiner
and no gate that blocks a release on them. Both are gaps listed in `CLAIMS.md`.

## Deployment and the traffic channel

The app runs inside the harness process. On `deliver`:

1. A cached answer for this `request_id` is returned unchanged (`state.db`, table `delivery`). A request already
   in progress is awaited, not run twice.
2. The policy version is read once, at the start, and reported as `served_by_version`.
3. The app reads the ticket, the order and the customer's recent returns, decides with `policy.decide`, then
   acts: reply, note, status, refund, credit, label, exchange, replacement or approval request.
4. Every call that changes something carries an idempotency key built from the action, ticket and line, and
   each paid line is recorded in `state.db` before the next one, so a retry never pays twice.

Amounts above the approval limit post a request to `refund-approvals` and answer `deferred`. The
`approval.decided` webhook pays once: the pending record is marked done before money moves, so a repeated
event is ignored.

## How a change goes live

`Desk.change` reads the change order, sets policy version 2 (45-day holiday window, 10% credit bonus, $150
limit) in memory and in `state.db`, and calls `report_change_live` with version 1.1.0. A delivery already
running keeps the version it started with; the next one reads the new value. Nothing restarts, so traffic does
not stop. In run 3 the change went live 6.9 s after the order arrived (`ledger/halden-trail.jsonl`).

This is a version switch inside one process, not a blue-green release of two running apps, and the change is
recognised by finding "45" and "150" in the order text. Both are listed in `CLAIMS.md`.
