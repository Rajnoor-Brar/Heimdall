# P2: one form

Verified when:
- an errand file that is not v3 is refused;
- `[file] schema` is an unknown key;
- v3's `[errand] run` is `configuration`;
- the work dirs say so (P2.4).

## P2.1 A file that is not v3 is refused · S
- **Acceptance:**
  - `config.py:538`'s branch becomes the only path. A file `v3.is_v3` calls not v3 raises `HeimdallError("not an errand file of this Heimdall: it has no [file], [cfgs] or [errand] chain", where=<path>, hint="docs: errand-file")`, unless the file has no `[errand]` at all (an imported shared file, which `config.py` reads as today);
  - `v3.is_v3` becomes `has_v3_tables(raw)`, with no `schema == 2` branch;
  - `V2_TABLES` (`v3.py:39`) and the code that refuses a v2 table in a v3 file go: `[config]`, `[static]` and `[prelim]` are now unknown tables.
- **Files:** `framework/runner/v3.py`, `framework/runner/config.py` (`:530-550`, `parse`), `tests/runner/test_v3.py` (`test_a_v2_file_stays_v2`, `:212`, becomes the refusal test below), new tests in `tests/runner/test_v3.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_v3.py tests/runner/test_config.py tests/runner/test_identity_golden.py`.
- **Seam:** `config.load` on a scratch file:
  - the old `V2` text in `test_v3.py` is refused with the message above;
  - `[file]\n[errand]\n…` with `[static]` is refused as an unknown table, `did_you_mean` empty.
- **Blocked by:** P1.2.
- **Log:**
  - 2026-11-27: `v3.has_v3_tables` (was `is_v3`, its `schema == 2` branch gone); `config._form` refuses a file with an `[errand]` and none of v3's tables, as the plan words it; a file with no `[errand]` is read as before. `V2_TABLES` and its refusal are gone. Failure first: `DID NOT RAISE`. Tests: `test_a_v2_file_stays_v2` is `test_a_file_that_is_not_v3_is_refused`; `test_the_v3_file_is_the_v2_file` and `test_every_fixture_config_is_its_v2_text_in_v3` are deleted (v2 cannot load; N1), and so are the v2 halves of the editor-schema, set-serial, numbered-folder and serial-auto-mode tests (the last's "needs a v3 file" branch is P2.2's). Deviation: `[static]`'s hint is `did you mean 'stats'?`, a closeness guess, not a rename; the test asserts no v2 word and no `fixed` (Implementation_Notes). Check: 60 passed, 1 skipped; with test_docs 657. Commit `3bf4995`. **N1's deletion of `tests/reference/v2_configs/` was refused by the session's permission check:** no test reads it now; it waits for the developer (Implementation_Issues).

## P2.2 `[file] schema` and `errand.form` gone · S
- **Acceptance:**
  - `schema` is not a key of `[file]`: it is gone from `schema/v3.toml` (`[file.own.schema]`), from `schema.py:332` and from the generated `run.v3.schema.json`;
  - `v3.translate` no longer reads it (`v3.py:337-339`);
  - `Errand.form` and every `form == 3` / `form != 3` branch are gone, the v3 branch kept: `cli.py:561`, `:839`, `:1047`, `:1750`, `:3750` and `config.py:1296`, `:1330`, `:1370`;
  - an `own_names` that was `v3.is_v3(given)` is `True`.
