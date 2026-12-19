# Results

Every figure below comes from `python tools/make_records.py`, run on `records/raw/`, and is saved in
`results/`. Scores come from `records/simhours/endpoint_runs.json`.

## Larkspur Pantry, run 5 (best run)

Run `01a28f4f-bdf3-710a-9ca8-358bbcaa7619`, composite 89, tier high. Other Larkspur attempts: 45 (run 4);
attempts 1 to 3 lost to Sim Hours outages.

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

## Routing changes

| Change | Reason | Effect (from the ledger) |
| --- | --- | --- |
| Mold retry on the examiner model when the builder returns nothing | Run 4: DeepSeek's mold v1 had no rules | Run 5: DeepSeek returned nothing again; the Mistral retry produced 12 rules and 7 defaults for $0.0017 |
| Builder `max_tokens` 4,000 to 12,000, reasoning effort low | The empty answers looked like the model spending its tokens before any output | Not fixed: mold v1 still used all 12,000 tokens with no output; mold v2 answered with 8,784 |
| Halden: reading model gemini-2.5-flash to gemini-3.5-flash-lite | 404 in Halden run 2 | Not measured (calls were not logged then) |

## Since run 5

The code here has changed since run 5. These changes have not yet been shown working in a clean run:

- **Hand-offs:** an unknown chat channel no longer stops the hand-off; the reply and status still go out. The hand-off channel is now chosen by testing channel names on the practice copy (`larkspur.py`, `_practice_probe`).
- **Subscriptions:** the subscription id is looked up from the practice copy and a set of id patterns (`larkspur_app.py`, `sub_candidates`).
- **Examiner checks:** an answer cut off at the token cap keeps every complete check (`factory.parse_json`). The examiner is asked for at most 18 short checks, retries asking for 10, and the ledger marks a gate that ran no checks.

A sixth Larkspur run (`01a28f7a-ec8d-7698-b4bf-88443e64a1bd`) used this code during the Sim Hours outage on the evening of 19 December. Its records are not in this repository, and it is not the run reported above.
