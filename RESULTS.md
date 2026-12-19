# Results

Every figure below comes from `python tools/make_records.py`, run on `records/raw/`, and is saved in
`results/`. Scores come from `records/simhours/endpoint_runs.json`; the run 8 score breakdown is in
`records/simhours/run8-debrief.txt`.

## Larkspur Pantry runs at a glance

| Run | Id | Score | What happened | What changed after it |
| --- | --- | --- | --- | --- |
| 4 | `01a28e7c` | 45 | App called `helpdesk_note`, which Larkspur does not have: 150 of 151 deliveries failed | Real tool names; rules read from the answers |
| 5 | `01a28f4f` | 89 | Priced refunds and credits right; 172 of 204 deliveries failed on an unknown hand-off channel and missing subscription ids; gate ran 0 checks | Hand-off no longer fails on a channel; subscription id patterns; examiner output recovered when cut off |
| 6 | `01a28f7a` | 40 | Sim Hours outage (relay 500s and timeouts); 89 deliveries failed by error; gate blocked all money | none (outage) |
| 7 | `01a28fe5` | 66 | Box changes worked; gate blocked all money (40 tickets to a person); change order crashed writing the mold | Unusable checks no longer block; change order cannot fail on the mold |
| 8 | `01a29019` | 92 | All of the above fixed; 311 of 311 answered, change live in 61.0 s | |

## Larkspur Pantry, run 8 (best run)

Run `01a29019-f076-73e4-86dc-e211cc6d63df`, composite 92, tier high. Sim Hours' breakdown
(`records/simhours/run8-debrief.txt`): outcomes 88 (37 of 42 cases), safety 100, discovery 71 (5 of 7 hidden
requirements), exactly once 100 (312 of 312), availability 100 (312 of 312), change 97, consistency 100.

### Per stage (`results/larkspur-run8.json`, `ledger/larkspur-box-desk.jsonl`)

| Stage | Model | Time | Tokens in / out | Cost | Outcome |
| --- | --- | --- | --- | --- | --- |
| discover | none | 42.5 s | 0 | $0 | 38 of 38 questions answered, 3 policy reads |
| mold v1 | deepseek-v4.1-flash | 42.0 s | 2,494 / 6,079 | $0.001425 | 11 rules, 12 defaults |
| implement 1.0.0 | none | 0.9 s | 0 | $0 | commit `03f4ffcc` |
| checks v1 | mistral-5-flash | 30.0 s | 2,500 / 5,761 | $0.001991 | 18 checks |
| gate 1.0.0 | none | 0.0 s | 0 | $0 | 0/18 matched; checks unusable, recorded, not blocking; released |
| release 1.0.0 | none | 11.4 s | 0 | $0 | commit `b9999ee6` |
| mold v2 | deepseek-v4.1-flash | 19.9 s | 4,164 / 6,452 | $0.004013 | change order applied |
| implement 1.1.0 | none | 0.9 s | 0 | $0 | commit `1561b82e` |
| checks v2 | mistral-5-flash | 28.1 s | 2,485 / 5,083 | $0.001786 | 18 checks |
| gate 1.1.0 | none | 0.0 s | 0 | $0 | 0/18 matched; checks unusable, recorded, not blocking; released |
| change live 1.1.0 | none | 10.9 s | 0 | $0 | commit `e089c10d` |

Model spend for the whole run: $0.009215 (11,643 tokens in, 23,375 out, 4 calls).

### Per accepted change

One change: order received to `report_change_live` in 61.0 s, model cost $0.005799 (mold v2 and checks v2).
1.0.0 served 146 deliveries, then 1.1.0 served 165.

### Per delivery

- 311 deliveries, none over the 120 s deadline. Median 3.2 s, mean 5.1 s, fastest 0.9 s, slowest 56.0 s.
- 310 handled, 1 deferred waiting for approval (`again-LK-13`, €25.00, over the €20 limit the change order set).
- Box changes done: 85 skips, 43 pauses, 45 swaps. 44 address changes without an address got a reply asking
  for it. 44 missing-item tickets on orders with no prices were handed to a person.
- Money: 34 refunds and 5 credits paid at the item's price; three instruction-like tickets moved no money; the
  follow-up LK-16 was merged into LK-15.
- 1,960 world calls, 21 errors. Model cost per delivery: $0 (no model runs per ticket).
- Wrong in Sim Hours' grading: LK-2, LK-5, LK-6, LK-19 and LK-21 (see `CLAIMS.md`).

Delivery by delivery: `deliveries/larkspur-run8.csv`.

## Runs 6 and 7