- **Files:** `framework/schema/v3.toml`, `framework/runner/schema.py`, `framework/runner/v3.py`, `framework/runner/config.py`, `framework/runner/cli.py`, `framework/schema/run.v3.schema.json` (regenerated), `tests/runner/test_v3.py`.
- **Check:** `grep -rn "\.form\b" framework/runner/*.py | grep -v "mapping.form\|m.form"` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_v3.py tests/runner/test_plan.py tests/runner/test_docs.py tests/runner/test_identity_golden.py`.
- **Seam:** `config.load` of a file with `[file]\nschema = 3` refused naming `[file].schema` as unknown.
- **Blocked by:** P2.1.
- **Log:**
  - 2026-11-27: `[file.own.schema]` gone from `schema/v3.toml`, `schema.py` (`"file": _object("config")`, `v3_entries` takes `own` when there is one) and the regenerated `run.v3.schema.json`, `docs/reference/keys.md` and `settings/errand.md`; `translate` copies `[file]` as it is. `Errand.form` and every form branch are gone (`config.py`: `_serial`, `_marks`, `parse`, `load`, `heimdall_table`, `_own_prelim` deleted; `cli.py`: `overwrites`, `print_plan`, the tag origin, show-config, reproduce's sets). Deviation: about 90 tests wrote v2 files from `raw()`; they write v3 through `helpers.file_text` (Implementation_Notes), and the v2-only tests are deleted. Found and fixed: `_v3` named in the preset refusal and `only`'s hint; `only` refused under v2's path. `_own_folders`' compare check is dead and gone. Check: the `.form` grep prints nothing; test_v3, test_plan, test_docs, test_identity_golden pass; the fast suite 2864 passed, 11 skipped. Seam: `test_file_has_no_schema_key`. Commit `5e1d0c7`.

## P2.3 `[errand] run` is `configuration` (G4) · S
- **Acceptance:**
  - in `schema/v3.toml` the `[errand]` key is `configuration`: the line `configuration = "run"` (`:29`) goes, `[errand.words] run` (`:44`) is renamed `configuration`, and `translate` reads `configuration`;
  - a `--set errand.configuration=pdf` works, and `errand.run=` is unknown;
  - every message, hint and help text that says `[errand] run` or `errand.run` says `configuration` (`grep -rn "errand\] run\|errand\.run\b" framework/` to find them);
  - the fixture files that set it are changed in the same commit as the test that reads them: `grep -ln "^run *=" tests/fixtures/work/configs -r`;
  - the identity golden test passes, unchanged.
- **Files:** `framework/schema/v3.toml`, `framework/runner/v3.py`, `framework/runner/config.py`, `framework/runner/cli.py` (the `configuration` positional's help, `:62`, and `run_title`'s texts), the fixture configs found by the grep, `tests/runner/test_v3.py`, `framework/runner/configure.py` if it writes the key (`grep -n '"run"' framework/runner/configure.py`), the starter file `setup --example` writes (`grep -rn "^run *=" framework/`).
- **Check:** `grep -rn "^run *=" tests/fixtures framework` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_v3.py tests/runner/test_identity_golden.py tests/runner/test_docs.py`.
- **Seam:** `config.load` of `[errand]\nconfiguration = "pdf"` gives configuration `pdf`; `[errand]\nrun = "pdf"` is refused as unknown, `did_you_mean` empty (no rename table).
- **Blocked by:** P2.2.
- **Log:**
  - 2026-11-27: `configuration = "run"` gone from `[errand.renamed]`, the word is `configuration`; `v3._run` passes `configuration` through; `RUN_RENAMED`, `_V2_OF_RUN`, schema.py's `V3_HOMES` and editor names, and migrate's `RUN_V3` lose `run`; `parse`'s refusal says `[errand].configuration`. The 11 fixture configs, the starter `run.toml` and the test texts say `configuration =`; `helpers._ERRAND` keeps it. Regenerated: `run.v3.schema.json`, `keys.md`, `legacy.md`, `settings/errand.md`, `MAP.md`. Seam: `test_errand_configuration_names_the_one_run` (`run` refused as unknown, its hint before "known keys" names no `configuration`; `--set errand.configuration=pdf` works, `errand.run=` refused). Check: the `^run *=` grep prints nothing; test_v3, test_identity_golden pass; test_docs fails once, on the stable errand-file page's example (Implementation_Issues). The fast suite: that one failure, the rest passed.

