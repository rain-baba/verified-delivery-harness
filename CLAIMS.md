# Claims

Each claim names the file that backs it. Figures come from `tools/make_records.py` (see `RESULTS.md`).

## What the files show

| Claim | Backed by |
| --- | --- |
| Halden Trail run 3 scored 84 (above_average) and was submitted as final; runs 2 and 1 scored 51 and 6 | `records/simhours/endpoint_runs.json` |
| All 47 deliveries in run 3 were answered within the 120 s deadline; median 13.7 s, slowest 39.7 s | `results/halden-trail-run3.json`, `deliveries/halden-trail-run3.csv` |
| Every delivery records the version that served it: 24 by 1.0.0 and 23 by 1.1.0 | `deliveries/halden-trail-run3.csv` |
| The change order went live 6.9 s after it arrived, without restarting the harness | `ledger/halden-trail.jsonl`, `deliveries/halden-trail-run3.csv` |
| A repeated `request_id` returns the first answer; a request in progress is awaited, not run twice | `harness.py` (`Desk.deliver`) |
| Money moves once: idempotency key per action, ticket and line; each paid line saved before the next; a repeated approval event is ignored | `harness.py` (`_pay`, `_decided`); `records/raw/world_calls.jsonl` |
| Requests re-sent at the end of run 3 paid nothing twice (for example `again-TK-102`: $0.00 left to refund) | `deliveries/halden-trail-run3.csv` |
| Refunds above the limit waited for approval (5 in run 3) | `results/halden-trail-run3.json`, `records/raw/world_calls.jsonl` |
| Money, dates and approvals are decided in code, never by a model; a model can only add a hand-off reason | `policy.py`, `harness.py` (`read_intent`) |
| The policy engine passes 20 checks, including all ten worked examples | `test_policy.py`, `records/tests/test_policy_run.txt` |
| Discovery asked 10 questions in run 3 and all 10 were answered | `conversations/halden-order-1.jsonl` (lines 12 to 21), `ledger/halden-trail.jsonl` |
| No stage in the ledger used a model, so stage cost was $0 | `ledger/halden-trail.jsonl` |

## Known gaps

1. **No coding agents.** The app logic (`policy.py`) was written before the run from the client brief. The
   harness does not generate code, and no stage is routed to a coding harness or model.
2. **No product repositories.** The harness did not create a repository, issues or commits for Halden Trail,
   so `RELEASES.md` names no commits.
3. **No mold file, no marked defaults.** The rules are in code, not in a versioned mold, and choices made where
   nobody answered are not marked as defaults.
4. **Checks are not held out.** `test_policy.py` sits next to the code and was written by the same author.
   There is no separate examiner, no gate that blocks a release, and no planted-bug test of the checks.
5. **No blue-green release.** A change is a policy-version switch inside one process. It keeps serving, but
   there is no second app started and health-checked before traffic moves.
6. **The change order is recognised by keywords** ("45" and "150" in its text), not by reading the values.
   Another wording would leave the policy unchanged (the harness logs a warning).
7. **Out of stock was not handled.** In run 3, four tickets (TK-131, TK-115, TK-130, TK-135) failed because the
   world reports out of stock as an error and the harness raised before its refund fallback.
8. **Wrong reply on repeat tickets.** When nothing is left to refund, the customer is still told "$0.00 will be
   refunded" instead of "already handled".
9. **Consistency across the change.** A request re-sent after the change is decided under the new policy, so
   `again-TK-103` was offered $167.20 where `TK-103` had been offered $152.00.
10. **Model calls are not logged.** Tokens, cost and failures of the model call are not written to a file; the
    effect of the one routing change cannot be measured from files.
11. **One delivery missing from the log.** The Sim Hours debrief for run 3 counted 47 of 48 deliveries answered
    in time; the harness logged 47, so the 48th never reached it or was lost before logging.
12. **Larkspur Pantry has no result yet.** Attempts 1 to 3 never reached a build because of Sim Hours outages
    (`records/simhours/endpoint_runs.json`).

## Note to a client

What you can rely on today: the refund decisions follow your written policy in plain code that is checked
against your own examples; no refund is paid twice when requests, retries or approval events repeat; amounts
above your limit wait for a person; and a policy change goes live in seconds without stopping the desk. The
record of every delivery, and the version that served it, is in this repository.

What you would need before trusting it with a new desk: the rules captured in a mold you can read and confirm,
with every default marked for you to approve; checks written by someone other than the builder, kept out of
the builder's reach and run as a gate before each release; the out-of-stock and repeat-ticket fixes above; and
a log of every model call with its cost. Until then, treat it as a reliable engine for the Halden Trail policy,
not yet as a harness that builds a new desk by itself.
