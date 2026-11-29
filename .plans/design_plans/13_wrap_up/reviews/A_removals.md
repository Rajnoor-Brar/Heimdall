# Review A: removals and renames (rounds 03, 05, 10)

Rules: [README](README.md). This review runs the suites for all five.

## Rounds

- **03 scorched earth** (`03_scorched_earth`):
  - v2 removed, `run` → `configuration`;
  - no rename tables, probes, `migrate` or `records`;
  - three work dirs rewritten by `forge/rewrites/03/rewrite.py`.
- **05 CLI shape** (`05_cli_shape`):
  - one `--set`; `--plan` and `--yes` everywhere; `--keep`, `--plain`, `--json`;
  - AE and AER recognised;
  - `doctor` and `make` gone.
- **10 vocabulary** (`10_vocabulary`): `tag` → `mark`, in keys, the command, the file and the axis (`65c84b8`, `a88af08`).

## Riskiest claims, to prove or break

1. **An old key or command is refused, not taken silently,** and its refusal names the new form:
   - try each name the round's ledger retires: `[run]`, `plot_points`, `tag`, `--dry-run`, `--apply`, `score`, `deck`, `migrate`, `records`;
   - try them in an errand file and on the command line.
2. **Nothing still reads a removed name.** Grep the code and `framework/schema/` for each retired word, and compare what you find with what the ledger says is gone.
3. **`--plan` writes nothing** on every command that takes it:
   - run each under `strace -f -e trace=openat,rename,unlink` or against a read-only copy;
   - round 12 claims H2 for `run`; check the others.
4. **The work-dir rewrite scripts are idempotent,** and refuse a file they cannot read:
   - read `forge/rewrites/03/rewrite.py` (in the checkout's `forge/`);
   - run its dry run on a scratch copy of the fixture work dir, never a real one.
5. **`mark` keeps old records drawable:** a record written with `tag` still reads, as round 10's live doc claims (now in the stable pages).

## Extra sweeps

- Choices listed both in help and in code: the parser's `choices`, and each command's help text.
- Flags that mean the same thing.
