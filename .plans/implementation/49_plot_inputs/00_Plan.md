# Round 49: plot inputs, the chain's scopes, plotting's off switch, one-off plots

Stage 3 of [work](../../../docs/rules/work.md). Source: [design 23](../../design_plans/23_plot_inputs_scopes/00_Plan.md), approved 2026-12-07. Ordered built the same day ("Write implementation plan and implement right away"), with implementation autonomy for the session.

## The gate

Design 23's gate 1, answered 2026-12-07:
- items 1–8 and 11–12 as recommended;
- item 9: plot and stats stay on by default, and how to turn them off is documented;
- item 10: moot.

Assumptions that stand:
- two Rivets in one point run different analyses or options;
- nothing outside Heimdall reads a plot document's `yoda`;
- no identity or seed moves.

## Found while planning (read at `512ead6`)

- **F1. Readers of one file per point:**
  - `plot_data.yoda_of` (`plot_data.py:248`); `Member.yoda` (`:150`); `recorded()` from points.json's products (`:186-187`);
  - `drawable` (`:235-241`); `point_yodas` (`:268`);
  - `plotdoc._member` (`plotdoc.py:347-371`), `load` (`:771`), `_shard_members` (`:798`);
  - `measure.py:206`, `:364`; `plot_pages.py:83`, `169`, `249`, `258`, `765`;
  - `report.py:53`; `report_sources.py:146`, `162`; `report_place.py:415`.

  Every one of them reads `Member.yoda` or `yoda_of`. So making `yoda_of` and `Member.yoda` the assembled file covers them all, with no other change.
- **F2.** `hepfiles.yoda_text` already reads `.gz`, so one `.yoda.gz` product needs no copy, only being chosen.
- **F3.** A plot document copied away from its records already draws (`plotdoc._folders`: working files under `.cache/<A>/plots/elsewhere/<hash>/`; completeness from the document's own `complete`). `plot <folder> -o DIR` is therefore the document written into `DIR` with its files' paths made absolute, then drawn as a folder.
- **F4. pre and post:**
  - read by `config.py:488-489` (`inherited("pre")`, `inherited("post")`), and cited in `session_plan.py:165-167`;
  - the fixtures `Demo/jets.toml:99` and `Demo/inproc_jets.toml:102` use `post`;
  - so do `test_runs.py:270`, `:332`, `test_cluster.py:47` and `test_pause.py:247`;
  - and the docs `chains.md:95`, `scale.md:55`.
- **F5.** Overlay's ROOT reader (`overlay._rows`, `_scatter`, `_root_curves`) is reusable for one member's file. It moves to `hepfiles` with uproot imported lazily, as overlay does now.
- **F6.** The cluster's finish job follows the configuration's stages (`cluster.finish_stages`), so P3 needs no cluster code.
- **F7.** The round number: `47_slurm_watch` reuses number 47, after round 47 (fills) closed. This round takes 49, since 48 and 43 are named in the index. Said in the report.

## The execution map

| Phase | Builds | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P1](P1_inputs.md) | the assembled file; `plot_from`; `.yoda.gz`; `yodas` in documents; the duplicate refusal | `tests/runner/test_plot_inputs.py`; the plot tests named in P1 | — | M |
| [P2](P2_scopes.md) | `before`/`after` in the chain and on `[errand]`; `pre`/`post` retired | `tests/runner/test_chain_scopes.py`; `test_runs`, `test_cluster`, `test_pause`, `test_identity` | — | M |
| [P3](P3_off.md) | the off switch documented; the stages' notes; its tests | `tests/runner/test_plot_off.py`; `test_docs` | — | S |
| [P4](P4_one_offs.md) | `plot <folder> -o DIR`; ROOT members | `tests/runner/test_plot_inputs.py`'s P4 tests; `test_overlay` | P1 | M |
| P5 | the fast suite, then the slow suite; the report | both suites' counts in Progress | P1–P4 | S |

(P0, design 23's audit, is done in this plan's "Found while planning".)

## How a step is done

1. Edit in `~/Himinbjorg/forge/scratch/round49/ed`, at main's HEAD (`sync.sh`).
2. Write the test, and see it fail on today's code.
3. Build, then `mkdiff.sh` the patch.
4. `step.sh msg patch <tests>`: applied at main's HEAD in `round49/wt`, regenerated, tested, and committed through a temporary index only on a pass.
   - Light: `taskset -c 0-5 nice -n 10`, with the stack loaded.
   - One pytest at a time: `step.sh` waits for others.
5. Write the live doc in the step's commit:
   - `docs/live/plot-inputs.md` (P1, P4);
   - `docs/live/chain-scopes.md` (P2);
   - `docs/live/plot-off.md` (P3).

**Stop rule:** a check that fails outside the step's scope goes to `Implementation_Issues.md`, the step is marked `blocked`, and the round goes on. The golden identity file moving stops the step.

## Decision log

- 2026-12-07: written; the developer's order to implement given with it.

## Always / Never

- **Always:**
  - one path per point downstream of `yoda_of`;
  - an old document drawn unchanged, with its stamps unmoved;
  - pre and post planned exactly as before;
  - each live doc in its step's commit;
  - stage by path.
- **Never:**
  - change an identity, a seed or `tests/golden/identity_parts.json`;
  - change the default `stages`;
  - write a work dir;
  - push.

## Progress

- [x] Round written (2026-12-07).
- [x] P1 `666354a`: 1245 passed (16 files, alone). The first gate's stamps failures came from another session's overlapping pytest; it passed alone.
- [x] P2 `625e8b6`: 1397 passed, the golden identity file unchanged; the rewrite script dry-run, written and verified on a scratch copy only.
- [x] P3 `24c14e4`: 982 passed.
- [x] P4 `6392aef`: 938 passed. I49-1 (`test_plot`'s palette, from `f815a66`) found, out of scope.
- [x] P5, at `6392aef`:
  - **Fast suite:** 4791 passed, 10 failed, 6 skipped (25 min).
  - **Slow suite:** 170 passed (27 min).
  - **The round's two failures** were `test_complete` and `test_flags`: `plot -o` was not registered. Fixed in `81d224f`; their files now pass (65 passed).
  - **The other eight are not the round's:**
    - six palette tests and `test_plot_stage::test_the_runs_of_a_run_toml_draw_together` fail the same way at `512ead6`, before the round (I49-1, I49-2);
    - `test_plot_stage::test_the_runs_together_by_their_marks` failed only inside the full suite. It passes alone and in its file at HEAD (I49-3).
- **Waiting for review.**

## The ledger

Design 23:
- P0 → closed by "Found while planning";
- P1 → P1;
- P2 → P2 (its rewrite script: P2.3);
- P3 → P3;
- P4 → P4.
