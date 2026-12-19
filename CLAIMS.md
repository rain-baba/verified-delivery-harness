# Claims

Each claim names the file that backs it. Figures come from `tools/make_records.py` (see `RESULTS.md`).

## What the files show

| Claim | Backed by |
| --- | --- |
| Larkspur run 5 scored 89 (high); run 4 scored 45; Halden run 3 scored 84 and was submitted as final | `records/simhours/endpoint_runs.json` |
| One Larkspur order ran discover, plan, implement, check, gate and release, then a change ran plan, implement, check, gate and change-live, each stage logged with model, tokens, cost, time and commit | `ledger/larkspur-box-desk.jsonl` |
| The builder and the examiner are different vendors (DeepSeek and Mistral), and the examiner sees only the mold | `ledger/larkspur-box-desk.jsonl`, `factory.py` (`write_checks`) |
| The mold names a source and quote for each of its 12 rules and lists its 7 defaults separately, each with a reason | `molds/larkspur-box-desk/run5-01a28f4f/MOLD-v1.md` |
| The harness created the product repository and committed as `segenet-harness`; each commit names its issue and run | `factory.py` (`ProductRepo`), `records/product-repos/` |
| Releases name their commit: 1.0.0 `2a186047`, 1.1.0 `ed2948c2` | `RELEASES.md`, `records/raw/releases.jsonl`, `ledger/larkspur-box-desk.jsonl` |
| The checks are kept outside the product repository | `examiner/`, `factory.py` (`CHECKS_DIR`), `test_pipeline.py` |
| The change went live without a restart: 150 deliveries served by 1.0.0, then 54 by 1.1.0, each recording its version | `deliveries/larkspur-run5.csv` |
| All 204 run 5 deliveries were answered within 120 s | `results/larkspur-run5.json` |
| Missing items were refunded at the item's price, spoiled items credited only with a photo, a €299.99 box refunded without approval, a follow-up merged, instruction-like text ignored | `deliveries/larkspur-run5.csv` |
| Model spend for run 5 was $0.011789 for 5 calls; no model runs per ticket | `results/larkspur-run5.json` |
| Money moves once: idempotency key per action and ticket, payment recorded before the reply, duplicate approval events ignored | `larkspur_app.py` (`pay`, `on_webhook`) |
| 21 tests pass: 20 for the Halden policy and one end-to-end pipeline test | `records/tests/test_run.txt` |
| Discovery in run 5 asked 36 questions and all 36 were answered; run 4 asked 28 | `conversations/larkspur-run5-01a28f4f.jsonl`, `conversations/larkspur-run4-01a28e7c.jsonl`, `ledger/larkspur-box-desk.jsonl` (stage `discover`) |

## Known gaps

1. **No coding agent.** The box desk code (`larkspur_app.py`) was written by hand. A release is that code plus
   a config built from the mold, committed by the harness. No stage generates code, so there is no
   plan, implement or evaluate routing to a coding harness.
2. **84% of run 5 deliveries failed.** 172 of 204 were deferred by error. 167 failed because hand-offs posted
   to `customer-care`, a channel this world does not have, and the error stopped the reply. Behind most of them,
   LR and LM box changes could not find the customer's subscription (334 failed lookups). Fixed in the code
   since run 5, but no run has tested the fix.
3. **The gate ran no checks in run 5.** The examiner's answer was cut at the 6,000-token cap both times and was
   not valid JSON. The gate then passed both versions with 0 checks. A gate that passes on zero checks should
   block instead; it does not.
4. **The builder model returned nothing for mold v1** in runs 4 and 5 (all 12,000 tokens used, no output). Run
   5 used the examiner's model as a fallback, so mold v1 was written by the same vendor that wrote the checks.
5. **The gate blocks only on money safety.** Wrong actions that move no money are recorded, not blocked.
6. **Blue-green inside one process.** The new version is a second app object, probed and then switched to, not
   a second deployed service with its own health check.
7. **No approvals were requested in run 5,** so the approval path (#accounts, the webhook, the 45 s poller) has
   no live evidence in this run. The €300.01 office ticket went to the failed hand-off path.
8. **Office orders are always handed to a person.** Tomás gave no rule in any run, so the default stands.
9. **Repeated discovery answers.** Several people answered unrelated filler ("At 09:00: ...") to specific
   questions. Those questions stayed unanswered, and their choices are defaults in the mold.
10. **Halden Trail had no mold, product repository, examiner or gate.** Those were built for Larkspur. The
    Halden gaps from the interim stand: out-of-stock errors, the "$0.00 will be refunded" reply on repeats,
    and model calls not logged.
## Note to a client

What you can rely on: every rule the desk follows is written in a mold you can read, with the person who said
it and their words, and every guess is listed separately for you to confirm. Money follows your rules in
plain code, never a model's judgement. No refund is paid twice when tickets, retries or approval events
repeat. Each release is a commit you can inspect, and a change goes live without stopping the desk.

What to fix before trusting it alone: in its best run most box changes failed, because the desk could not
find your customers' subscriptions and its hand-off to your team broke on an unknown channel. Both are fixed
but not yet proven in a run. The independent checks did not run at all, and the gate let both releases
through anyway. Until a run shows the checks running and the hand-offs working, treat it as a desk that
handles priced refunds and credits well and needs a person for everything else.
