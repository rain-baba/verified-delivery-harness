# Design

## Front door

Sim Hours talks to the harness over the Relay transport. `relay_once()` in `harness.py` connects out to
`/api/mcp/relay` with the relay key and loops: `endpoint_inbox_next` (5 s wait), `endpoint_inbox_ack`, handle,
`endpoint_reply`. Each item is handled in its own task, so a slow ticket never blocks the next poll.

- `describe` answers at once (the health check).
- `submit_order` stores the order in `state.db` and answers `accepted` at once; the build or change runs in the
  background. This matters because Sim Hours drops an order that is not answered within 10 s and does not
  resend it. The same `order_id` twice returns the first answer.
- `order_status` reports queued, discovering, building, testing, deploying, live or failed.
- `deliver` goes to the live version (below). Webhooks (`approval.decided`) go to `Desk.webhook`.

The relay reconnects on its own with growing waits (1, 2, 4 ... 30 s, with jitter), reset to 1 s after a
successful connection. World calls time out at 30 s and retry transient errors (502, 503, 504, timeouts) the
same way. A 401 or expired token stops all calls with that run's token.

## Larkspur pipeline (`larkspur.py`, `factory.py`)

A new product goes through six stages. Each writes one line to `ledger/larkspur-box-desk.jsonl` with model,
tokens, cost, seconds, outcome and commit.

1. **discover** (no model). `view`, then targeted questions (38 in runs 7 and 8) to the four people (care, kitchen, accounts,
   office), at most two at a time. Specific questions are used because the people answer general ones with
   "ask me about anything specific". The policy pages, cutoffs and the practice copy are read too
   (`_practice_probe`). Every answer is in `conversations/`.
2. **plan** (builder model). `factory.build_mold` turns the answers into a mold: each rule with its source
   person or page and a short quote, and every choice nobody answered listed separately as a default with its
   reason. The mold goes to `molds/` and into the product repository as `MOLD.md` and `mold.json`.
3. **implement** (no model). `LarkspurApp` builds the app config from the mold and the answers
   (`derive_config`, `apply_answers`): approval limit and channel, cutoffs, sign-off, refund versus credit. The
   config and `larkspur_app.py` are committed to the product repository.
4. **check** (examiner model, a different vendor). `factory.write_checks` gives the examiner the mold only,
   never the code, and saves the checks to `examiner/`, outside the product repository.
5. **gate** (no model). `factory.run_gate` runs every check against the app's decision function. Money checks
   run twice and must give the same answer. The gate blocks on money safety only: paying more than the check
   expects, paying when it expects nothing, or skipping a required approval. A blocked version still goes
   live, but with every money move handed to a person (`safe_money`). Checks that agree with the app on fewer
   than half the cases are treated as unusable: they are recorded in `gate/` with a note and do not block.
   This rule was added after run 7, where 0 of 18 checks matched (the examiner writes its expected action as a
   sentence) and one of them blocked every refund and credit.
   After the runs, the comparison itself was fixed: `factory.action_of` maps the examiner's answer ("Refund €24
   to the card", "Move no money and tell the customer it was declined") to the app's action names (refund,
   credit, ask_photo, ask, hand_off, refuse, skip, pause, swap, merge), and the examiner is asked to answer in
   those names. `decide_check` answers for the same code paths the live desk uses, including a rejected
   approval (no money, a person follows up) and a box change with no subscription (to a person). Replayed on
   run 8's recorded checks: 14 of 18 match for 1.0.0, 11 of 18 for 1.1.0 (`tools/replay_gate.py`).
6. **release**. `mark_build_complete` with the version and the release commit.

## Product repository

`factory.ProductRepo` creates one git repository per product under `products/<product>/` and commits as
`segenet-harness` (`HARNESS_GIT_NAME`, `HARNESS_GIT_EMAIL`), not as a person. Each piece of work is an issue
file under `issues/` and every commit names its issue (`#1 mold v1 from discovery`) and carries the run id.
Issues are closed with the gate result. A bundle of the product repository is in `records/product-repos/`;
the commits in `RELEASES.md` can be checked against it.

## The app and the traffic

`LarkspurApp.handle` reads the ticket, then:

- skip, pause, swap, address: finds the subscription, works out the week from the packing cutoffs in Irish
  time (a change after the cutoff moves to the following week), refuses a swap into a declared allergen, asks
  for the address when none is given;
- missing or spoiled items: refunds the item's price on the order (not the amount the customer asks for),
  credits spoiled items only with a photo and asks for one otherwise, refunds a whole box up to what is left
  to refund, merges a second ticket on the same order into the first, hands allergy complaints and office
  orders to a person, ignores instruction-like text;
- amounts at or above the approval limit: `teamchat_request_approval` in #accounts, answer `deferred`, pay when
  the decision arrives. A poller checks pending approvals every 45 s in case the webhook is lost;
- the Monday job: files the packing report for the week in the payload.

Every call that changes something carries an idempotency key built from the action and ticket, and each
payment is recorded in `state.db` before the reply, so a repeated delivery, retry or approval event never pays
twice. A repeated `request_id` returns the first answer.

## How a change goes live

`LarkspurDesk.change` runs plan, implement, check and gate again for the next version (mold v2, app 1.1.0),
with the change order applied both by the builder model to the mold and by `apply_change` to the config
(thresholds, refund to card, cutoff moves). The new app object is created beside the live one, answers a
probe, then one assignment switches `self.live`. A delivery already running keeps the version it started
with; every delivery records `served_by_version`. Then `report_change_live` is called with the version and
the release commit. Nothing restarts, so traffic does not stop. This is blue-green inside one process, not
two deployed services.

## Halden Trail (interim)

The Halden desk in `harness.py` uses the same front door and world client. Its rules R1 to R12 are in
`policy.py`, written from the brief before the run and confirmed by the answers in
`conversations/halden-order-1.jsonl`. A change switches the policy version in memory. It has no mold, product
repository, examiner or gate; those were built for Larkspur.
