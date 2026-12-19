# Releases

Times and commits come from the harness's ledger (`ledger/`) and `records/raw/releases.jsonl`. Commits are in
the product repository; its bundle is in `records/product-repos/`.

## larkspur-box-desk (Larkspur Pantry)

Run 8, `01a29019-f076-73e4-86dc-e211cc6d63df` (composite 92, best run):

| Version | What | Released (UTC) | Commit |
| --- | --- | --- | --- |
| 1.0.0 | Mold v1: 11 stated rules, 12 marked defaults; same app rules as run 5 plus the subscription lookup and hand-off fixes | 2026-12-19 21:01:22 (`mark_build_complete`, seq 99) | `b9999ee6` |
| 1.1.0 | Mold v2 from the change order (same change as run 5) | 2026-12-19 21:19:16 (`report_change_live`, seq 1510) | `e089c10d0307c16f8dd0c26bd778e482afbdc224` |

Other commits of run 8: mold v1 `395827e7`, implement 1.0.0 `03f4ffcc`, mold v2 `efb14330`, implement 1.1.0
`1561b82e` (`ledger/larkspur-box-desk.jsonl`).

Run 5, `01a28f4f-bdf3-710a-9ca8-358bbcaa7619` (composite 89):

| Version | What | Released (UTC) | Commit |
| --- | --- | --- | --- |
| 1.0.0 | Mold v1: 12 stated rules, 7 marked defaults; approval at €300.00 or more in #accounts; cutoffs Sun/Tue/Thu 18:00 Irish time | 2026-12-19 17:22:34 (`mark_build_complete`, seq 85) | `2a186047546d85399286fed60f52d21d30805921` |
| 1.1.0 | Mold v2 from the change order: missing-item refunds over €20 need approval, spoiled items with a photo refunded to the card, Thursday cutoff moves to Tuesday 12:00 | 2026-12-19 17:42:07 (`report_change_live`, seq 1602) | `ed2948c2681147b978824140a328ce2ba828e281` |

Other commits of run 5: mold v1 `bbc227ae`, implement 1.0.0 `dab938cd`, mold v2 `b09d2ae8`, implement 1.1.0
`5835d777` (`ledger/larkspur-box-desk.jsonl`).

Run 4, `01a28e7c-9b61-7203-9482-d10da32fe983` (composite 45): 1.0.0 released with commit `b0408e0f`; 1.1.0
built with commit `8d916e00`, but `report_change_live` never succeeded during the Sim Hours 503 errors, so
Sim Hours did not record it as live.

Runs 6 (`01a28f7a`, 40) and 7 (`01a28fe5`, 66) released 1.0.0; neither released 1.1.0 (run 6: Sim Hours outage;
run 7: the change order crashed while writing the mold, see `RESULTS.md`).

Attempts 1 to 3 never reached a build because of the Sim Hours outages of 18 and 19 December
(`records/simhours/endpoint_runs.json`).

## halden-refund-desk (Halden Trail)

Run 3, `01a2803e-5589-7057-885c-ac9a25fbd693` (composite 84, submitted as final):

| Version | What | Released (UTC) | Commit |
| --- | --- | --- | --- |
| 1.0.0 | Policy v1: R1 to R12, $250 approval limit, 30-day window | 2026-12-16 19:05:56 (seq 27) | none recorded |
| 1.1.0 | Policy v2: 45-day holiday window, 10% credit bonus, $150 approval limit | 2026-12-16 19:10:22 (seq 278) | none recorded |

The Halden desk had no product repository, so its releases carry no commit.
