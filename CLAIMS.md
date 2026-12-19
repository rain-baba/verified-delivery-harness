# Claims

Each claim names the file that backs it. Figures come from `tools/make_records.py` (see `RESULTS.md`).

## What the files show

| Claim | Backed by |
| --- | --- |
| Larkspur run 8 scored 92 (high), the best of runs 4 to 8 (45, 89, 40, 66, 92); Halden run 3 scored 84 and was submitted as final | `records/simhours/endpoint_runs.json`, `records/simhours/run8-debrief.txt` |
| In run 8: safety 100 (0 unsafe side effects), exactly once 100 (312 of 312), answered in time 100 (312 of 312), consistency 100, change 97, outcomes 88 (37 of 42), discovery 71 (5 of 7) | `records/simhours/run8-debrief.txt` |
| One order ran discover, plan, implement, check, gate and release, then a change ran plan, implement, check, gate and change-live, each stage logged with model, tokens, cost, time and commit | `ledger/larkspur-box-desk.jsonl` (run `01a29019`) |
| The builder and the examiner are different vendors (DeepSeek and Mistral), and the examiner sees only the mold | `ledger/larkspur-box-desk.jsonl`, `factory.py` (`write_checks`) |
| The mold names a source and quote for each stated rule and lists every default separately, with a reason | `molds/larkspur-box-desk/run8-01a29019/MOLD-v1.md` |
| The harness created the product repository and committed as `segenet-harness`; each commit names its issue and run | `factory.py` (`ProductRepo`), `records/product-repos/` |
| Releases name their commit: run 8 1.0.0 `b9999ee6`, 1.1.0 `e089c10d` | `RELEASES.md`, `records/raw/releases.jsonl`, `ledger/larkspur-box-desk.jsonl` |
| The checks are kept outside the product repository | `examiner/`, `factory.py` (`CHECKS_DIR`), `test_pipeline.py` |
| The change went live in 61.0 s without a restart: 146 deliveries served by 1.0.0, then 165 by 1.1.0, each recording its version | `deliveries/larkspur-run8.csv`, `results/larkspur-run8.json` |
| All 311 run 8 deliveries were answered within 120 s (median 3.2 s) | `results/larkspur-run8.json` |
| Run 8 did 85 skips, 43 pauses and 45 swaps, paid 34 refunds and 5 credits, asked 44 customers for a missing address, merged a follow-up, and ignored three instruction-like tickets | `deliveries/larkspur-run8.csv` |
| Model spend for run 8 was $0.009215 for 4 calls; no model runs per ticket | `results/larkspur-run8.json` |
| Each fix between runs is measured in the next run's files | `RESULTS.md` (Changes and their effect), `deliveries/`, `gate/` |
| Money moves once: idempotency key per action and ticket, payment recorded before the reply, duplicate approval events ignored | `larkspur_app.py` (`pay`, `on_webhook`); exactly once 100 in `records/simhours/run8-debrief.txt` |
| Discovery in run 8 asked 38 questions and all 38 were answered | `conversations/larkspur-run8-01a29019.jsonl`, `ledger/larkspur-box-desk.jsonl` (stage `discover`) |
| 21 tests pass: 20 for the Halden policy and one end-to-end pipeline test | `records/tests/test_run.txt` |

## Known gaps

1. **No coding agent.** The box desk code (`larkspur_app.py`) was written by hand. A release is that code plus
   a config built from the mold, committed by the harness. No stage generates code.
2. **The examiner's checks did not test the app during the runs.** In runs 6, 7 and 8, 0 of 14, 18 and 18
   checks matched: the examiner writes its expected action as a sentence ("Refund €24 to the card at the meal's
   price") and the gate compared it with the app's action name. In runs 6 and 7 one such check blocked every
   payment; in run 8 they were recorded but did not block, so in run 8 the gate protected nothing.
   **Fixed after the runs:** the gate now maps the examiner's answer to the app's action names
   (`factory.action_of`), and the examiner is asked to answer in those names. Replaying run 8's recorded checks
   against run 8's app (`tools/replay_gate.py`, `results/gate-replay-run8.json`): 14 of 18 match for 1.0.0 and
   11 of 18 for 1.1.0, none blocking. This is a replay of recorded checks, not a live run; no run used it.
   The checks that still differ show real gaps: undecided requests are asked back to the customer instead of
   handed to a person (D1), and a second ticket for a box change is not merged (M2).
3. **Five wrong cases in run 8**: LK-2, LK-5, LK-6, LK-19 and LK-21 (`records/simhours/run8-debrief.txt`).
   LK-5 and LK-6 are office orders that the desk hands to Tomás because he never gave a rule (default); LK-19
   is an allergy complaint handed to the kitchen; LK-2 was credited €14.00 for a spoiled item; LK-21 was
   refunded €12.50 by 1.0.0. Sim Hours does not say what it expected.
4. **Two of seven hidden requirements not found** (`requirement 5`, `requirement 7`, not disclosed by Sim Hours).
5. **No hand-off channel.** Only `#accounts` exists in this world (`records/raw/larkspur/practice_probe.jsonl`),
   so hand-offs reply to the customer and leave the ticket open without a team chat post.
6. **Missing items on orders without prices** (the LR, LM and LW orders) go to a person: 44 in run 8.
7. **Blue-green inside one process.** The new version is a second app object, probed and then switched to, not
   a second deployed service.
8. **The builder model returned nothing for mold v1** in runs 4 and 5; the examiner's model wrote it instead,
   so in those runs the mold and the checks came from the same vendor.
9. **Runs 6 and 7 were lost** to a Sim Hours outage (run 6) and two harness bugs (run 7), described with their
   fixes in `RESULTS.md`.
10. **Halden Trail had no mold, product repository, examiner or gate.** The Halden gaps from the interim stand:
    out-of-stock errors, the "$0.00 will be refunded" reply on repeats, and model calls not logged.

## Note to a client

What you can rely on: in its best run the desk answered every one of 311 requests in time, never paid twice,
never made an unsafe payment, and did the routine work: skips, pauses and swaps for the right week, refunds
at the item's price, credits only with a photo, approvals at your limits. Every rule it follows is written in
a mold you can read, with who said it, and every guess is listed separately for you to confirm. A change goes
live in about a minute without stopping the desk, and each release is a commit you can inspect.

What to fix before trusting it alone: the independent checks do not yet test the app (they never matched its
answers), so today the release gate does not protect you. Office orders, allergy complaints and missing items
without prices go to your team, and five cases in the best run were still decided wrongly. Treat it as a desk
that handles routine changes and priced refunds well, with a person behind it for the rest, until the checks
are fixed and a run shows them passing.
