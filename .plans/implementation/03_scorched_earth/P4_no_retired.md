# P4: no retired forms

Verified when no refusal exists only to name a retired form's replacement, and no command probes for an old work-dir layout.

## P4.1 The hint-only refusals · S
- **Acceptance:** each of these is deleted, so its input meets the ordinary error for an unknown key, value, variable or placeholder:
  - `config.FIGURE_TABLES` (`:1723`) and its loop in `check_plot` (`:1964`): `[plot.overlay]` and `[plot.object]` are unknown tables of `[plot]`;
  - `config.RETIRED_BACKENDS` (`:1957`, `:1970`): `backend = "yoda"` is refused by the schema's `choices`;
  - `plotdoc.OLD_SOURCE` and `refuse_old_source` (`plotdoc.py:147-160`): `[source] project` is an unknown key;
  - `paths.RETIRED`, `check_retired` and `HEKIT_*` (`paths.py:53-66`), and the call in `_main` (`cli.py:4197`);
  - `tools.EXPORT` and its refusal (`tools.py:61`, `:724`);
  - the `{repo}` refusal (`tools.py:309`): `{repo}` is an unknown placeholder;
  - `[tool] formerly`: the key in `tools.py:44`'s allowed set, the lookup at `:268-271`, and every `formerly = …` in `framework/tools/*/tool.toml` (`grep -rn "^formerly" framework/tools`);
  - `config.py:1409-1411` (`[master]`) and `:1023`;
  - `house.py:250` (`explain score`): `score` is an unknown key for `explain`;
  - every remaining hint naming `heimdall migrate` (`grep -rn "heimdall migrate" framework/runner/*.py` outside `migrate.py`; 50 at `fc70439`). The TLatex check (`config.py:1700-1706`) keeps its message and loses only that hint.
- **Files:** `framework/runner/config.py`, `framework/runner/plotdoc.py`, `framework/runner/paths.py`, `framework/runner/tools.py`, `framework/runner/house.py`, `framework/runner/cli.py`, `framework/tools/*/tool.toml`, and the tests of each message (`grep -rln "RETIRED\|HEKIT\|formerly\|{repo}\|EXPORT\|yoda\|explain score" tests/runner/`).
- **Check:** `grep -rn "RETIRED\|check_retired\|HEKIT_\|formerly\|FIGURE_TABLES\|refuse_old_source\|EXPORT\b" framework/runner/ framework/tools/` prints nothing, and `grep -rn "heimdall migrate" framework/ --include='*.py' | grep -v runner/migrate.py` prints nothing. Then run the tests: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_config.py tests/runner/test_tool_path.py tests/runner/test_paths.py tests/runner/test_cards_tools.py tests/runner/test_house.py`.
- **Seam:** one parametrised test, `test_a_retired_form_is_an_ordinary_error`, with one input per deleted refusal. Each must give the error its kind gives (unknown key or table, a value not among the choices, an unknown placeholder), and no text naming a replacement.
- **Blocked by:** P3.3.
- **Log:**
  - 2026-11-27: deleted `FIGURE_TABLES` and its loop, `RETIRED_BACKENDS`, both `[master]` refusals, and with them `[errand.defaults]`, `[errand.<cfg>]` and `swept` (hint-only too, all after the schema's own check would refuse them); `plotdoc.OLD_SOURCE`/`refuse_old_source`, replaced by `check_source` (`SOURCE_KEYS`, with `level` an across document writes; the 133 documents in the three work dirs, read only, have no other key); `paths.RETIRED`/`OLD_NAMES`/`check_retired` and its import and call in `_main`, and conftest's use; `tools.EXPORT`, the `{repo}` refusal, `formerly` (tools.py and `exec/tool.toml`; no tool.toml is in any identity); `house.explain`'s score branch. Every `heimdall migrate` hint outside migrate.py and migrate's own commands in cli.py (P5.1's) is gone; the TLatex hint is `write '<latex>'`, the no-snapshot hint `run its errand file again: the Run it makes keeps one`. Seam: `test_a_retired_form_is_an_ordinary_error`, 8 cases in test_config (the ordinary "known keys" hint lists the new names, so the message line is checked for replacement words and the whole error for `migrate`). Tests of the deleted messages deleted or rewritten (test_paths, test_context, test_plot, test_plan, test_report, test_snapshot, test_config; test_migrate's export case, since migrate read `tools.EXPORT`). Stable pages: failures, ranking, layout, tool-contract, environment. Check: the first grep prints only migrate.py's and complete.py's `RETIRED` (P5.3's stubs); the second prints cli.py's migrate commands and start-up notes (P4.2, P5.1) and docs.py's v2-names section (P5.1). The plan's tests and the affected files: 563 then 133 passed; test_docs 597.

## P4.2 The start-up probes · XS
- **Acceptance:** `_main` (`cli.py:4196-4214`) keeps `_ask_keep(args)` and `expects_warning`. It loses:
  - `check_retired()` (deleted in P4.1);
  - `migrate.old_marker` (`hep.toml`);
  - the `output/` and `logs/` notes;
  - `migrate.old_plots`.

  A command in a work dir makes no `stat` call for an old layout.
- **Files:** `framework/runner/cli.py`, `tests/runner/test_layout.py` and `tests/runner/test_workdirs.py` (tests of those notes, `grep -rn "hep.toml\|migrate --layout" tests/runner/`).
- **Check:** `grep -n "old_marker\|old_plots\|output/ from\|logs/ from" framework/runner/cli.py` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_layout.py tests/runner/test_workdirs.py tests/runner/test_one_cli.py`.
- **Seam:** a scratch work dir with an `output/` folder. `heimdall ls` there prints no note to stderr (captured with `capsys`).
- **Blocked by:** P4.1.
- **Log:**
  - 2026-11-27: `_main` loses the `hep.toml` note, the `output/`, `logs/` and `plots/<backend>/` notes and its import of `migrate.old_marker`/`old_plots`; it keeps `_ask_keep` and `expects_warning`. Seam: `test_a_command_probes_no_old_layout` in test_workdirs (a work dir with `output/`, a non-empty `logs/` and a `hep.toml` above it; `heimdall ls` says no note). Check: the grep prints only `cmd_migrate`'s two uses (P5.1); test_layout, test_workdirs, test_one_cli 18 passed. No doc described the notes.
  - 2026-11-27, the fast suite after P4.2: 4 failed, 2788 passed, 11 skipped. Three were tests of deleted messages (test_layers' `[errand.defaults]` and `[master]`, test_ranking_settings' `explain score`), rewritten to the unknown key or deleted. The fourth found that `swept` in a configuration was exempt from the schema's check (`config.py:205`), so that the deleted refusal could name it: with the refusal gone it was silently ignored. The exemption is gone; `swept` is an unknown key (test_run_sweep). `Configuration.swept` is now always true: dead, left for round 06 (Implementation_Notes). test_run_sweep, test_layers, test_config: 87 passed.
