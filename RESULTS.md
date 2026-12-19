# Results

Every figure below is produced by `python tools/make_records.py` from `records/raw/` and saved in
`results/halden-trail-run3.json`. Scores come from `records/simhours/endpoint_runs.json`.

## Halden Trail, run 3 (submitted as final)

Run `01a2803e-5589-7057-885c-ac9a25fbd693`, composite 84, tier above_average. Earlier runs: 51 (run 2), 6 (run 1).

### Per stage

| Stage | Time | Model | Tokens | Cost |
| --- | --- | --- | --- | --- |
| discover (10 questions, 10 answered) | 38.6 s | none | 0 | $0 |
| release 1.0.0 (order received to `mark_build_complete`) | 55.2 s | none | 0 | $0 |
| change 1.1.0 (change order received to `report_change_live`) | 6.9 s | none | 0 | $0 |

### Per accepted change

One change accepted: 6.9 s from order to live, $0. Deliveries served by each version: 1.0.0 served 24
(20 handled, 4 deferred), 1.1.0 served 23 (18 handled, 5 deferred).

### Per delivery

- 47 deliveries served, none over the 120 s deadline.
- Time to answer: median 13.7 s, mean 16.4 s, fastest 4.3 s, slowest 39.7 s.
- 9 answered deferred: 5 waiting for approval, 4 because a replacement or exchange was out of stock and the
  harness raised an error before its refund fallback (a known bug, see `CLAIMS.md`).
- 306 calls to the world's services, 8 of them errors.
- Model cost per delivery: not shown. The model that reads customer text is called per ticket, but its tokens
  and cost were not logged (gap 10 in `CLAIMS.md`).

Delivery by delivery: `deliveries/halden-trail-run3.csv`. The seven requests Sim Hours sent again at the end
(`again-TK-...`) were answered without paying twice; for example `again-TK-102` found nothing left to refund.

## Routing changes

| Change | Reason | Effect |
| --- | --- | --- |
| Model for reading customer text: gemini-2.5-flash to gemini-3.5-flash-lite (`GEMINI_MODEL` default in `harness.py`) | gemini-2.5-flash answered 404 in run 2 | Not measured: model calls and failures were not logged to a file. The run 3 console showed some calls still failing, with the keyword rules used instead. |

No other routing exists, because no stage is routed to a coding agent (see `DESIGN.md`).

## Larkspur Pantry

No results yet: no attempt has reached the shift (see `RELEASES.md`).
