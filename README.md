# Verified Delivery Harness

A delivery harness for Sim Hours (Factory contract v1, Relay transport). It takes a client's order, asks the
client's people questions, writes what they said into a versioned mold, builds and checks an app from it,
releases it, serves the app's live traffic (tickets, webhooks, a scheduled job, a change order) and records
every stage.

Two products went through it:

- **Halden Trail refund desk** (interim). The app is a policy engine written in code before the run
  (`policy.py`). Run 3 scored 84.
- **Larkspur Pantry box desk** (final). The full pipeline: discover, mold (builder model), product repository
  and commits under the harness's own identity, held-out checks (examiner model, different vendor), gate,
  release, change-over to a new version. Run 8 scored 92 (run 5: 89).

`CLAIMS.md` lists what the files here prove and what is not built or did not work.

## Start it

Windows PowerShell, Python 3.12:

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env        # relay key and OPENROUTER_API_KEY go in .env, never in the repository
python check_models.py        # one small call to each model first
python larkspur.py            # Larkspur box desk
python harness.py             # Halden Trail desk
```

Then in Sim Hours: My agents, Endpoints, Check health, Start run. The harness connects out to the relay, so it
needs no public address. Logs go to `logs/` (not committed); the copies the records are built from are in
`records/raw/`.

Tests and records:

```
python -m pytest -q test_policy.py test_pipeline.py   # 21 checks (output: records/tests/test_run.txt)
python tools/make_records.py                          # rebuilds deliveries/, ledger/, results/ from records/raw/
```

## Coding harnesses and models registered

There is no coding agent. Code generation is not part of this harness: the box desk app is
`larkspur_app.py`, written by hand, and each release is that code plus a config built from the mold. Two
models are used, both through OpenRouter, each for one stage:

| Stage | Model | Why this one |
| --- | --- | --- |
| plan (mold from the interviews) | `deepseek/deepseek-v4.1-flash-1214` (builder) | low cost per call; `check_models.py` confirms it answers before a run |
| check (examiner writes test cases from the mold) | `mistralai/mistral-5-flash` (examiner) | a different vendor from the builder, so the checks are not written by the model that wrote the mold |
| plan, retry | the examiner model | used only when the builder returns nothing (it did in runs 4 and 5; not in runs 7 and 8) |

Money, dates, cutoffs and approvals are never decided by a model. Spend is capped at $1 per run
(`RUN_BUDGET_USD`, `factory.chat`). Every model call is in `ledger/` with tokens, cost and time.

## Where each graded item is

| Item | File |
| --- | --- |
| Creating product repositories and issues under the harness's own identity | `factory.py` (`ProductRepo`); the repository it made: `records/product-repos/larkspur-box-desk.bundle` and its log `records/product-repos/larkspur-box-desk-log.txt` |
| Routing stages to models | `factory.py` (`BUILDER_MODEL`, `EXAMINER_MODEL`, `build_mold`, `write_checks`); `DESIGN.md`; cost and time per call and before/after each routing change in `RESULTS.md` (Routing), `results/routing.json` |
| Checks and the gate | `factory.py` (`write_checks`, `run_gate`); checks in `examiner/` (this repository, outside the product repository); results in `gate/`; run 8's checks replayed with the action mapping: 14/18 and 11/18 matched (`tools/replay_gate.py`, `RESULTS.md`) |
| Deploying, serving traffic, switching versions | `larkspur.py` (`build`, `change`, `_process`), `harness.py` (`Desk.deliver`, relay loop) |
| Discovery transcripts | `conversations/larkspur-run8-01a29019.jsonl` (best run), runs 7, 5 and 4 in the same folder, `conversations/halden-order-1.jsonl` |
| Molds | `molds/larkspur-box-desk/run8-01a29019/` (best run, v1 and v2, markdown and JSON); one folder per run |
| Ledger | `ledger/larkspur-box-desk.jsonl` (one line per stage and model call, with run id), `ledger/halden-trail.jsonl` |
| Deliveries | `deliveries/larkspur-run8.csv` (best run), one file per run, `deliveries/halden-trail-run3.csv` |
| Releases, results, claims | `RELEASES.md`, `RESULTS.md` (figures from `results/*.json`), `CLAIMS.md` |

## Files

| Path | What it is |
| --- | --- |
| `harness.py` | Front door (relay loop), world client with timeouts and backoff, delivery handling, Halden Trail desk |
| `factory.py` | Model calls with ledger and budget, product repository, mold, examiner checks, gate |
| `larkspur.py` | Larkspur pipeline: discover, practice probe, mold, implement, check, gate, release, change-over, approval poller |
| `larkspur_app.py` | The box desk app; copied into the product repository with its config on every release |
| `policy.py`, `test_policy.py` | Halden Trail returns policy and its 20 checks |
| `test_pipeline.py` | One order to change-over against a fake world and fake models |
| `check_models.py` | Checks the key and both models before a run |
| `scout.py`, `fake_world.py`, `smoke.py` | Early discovery scout and local smoke test |
| `tools/make_records.py` | Builds every figure in the records from `records/raw/` |
| `molds/` | Mold versions per run (markdown and JSON) |
| `examiner/` | The examiner's checks, kept outside the product repository |
| `gate/` | Gate results per release |
| `conversations/` | Every question asked in discovery and its answer |
| `deliveries/` | Each delivery served: request id, version, status, time, summary |
| `ledger/` | Each stage per product and run: model, tokens, cost, time, outcome, commit |
| `results/` | Figures per run, quoted in `RESULTS.md` |
| `records/` | Raw logs, Sim Hours run list, test output, product repository bundle |
| `DESIGN.md`, `RELEASES.md`, `RESULTS.md`, `CLAIMS.md` | Design, releases, figures, claims and gaps |

## Credit

Reused, not mine: the MCP Python SDK (`mcp`), `httpx`, `pytest`, Python's standard library, OpenRouter and the
two models named above. Factory contract v1 and the webhook behaviour follow the Sim Hours brief.

Mine, written for this challenge: every `.py` file in this repository and the documents.
