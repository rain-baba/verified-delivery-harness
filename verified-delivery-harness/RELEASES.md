# Releases

Times come from `records/raw/world_calls.jsonl` through `tools/make_records.py` (see `ledger/`).

## halden-refund-desk (Halden Trail)

| Version | What | Released (UTC) | Sim Hours run | Commit |
| --- | --- | --- | --- | --- |
| 1.0.0 | Policy v1: R1 to R12, $250 approval limit, 30-day window | 2026-12-16 19:05:56 (`mark_build_complete`, seq 27) | 01a2803e-5589-7057-885c-ac9a25fbd693 | none recorded |
| 1.1.0 | Policy v2: 45-day holiday window, 10% credit bonus, $150 approval limit | 2026-12-16 19:10:22 (`report_change_live`, seq 278) | 01a2803e-5589-7057-885c-ac9a25fbd693 | none recorded |

No commit is named because the release records sent to Sim Hours carried no `commit_sha`, and the harness
did not create a product repository. The code that served both versions is `policy.py` and `harness.py` in
this repository.

## Larkspur Pantry box desk

No release yet. Attempts 1 to 3 never reached a build because of the Sim Hours outages of 18 and 19 December
(`records/simhours/endpoint_runs.json`; Sim Hours confirmed neither was caused by the harness).
