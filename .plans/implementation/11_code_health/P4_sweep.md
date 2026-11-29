# P4: the sweep, the live doc

## P4.1 The sweep again (7.3) · S
- **Acceptance:**
  - **The audit's sweep is run again,** as a throwaway script at `$HEIMDALL/forge/scratch/11/sweep.py`. For every module-level `def` and `class` in `framework/`, it counts the whole-word uses of the name in `framework/`, `tests/` and `gjallarhorn.sh`, beyond its own definition, and lists each name used only by its tests or not at all.
  - **String dispatch is read by hand** for each name listed:
    - `render.py` and `backend.py` functions are called by name;
    - tool plugins are loaded by path;
    - `cmd_*` is reached through `set_defaults(handler=)` (round 05).
  - **`vulture`**, if it is installed in the env (`python -m vulture --version`), is run too: `vulture framework/ --min-confidence 80`. It is not installed for this: a download is ask-first (`invariants.md`), and the sweep does not need it.
  - **Each name found unused** is deleted with its tests, one commit for each name or group, or kept with its reason in the log.
  - **The legacy markers are swept again:** `grep -rniE "legacy|retired|old name|\bv2\b|renamed|migrat|for now|until" framework/`. Each hit is read, and either deleted (a stale comment, or a branch nothing reaches) or kept with its reason in the log.
- **Files:** what the sweep finds.
- **Check:** the sweep's output and the grep's go in the log, each line settled. Then the fast suite.
- **Seam:** the sweep script, proven before it is trusted: run on a copy of `framework/` under `$HEIMDALL/forge/scratch/11/sweep/`, with `def zz_unused(): pass` added to the copy's `runner/paths.py`, it lists `zz_unused`.
- **Blocked by:** P3.1.
- **Log:**
  - 2026-11-29: `forge/scratch/11/sweep.py`. Seam: on a copy of framework/, tests/ and gjallarhorn.sh with `zz_unused` appended to `runner/paths.py`, it printed `unused framework/runner/paths.py:609 zz_unused`. `vulture` is not installed; not fetched.
  - The sweep on the tree (`9f98c16` and P3), ten lines, each settled:
    - `stages.run_combine`, `run_post`, `run_plot`, `run_stats`, `run_report` (unused or tests-only): kept, reached by name (`ADAPTERS = {stage: f"run_{stage}"}`); `run_points` and the rest are named only there too;
    - `config_check.check_ranking` (unused) and `check_stats` (tests-only): deleted. Nothing checks a [ranking] or [stats] table alone; `config.parse` walks the file and calls `ranking_rules` and `stats_rules`. `test_config.py`'s density test calls `stats_rules`, which raises all three of its cases; `schema-walk.md` names the three `check_*` left. The comment above `check_ranking` was `REPORT_ITEMS`' (stray since before the cuts): it is back above it;
    - `plotdoc.from_in` (unused, a Name level's `[from]`): deleted;
    - `jobqueue.place_last` (tests-only): deleted; `test_queue.py` calls `queued_fields(last_of(a))`, as `session_queue` does;
    - `measure.own_stats` (tests-only): deleted; `test_plot_stage.py` asserts `set(doc.stats) <= plot._preset_given(doc, "stats")`.
  - Unused imports (`forge/scratch/11/unused.py`, an `ast` walk; `dropimports.py` rebuilds the statement): 29 in 24 test files dropped. Kept: `statstable`'s `stats.table` names (re-exported on purpose, `noqa`, read by tests as `statstable.FORMAT`…), `session_queue`'s `import termios` (a probe for a terminal), and the fixtures imported for pytest (`trees`, `keeps_the_working_files`).
  - The markers (`grep -rniE "legacy|retired|old name|\bv2\b|renamed|migrat|for now|until" framework/`), each hit read:
    - `runner/__init__.py` "The v2 runner": "The runner" (no v1 is left);
    - `renamed` (an atomic write, a work dir renamed, a moved record, `/REF/` objects), `until` (loops and waits), bifrost's `retired` folder, `pdfset=v2` (an example label): their ordinary sense, kept;
    - `config_model.V2_TOOL_KEYS` and its use in `config._tools`: kept. A tool's table is open to its folder's options, so an old key would pass as one; it is refused as an unknown key, with no rename (`docs/rules/code.md`);
    - `quantities.py:276`'s hint "(v2: a target or key)", `run.toml`'s "`yoda` and `both` are retired" and "a v2 file's [plot] says `default`", `config_model.py:27` (V402, a retired table refused): kept, each tells a reader of an old file what the form is now;
    - `derived.refuse_in_by` "refused, for now": kept, a refusal of a form not designed (a marginal over a derived axis);
    - `labels.py:153` "migrating configs" (V79's history): kept;
    - **a contradiction, reported, not settled here:** `plot_style.chosen`'s docstring says a top-level `"default"` is `native` "in a v2 file" and that "a v3 file drops it", and `schema.NATIVE`'s comment says the same, but no reader tells a v2 file from a v3: `chosen` makes a top-level `"default"` native for every file. Either the v3 rule was never built or the docstring is stale; which is the developer's call.

## P4.2 The live doc's last state, the suites · XS
- **Acceptance:** `docs/live/code-health.md` holds, each section short:
  - **Now holds:**
    - the runner's modules after the cuts, one line each with its job and rank, grouped by the I-50 package each will join;
    - `identity.py` apart and frozen;
    - the "One job:" rule and `test_sizes.py`;
    - the rank check by dotted name;
    - the caches of P3.
  - **No longer holds:** a function's old module, for each moved name a stable page cites.
  - **Decisions:** one note for each decision of the plan's log that docs do not yet state, each with the next free V id (the index's [V id rule](../00_Index.md#the-v-id-rule)).
  - **Stable pages need:** each stable page naming a moved function by its old module:
    - `grep -rln "record\.identity_parts\|record\.seed_basis\|record\.seed_of\|plot\._pages\|plot\.files\|config\.check_\|report\.resolve\|report\.highlight" docs/stable/`;
    - plus every module P2 created, grepped by the names it took.

  The fast and slow suites are green, each run alone.
- **Files:** new `docs/live/code-health.md`, written in P2.1's commit and grown at each step, and its final state here.
- **Check:**
  - `(cd framework && python3 -m runner.docs)` writes no change, so `MAP.md` shows the overlay;
  - `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`;
  - then `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`, alone.
- **Seam:** `tests/runner/test_docs.py`, as [a live-doc step's seam](../00_Index.md#a-live-doc-steps-seam) names it.
- **Blocked by:** P4.1.
- **Log:**
  - 2026-11-29: `docs/live/code-health.md` (`e8d4f6b`): the families by I-50's package, `identity` apart, the one-job rule, the dotted rank check, the handler table, the caches; the moved names and the five deleted; V431 (no re-export; a patch where the name is looked up), V432 (a family is one row), V433 (a file read once is keyed by its text), the next free ids after V430. Stable pages need: none left naming an old module (`docnames.py` prints nothing), each re-pointed in its cut's commit.
  - `(cd framework && python3 -m runner.docs)`: `MAP.md` shows the overlay on `runner` and `identity`; run again, no change. `test_docs.py`: 621 passed.
  - The fast suite after P4.1: 3128 passed, 11 skipped.
  - The slow suite, alone, at `e8d4f6b`: 180 passed, 2 xfailed (31 min). Round 11 built: next, its review by another session (stage 4), then its close.