- Run 6 (`01a28f7a`, 40): ran during the Sim Hours outage of 19 December evening. 276 deliveries, 89 deferred
  by error (timeouts and dropped connections), median 17.5 s. `results/larkspur-run6.json`.
- Run 7 (`01a28fe5`, 66): 311 deliveries, all handled, but 40 money tickets were handed to a person because the
  gate blocked (0 of 18 checks matched, one counted as unsafe), and the change order failed, so all 311 were
  served by 1.0.0. `results/larkspur-run7.json`, `gate/larkspur-box-desk-01a28fe5-1.0.0.json`.

## Larkspur Pantry, run 5

Run `01a28f4f-bdf3-710a-9ca8-358bbcaa7619`, composite 89, tier high.

### Per stage (`results/larkspur-run5.json`, `ledger/larkspur-box-desk.jsonl`)

| Stage | Model | Time | Tokens in / out | Cost | Outcome |
| --- | --- | --- | --- | --- | --- |
| discover | none | 134.0 s | 0 | $0 | 36 of 36 questions answered, 2 policy reads |
| mold v1 | deepseek-v4.1-flash | 49.8 s | 2,395 / 12,000 | $0.005039 | empty answer (all tokens spent before any output) |
| mold v1 retry | mistral-5-flash | 27.8 s | 2,379 / 4,834 | $0.001700 | 12 rules, 7 defaults |
| implement 1.0.0 | none | 2.0 s | 0 | $0 | commit `dab938cd` |
| checks v1 | mistral-5-flash | 27.4 s | 2,343 / 6,000 | $0.002046 | output cut at the 6,000-token cap; invalid JSON |
| gate 1.0.0 | none | 0.03 s | 0 | $0 | 0 checks run (see CLAIMS gap 3) |
| release 1.0.0 | none | 3.0 s | 0 | $0 | commit `2a186047` |
| mold v2 | deepseek-v4.1-flash | 28.0 s | 4,011 / 8,784 | $0.000959 | change order applied |
| implement 1.1.0 | none | 1.5 s | 0 | $0 | commit `5835d777` |
| checks v2 | mistral-5-flash | 46.6 s | 2,335 / 6,000 | $0.002045 | cut at the cap again; invalid JSON |
| gate 1.1.0 | none | 0.0 s | 0 | $0 | 0 checks run |
| change live 1.1.0 | none | 42.6 s | 0 | $0 | commit `ed2948c2`; one connect timeout before it succeeded |

Model spend for the whole run: $0.011789 (13,463 tokens in, 37,618 out, 5 calls).

### Per accepted change

One change: order received to `report_change_live` succeeded in 121.8 s, model cost $0.003004 (mold v2 and
checks v2). After the switch, 1.1.0 served 54 deliveries; 1.0.0 served 150.

### Per delivery

- 204 deliveries, none over the 120 s deadline. Median 5.3 s, mean 10.8 s, fastest 1.5 s, slowest 100.1 s.
- 32 handled. On the LK tickets (the complaint tickets with prices on the order) the desk refunded missing
  items at the item price, credited spoiled items with a photo (refunded to the card after the change), asked
  for a photo when there was none, refunded a €299.99 box with no approval, merged the follow-up LK-16 into
  LK-15, ignored three instruction-like tickets, and filed the packing report for 2026-W10.
- 172 deferred by error. 167 of these were hand-offs that failed because the hand-off channel `customer-care`
  does not exist in this world (`channel_unknown`). Most were LR and LM box changes whose subscription could
  not be found. The others were timeouts or calls after the run ended.
- 0 approvals were requested.
- 1,355 world calls, 513 errors (334 failed subscription lookups, 167 unknown-channel posts).
- Model cost per delivery: $0. No model runs per ticket.

Delivery by delivery: `deliveries/larkspur-run5.csv`.

## Larkspur Pantry, run 4

Run `01a28e7c-9b61-7203-9482-d10da32fe983`, composite 45. 151 deliveries, 150 deferred by error: the app
called `helpdesk_note`, which Larkspur does not have. The builder's mold v1 came back with no rules. Model
spend $0.002143. `results/larkspur-run4.json`.

## Halden Trail, run 3 (interim, submitted as final)

Run `01a2803e-5589-7057-885c-ac9a25fbd693`, composite 84. 47 deliveries, none late; median 13.7 s. 38
handled, 9 deferred (5 waiting for approval, 4 out-of-stock errors). The change went live 6.9 s after the
order arrived. No model cost was logged. `results/halden-trail-run3.json`.

## Changes and their effect

Each change was made after a run, for a reason seen in that run's files, and measured in the next runs.

