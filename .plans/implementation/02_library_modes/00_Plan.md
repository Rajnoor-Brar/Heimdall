# Round 02: the library's four modes

Stage 3, for an agent that cannot ask. Written 2026-11-30 from the [config forms design plan](../../design_plans/14_config_forms/00_Plan.md), against `aa09b36`. It is the second of that plan's rounds 01–04. **Built only on the developer's order, after round 01's close.**

## The gate

These answers of the design plan apply:

- **Q2:** `"only"` is refused, and `"fill_only"` is today's `"only"` renamed.
- **Q3:** under `existing_only`, a point the library lacks is planned and never run. It is recorded as "not in the library", counted by `--plan` and `status`, and skipped by plots as a failed point is.

**Assumptions written for this round** (each from the code, below):

1. **"Present" has one definition.** A point is present when it is complete for its plan (`record.is_complete`: its own folder, or its link), or when its library entry's `.complete` holds its key (`library._complete_key`).
2. **An absent point is a plan with `absent = "not in the library"`.** `record.state_of` gives it the new state `absent`, and points.json writes that state with the cause.
3. **`existing_only` runs no `pre` stage.** Nothing is generated. The refusal "the pre stage is not complete, and the points need it" is not raised for it.
4. **Its `points` stage runs over the present points only**, which only links them (`execute.py:513-519`). Its `combine`, `post`, `plot` and `stats` stages run over what is present. `post` takes the present points as its upstream.
5. **Refused at plan time:**
   - `--rerun` with `existing_only`, which would generate;
   - an `existing_only` configuration with no point present, with the hint `library = true`.
6. **The old word:** `"only"` is an unknown choice, refused by the schema like any other (code.md: no rename table). The choices it lists name `"fill_only"`. No work dir uses `"only"` (counted 2026-11-29, read only), so this round runs no rewrite. P1.1 counts again first.

## Found while planning (at `aa09b36`)

- **The schema:** `framework/schema/run.toml [errand.library]` (`:140-146`), `choices = [true, false, "only"]`. `Configuration.library` is at `config_model.py:296`.
- **`== "only"` is compared in eight places:**
  - `configure.py:102`;
  - `stages.py:74`, `:227`, `:252`;
  - `session.py:232`, `:343`;
  - `session_plan.py:115`;
  - and `library.unlink_run`'s callers (`grep -rn "unlink_run" framework`).
- **The key and the planned points:** the library key is set per plan in `session_plan._planned_points` (`:85-96`). `Planned` (`:31-40`) holds `every` and `plans` (the points to run), and points.json is written from `every` (`record.points_manifest`, `record.py:526`).
- **States:** `record.state_of` (`record.py:283`) and `STATES` give a point's state. `house_status.status` (`:727`) counts them.
- **Plots and stats:** `plot_data.drawable` (`plot_data.py:230`) draws only complete members, and `measure.py:223` measures what is drawable. So absent points need nothing new there.
- **Tests that name `"only"`:** `tests/runner/test_library.py:150` onward, and `tests/integration/test_library_share.py:68`, `:107`.
- **I-130** asks where a `"only"` Run's `logs/` and `run.jsonl` live. This round renames the mode and leaves that question as it is. Its line is corrected at the close.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P1](P1_library_modes.md) | `fill_only` and `existing_only` | a four-point `existing_only` run over a two-point library links two, runs none, and draws two curves | none | M |

⏸ **No pause** is marked: the round runs to its end.

## How a step is done

As [round 01's](../01_runs_assignments/00_Plan.md#how-a-step-is-done), word for word: re-read the step's files, write the failing test, change the code, run the check, write the live doc in the same commit with the next free V id, change keys in `framework/schema/` and regenerate, make one commit a concern staged by path, and write the log line. One pytest at a time, light. **The round's end:** the fast suite from the root, then the slow suite alone, their counts in Progress, one report.

## The stop rule

As round 01's.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| an absent point | a plan in `every` and not in `plans`, state `absent` | the sweep's shape is kept for sets and marginals; a later `library = true` run fills exactly those |
| present | complete, or its entry's key complete | an `existing_only` Run's own complete folder counts: it exists |
| `pre` | not run | nothing is generated |

## Always / Never

As round 01's. Besides: **Never** write a library entry under `existing_only`. Its only writes are links and the Run's record.

## The ledger

| Source item | Home |
|---|---|
| design plan P3 (suggestion 1), Q2, Q3 and its open question on `post` | P1.1–P1.5 |
| I-130's word `"only"` | P1.1; its question stays I-130's |

## Progress

- 2026-11-30: written, not started.
- 2026-11-30: built, P1.1–P1.5 (deb94e6, and the slow test's manifest read fixed after). Targeted fast tests 1142 passed; the slow `existing_only` test passes. Work dir 1's one `"only"` rewritten on order (P1.1's log). The round's full suites, run at 01204a3 (round 03's P1 on top): fast 3229 passed, 3 skipped; slow 183 passed, 1 failed, I-202's `test_p_at_a_live_drawing_pauses_nothing_and_says_so` (open, older than this round). Closed but for the review.
