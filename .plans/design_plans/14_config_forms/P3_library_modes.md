# P3 · The library's four modes (suggestion 1)

## Wanted

`library = true | false | "fill_only" | "existing_only"`:

- `"fill_only"` is today's `"only"`: points go into the library, and the Run has no results.
- `"existing_only"` uses only the points the library holds and generates none.

## Context

- **Today:** `library: object = False` (`config_model.py:296`; the schema's default is `true`), with the values `true`, `false` and `"only"` ([errand.library](../../../docs/reference/settings/errand.md)).
- **`"only"` is read in seven places:**
  - `configure.py:102`, which writes no points.json;
  - `stages.py:74`, `:227` and `:252`;
  - `session.py:232` and `:343`, which drop the plot stage;
  - `session_plan.py:115`;
  - `library.py:138`, which unlinks at the end.
- **A point's library key is computed at plan time** (`session_plan.py:92-94`, `library.key`), so whether the library holds a point is known before anything runs.
- **Plots already draw only complete members** (`plot_data.drawable`, `plot_data.py:230`). A failed point is absent from the pages, so a point never run is too. Stats measure what is drawable (`measure.py:223`).
- **I-130** asks where an `"only"` Run's `logs/` and `run.jsonl` live. It closes with the rename.

## Decisions

**Q2, the old word:** `"only"` is refused, with the hint `"fill_only"`. The rewrite script turns it into `"fill_only"` in the work dirs, on order. None of today's work dirs uses it (counted, read only), so the rewrite is for safety.

**Q3, what `existing_only` does with a point the library lacks:**

| | Form | For | Against |
|---|---|---|---|
| A | **planned, never run** (recommended). In points.json with `"absent": "not in the library"`; `--plan` says "12 of 40 from the library; 28 not in it, not run"; `status` counts them | a later `library = true` run fills exactly those; the sweep's shape is kept for sets and marginals; nothing is silent | one new state in points.json |
| B | left out of the Run | nothing new | the Run's sweep shrinks silently; a later fill run is another Run's shape |

- **"In the library"** means a complete entry under the key, or the Run's own complete folder (`library.own_folder`).
- **Refused:** `--rerun` with `existing_only`, since it would generate. Also a Run where no point is present: nothing to draw, so refused at plan time with the hint `library = true`.
- **Stages:** `existing_only` runs no `pre` and no `points` (nothing is generated). It still runs `combine`, `post`, `plot` and `stats`.

## Not yet specified

- Does `post` run when some points are absent? Recommended: yes, over the present ones, as a post stage does after failed points. Probed at the phase.

## Check

`tests/runner/test_library*.py`, `test_stages*.py`. A new test: two points made into the library by one config, then a four-point config with `existing_only` links two, runs none, and draws two curves.