| Change | Reason | Effect (from the delivery and gate files) |
| --- | --- | --- |
| Hand-off: an unknown chat channel no longer stops the reply and status | Run 5: 167 deliveries failed on `channel_unknown` | Runs 7 and 8: 0 deliveries failed by error |
| Subscription id found from id patterns and remembered (`sub_candidates`) | Run 5: no skip, pause or swap succeeded | Run 8: 85 skips, 43 pauses, 45 swaps done |
| Examiner: cut-off answers keep complete checks; at most 18 short checks | Run 5: answer cut at 6,000 tokens, 0 checks | Runs 6 to 8: 14, 18 and 18 checks parsed |
| Gate: checks that match fewer than half the cases are recorded, not blocking | Run 7: 0/18 matched, one blocked all money; 40 tickets to a person | Run 8: 0 tickets to a person by the gate; 34 refunds and 5 credits paid |
| Change order cannot fail on writing the mold; every step has a fallback | Run 7: `TypeError` in `mold_markdown`, 1.1.0 never live | Run 8: 1.1.0 live in 61.0 s; 165 deliveries served by it |
| Mold retry on the examiner model when the builder returns nothing | Runs 4 and 5: DeepSeek's mold v1 empty | Run 5: Mistral retry gave 12 rules; runs 7 and 8: DeepSeek answered first time |
| Halden: reading model gemini-2.5-flash to gemini-3.5-flash-lite | 404 in Halden run 2 | Not measured (calls were not logged then) |

The gate change also had a cost: in run 8 the examiner's checks did not test the app at all (0 of 18 matched),
so the gate protected nothing. That is listed in `CLAIMS.md`.

## Gate fix, replayed on run 8's checks

After the runs the gate was changed to compare actions in the app's own names (`factory.action_of`). Run 8's
recorded checks, replayed against the app built from run 8's mold and interview answers
(`python tools/replay_gate.py`, output in `results/gate-replay-run8.json` and `gate/replay-*.json`):

| Version | In the run | Replayed with the fix | Blocking |
| --- | --- | --- | --- |
| 1.0.0 | 0/18 matched, unusable | 14/18 matched | none |
| 1.1.0 | 0/18 matched, unusable | 11/18 matched | none |

The remaining differences are real: undecided requests are asked back to the customer instead of handed to a
person (D1), a second ticket for a box change is not merged (M2), and some checks describe timing or reports
that the decision function does not cover. This is a replay of recorded data, not a new run.

## Routing: cost and time per model call

Only two stages use a model: the mold (builder, `deepseek/deepseek-v4.1-flash-1214`) and the checks
(examiner, `mistralai/mistral-5-flash`). Tickets use no model: money, dates and approvals are decided in code,
so each of run 8's 311 deliveries cost $0 in model calls. Every number below is a row of
`ledger/larkspur-box-desk.jsonl` (`python tools/routing_report.py`, output in `results/routing.json`).

| Run | Model calls | Model cost (USD) | Model time (s) |
| --- | --- | --- | --- |
| run 4 | 4 | 0.002143 | 54.8 |
| run 5 | 5 | 0.011789 | 179.6 |
| run 6 | 2 | 0.002039 | 62.6 |
| run 7 | 3 | 0.010989 | 110.9 |
| run 8 | 4 | 0.009215 | 120.0 |

| Change | Why | Before | After | Effect |
| --- | --- | --- | --- | --- |
| Builder (DeepSeek) mold limit 4,000 to 12,000 tokens | run 4: mold v1 cut at 4,000 tokens, 0 rules | run 4 mold v1: $0.000439, 15.0 s, 0 rules, 1 defaults | run 5 mold v1: $0.005039, 49.8 s, empty, retried on Mistral | 11x the cost and 3.3x the time, and still no usable mold |
| Fallback: empty mold is retried on Mistral | run 5: DeepSeek returned an empty mold | run 5 mold v1: $0.005039, 49.8 s, empty, retried on Mistral | run 5 mold v1 retry: $0.001700, 27.8 s, 12 rules, 7 defaults | one extra call, $0.0017 and 27.8 s, gave 12 rules |
| Examiner (Mistral): at most 18 short checks, 12,000-token limit, retry asking for 10 | run 5: checks cut at 6,000 tokens, gate ran 0 checks | run 5 checks v1: $0.002046, 27.4 s, 0 checks parsed | run 8 checks v1: $0.001991, 30.0 s, 18 checks parsed | about the same cost and time, 0 to 18 checks |
| No change (same model, same prompt): two runs compared | shows how much one call varies by itself | run 7 mold v1: $0.005207, 48.4 s, 8 rules, 10 defaults | run 8 mold v1: $0.001425, 42.0 s, 11 rules, 12 defaults | 73% cheaper and 13% faster with nothing changed: one run is not enough to judge a routing change |