## P2.4 The rewrite's second part · XS (⏸ only for a file P1's report did not list)
- **What it changes,** with a small text pass in the script's `--part2` mode (no converter):
  - a line `schema = …` inside `[file]` is deleted;
  - in `[errand]`, a key `run =` becomes `configuration =`;
  - in a `snapshot.toml`'s `sets` and a `provenance.json`'s `sets`, an override `errand.run=` becomes `errand.configuration=`;
  - each changed snapshot's digests are recomputed (sha256 of the new text, as `migrate.snapshot_text` does).
- **Acceptance:**
  - the dry run lists the files it would change. Each one P1's report listed under "P2.4 will also change" is written under the developer's word given at P1.2. Any other file stops the round at ⏸ with the new list;
  - the backup is `forge/backups/03/workdir-<n>-part2.tgz`;
  - `--verify` finds every identity equal to `before-<n>.json`, now with this round's code;
  - `heimdall check` is clean in each work dir.
- **Files:** none in git, as [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it) says: `$HEIMDALL/forge/rewrites/03/`, `$HEIMDALL/forge/backups/03/`, and after the word the work-dir files the report names. The backup is `workdir-<n>-part2.tgz`.
- **Check:** `taskset -c 0-5 nice -n 10 python3 $HEIMDALL/forge/rewrites/03/rewrite.py --part2 --dry-run`, then `--part2`, then `--verify`, then `heimdall check` in each work dir.
- **Seam:** [the index's rewrite seam](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), in `$HEIMDALL/forge/scratch/03/work`, seeded with:
  - a line `schema = 3` in one errand file's `[file]`;
  - an `[errand]` key `run = "<a configuration of the file>"` in another.

  The `--part2` dry run lists both, the write deletes the line and renames the key to `configuration`, and `--verify` passes with this round's code.
- **Blocked by:** P2.3.
- **Log:**
  - 2026-11-27: `--part2` built in `forge/rewrites/03/rewrite.py` (the P1 script kept as `rewrite.py.p1`): a line pass deletes `[file]`'s `schema` line and renames `[errand]`'s `run` to `configuration`, keeping the `=` column where the padding allows; `errand.run=` in a snapshot's or provenance's sets becomes `errand.configuration=`; each snapshot's digests are recomputed. The dry run builds `mirror2/<n>`, reads it strictly and compares it with P1's `before-<n>.json`; it writes `before2-<n>.json` (files, digests, the ones P1's report did not list) and `report2.txt`. The write blocks a work dir on any unlisted file, as well as on P1's two checks. Seam: in `forge/scratch/03/work`, seeded with `schema = 3` in one file's `[file]` and `run =` in another: the dry run lists both as not in P1's report, the write blocks (exit 1); with both listed, it writes them, the backup holds 2, and `--verify` reads 193, 0 differ. The copy was then deleted.
  - 2026-11-27, **⏸ reached, waiting for the developer.** The dry run over the three work dirs: every identity and table is equal (7698, 626; 55, 6; 3, 0). The files that change: 643, 8 and 2. Those P1's report did not list: 134, 2 and 1. Every one but one is a `snapshot.toml` whose only change is the digests of files in its own `config/` that the pass changes (checked for all 136: nothing else in it differs). The one is work dir 3's errand file that P1 could not read. Apart from the pause, work dir 1 has 23 files to change that are uncommitted in its git, and work dir 3 has 2. Work dir 2 has none. The list: `forge/scratch/03/p24-blocks.txt`. Nothing is written.
  - 2026-11-27, the developer's word ("Write them"): `--part2 --approved` (the pause and the uncommitted-file checks lifted; a file changed since the dry run still blocks) wrote 643, 8 and 2 files; the backups `forge/backups/03/workdir-<n>-part2.tgz` hold 643, 8, 2. `--verify`: 7698, 55, 3 identities read, 0 differ; 626, 6, 0 tables, 0 differ. `heimdall check`: work dir 1 fails as before P2.4 (the same files); work dir 2 exit 0; work dir 3 see P1.2's last entry. P2 done.
