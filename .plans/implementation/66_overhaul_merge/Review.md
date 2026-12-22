# Round 66 · Review (stage 4)

**2026-12-22, by a session that did not implement. Verdict: not closed.** The code at `overhaul` `6527e402` is read (the 20 commits after `7e094092`): one defect, three nits, all small. The round itself has not ended: P7d2, P7d3 and P13's round end are open, and the review's own suites have not run.

## Defects

- **R1 · A Run with only drawing left starts its workers with the wrong `HEIMDALL_CONFIGS` (`67b35e54`).** `Overseer.start` → `reconcile` → `_ready_all` starts the manifest thread (`overseer.py:697`) before `f00` starts its forkserver. The thread's `planned_run` holds `HEIMDALL_CONFIGS` at the Run's own `configs/`, so the forkserver, every worker and every stage process of that launch may inherit it.
  - **When:** no task of the Run is a chain's, so `reconcile` planned nothing and the plan is not cached. A new Run whose points are all in the library, for one. With a point, merge or post task the plan is cached first, and nothing leaks.
  - **Proof:** a stub errand with `library = true`, its second to fourth serials run with a `sitecustomize` that records the variable at each Python's start: 2 of 3 launches had the forkserver, `stage stats` and `stage plot` at `<Run>/configs`; the third did not (a race).
  - **Harm seen:** none. The products were right in all; a post tool that reads another errand is safe, as its task caches the plan. What `configs_root()` finds in such a stage is the Run's copy, not the work dir's.
  - **Closes when:** a test of such a launch sees the variable as the launch had it. The simplest fix: the forkserver started, or the plan cached, before the thread.

## Nits

- **R2 · `docs/live/overhaul-slurm.md`:** `paths.stays_home` is `home.stays_home`, and `CANNOT_START` is in `core/execution/submitter.py`, since `bc0a85b9`; "No longer holds" lists `[slurm] image`, which § Now holds accepts inside its image; "They run on `hpc` in round 66's last phase" is P7d2's to correct.
- **R3 · `framework/bin/run`:** any missing package is said to be the base's ("brings the base up to date"). One of the stack's (`yoda`, with no stack loaded) is not in the base, so the advice does not help. Read, not run.
- **R4 · `tests/LEDGER.toml:308` and `:412`** say `[slurm] image` is refused until round 66.

## Checked, and sound

- P0a1, P1d, P1e, P1g, P1h, P1i, P12d, P14a: each diff read whole. `bc0a85b9` moved code and changed none.
- `tests/reference/`, `tests/golden/` and the identity code are unchanged since `7e094092`; no test was skipped or marked to pass.
- **The rewrite keeps every file.** The trial copy against the untouched original, 33 Runs, each file by name and size: none missing.
- P1e's question, keys in an archive: `write_keys` makes them fresh each launch, so an archived one opens nothing. No issue.

## For round 67

- One Run is left by the rewrite until `--accept` names it: 1,134 points, whose errand's `Photon:ProcessType` value for one tag changed after they ran (0 then, 3 now). The developer's word is needed.
- One Run cannot be planned again (its card is not in its `config/`): rewritten, and said.

## Unproven

- Everything on a real Slurm, and an image that is not a stand-in: P7d2, P7d3.
- P12b's text beyond the three live docs read here (slurm, spares, old Runs), and the tests' own diffs beyond the greps above.

## Left before the close

1. R1 fixed with its test; R2–R4.
2. P12's slow suite (running at the time of writing), P7d2, P7d3, P13's round end.
3. This review's fast and slow suites at the final commit, each alone; the diff since `6527e402`; the verdict.
4. Then the close, and the merge on the developer's word.
