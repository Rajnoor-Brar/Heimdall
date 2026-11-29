# P6: the fixture's text, the rewrite, the live doc

## P6.1 I-91: the fixture speaks today's names · XS
- **Acceptance:**
  - in `tests/fixtures/work/`, the `Makefile`'s error text, the comments of the configs that say `hep run`, `hep ` or `setup.sh` (`grep -rln "hep run\|hep \|setup.sh" tests/fixtures/work`), and `modules/Decay/README.md` use today's words (`heimdall run`, `gjallarhorn.sh`) and `doc:` ids. That is comments and prose only, never a key or a value;
  - `test_docs.py`'s exemption of `tests/fixtures` (`"frozen, with I-91"`) is removed in the same commit (`invariants.md`: a fixture changes with the test that needs it).
- **Files:** those fixture files, `tests/runner/test_docs.py`.
- **Check:** `grep -rn "hep run\|setup.sh" tests/fixtures/work` prints nothing; the round's identity checks (a comment is not hashed, and the golden test proves it); `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_docs.py`.
- **Seam:** `test_identity_golden.py` passes with `git diff --stat tests/golden/` empty, which proves no edited line is hashed; and `test_docs.py` passes with the fixture exemption gone.
- **Blocked by:** P5.1.
- **Log:** done (ed06939). Beyond the plan's list: the citations test_docs found once the exemption went (old doc paths, `00/B…`, `04 §9`, `rework v2 schema`), a real work dir's name in three comments (now "a real study's v1 file"), and the v2 words of the configs' prose (`static`, `sweeps`, `event_count`, `--set`). Deviation: four `description` values lost a `(00/B27)`-style citation and say "fixed" for "static"; a description is prose and not hashed (golden unchanged, no test reads them). `tests/fixtures/work/modules/` stays exempt: an edit to a module source rebuilds a module program or a Rivet plugin, which needs the developer's word; its citations are left. The cards (`.cmnd`) are left but for decay.cmnd's comment line (golden unchanged).

## P6.2 The rewrite: `#:schema` lines · XS (⏸ only if the dry run finds a change)
As [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), with the script `forge/rewrites/06/rewrite.py`:
- **What it rewrites:** a first line `#:schema <path>/run.v3.schema.json`, in each work dir's `configs/**/*.toml` and in each Run's snapshot config, becomes `#:schema <path>/run.schema.json`. Nothing else.
- **Also listed, never rewritten:** an editor setting naming `run.v3.schema.json`, in each work dir's `.vscode/settings.json` or `.taplo.toml`. It is listed for the developer, unless `setup --refresh` writes that file, in which case the report says so and names the command.
- **Acceptance:** [the index's five steps](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), for the `#:schema` line only:
  - `forge/rewrites/06/report.txt` exists, listing each line to rewrite and each editor setting to leave;
  - if it lists a rewrite, the round stops at ⏸ with its path, and after the word come the backup and the write;
  - then, in each work dir, `grep -rln "run.v3.schema.json" configs/ records/*/*/*/config/` prints nothing, and `heimdall check` is clean.
- **Files:** none in git, as [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it) says: `$HEIMDALL/forge/rewrites/06/`, `$HEIMDALL/forge/backups/06/`, and after the word the work-dir files the report names.
- **Check:** `taskset -c 0-5 nice -n 10 python3 $HEIMDALL/forge/rewrites/06/rewrite.py --dry-run`, then, if non-empty, the word, the backup, the write and `--verify`; `heimdall check` in each work dir.
- **Seam:** [the index's rewrite seam](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), in `$HEIMDALL/forge/scratch/06/work`, seeded with:
  - one errand file whose first line is `#:schema ../../framework/schema/run.v3.schema.json`. The write changes that line only;
  - a `.taplo.toml` naming `run.v3.schema.json`. The report lists it to leave, and the write does not touch it.
- **Blocked by:** P6.1.
- **Log:** nothing to rewrite. Seam (`forge/scratch/06/`): a seeded `#:schema …run.v3.schema.json` line and a `.taplo.toml`; the dry run listed both (`forge/rewrites/06/seam-report.txt`), the write changed that line only and left `.taplo.toml`, `--verify` passed, a clean copy reported nothing. The work dirs: `report.txt` is 0 to rewrite and 0 settings in each of the three. `heimdall check` per work dir against the pre-round code (54b773c, a worktree): unchanged but `legacy/eic` of work dir 1 (Implementation_Issues.md), whose refusal now names the imported file (de6f5e2).

## P6.3 The live doc's last state, the suites · XS
- **Acceptance:** `docs/live/v3-model.md`:
  - **Now holds:** the model's names (the name table), one schema, one JSON schema;
  - **No longer holds:** each stable page naming `v3.toml`, `run.v3.schema.json`, "v3 is read as v2" or a v2 model name (`grep -rln "v3.toml\|run.v3.schema\|read as v2\|event_count\|sweeps" docs/stable/`);
  - **Decisions:** new V ids (the next free ones).

  The glossary rows for *configuration*, *chain*, *vary* and *fixed* are rewritten in the live doc for the crystallise. The fast and slow suites are green, each alone.
- **Files:** `docs/live/v3-model.md`, and the regenerated `docs/MAP.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`, then `-m slow`.
- **Seam:** `tests/runner/test_docs.py`, as [a live-doc step's seam](../00_Index.md#a-live-doc-steps-seam) names it.
- **Blocked by:** P6.2.
- **Log:** live doc at its last state (fb57b73): the names, one schema, the messages' helper, the glossary rows for the crystallise, V418–V420. Stable pages fixed in place (this session may): failures.md, runner.md, model.md. Suites: see the round's notes.
