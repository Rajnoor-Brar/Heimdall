# P1 · The baseline: the lab PC's stamps against their recipes

Blocked by: P0 · Size: S

Every later phase is checked against this. It changes no code in `recipes/` and writes nothing outside
`forge/scratch/round58/`.

## P1.1 · Each stamp's recipe recovered and hashed (S)

- Acceptance: a script `forge/scratch/round58/baseline.py` (outside the package, never committed), which for each
  stamp `~/Himinbjorg/stack/.stamps/<name>-<release>` (not `*.libs`, `folders`, `cxx_std`, `python`, `pdfsets`):
  1. finds the newest commit whose `recipes/toolkits/standard.toml` gives `<name>` that release
     (`git log --format=%H -- recipes/toolkits/standard.toml`, each read by `git show <c>:…` and `tomllib`);
  2. builds the engine's context at HEAD with that recipe laid in, as the lab PC would (`base = "conda"`, Linux,
     its `machine.toml` and `recipes.toml` read, read only), and computes `digest(name, p, c)`;
  3. writes `forge/scratch/round58/baseline.tsv`: name, release, commit, stamp digest, computed digest, `match`/`differs`,
     and for `differs` the recipe keys that differ from HEAD's recipe at that release.
- Also: `--dry-run packages=@primary` and `packages=@lab` (Linux), and `--platform mac --dry-run packages=@primary`, each
  with `machine=forge/scratch/round58/root` (an empty scratch Himinbjorg), saved as `dryrun-<set>-before.sh`.
- Files: none committed.
- Seam: git history and the stamps, read only.
- Check: `python3 forge/scratch/round58/baseline.py && column -t forge/scratch/round58/baseline.tsv`
- Log: 2026-12-12 run. `baseline.tsv`: 26 stamps; **2 match** (onnxruntime, openloops: kinds whose digest takes no
  base hash), **24 differ** at HEAD's engine. Each stamp's own commit's engine could not be rerun for 9 (it dies on
  today's `machine.toml` tables); for the other 15 the commit found is HEAD (`05bf8656`: their release unchanged), so
  "then" is HEAD's digest. Removing the base's two not-installed libraries (`cfitsio`, `vdt`) from the base hash matches
  none. The stamps date from 2026-10-15 to 24; since then the base was re-solved (its `conda-meta/history` and `pixi`,
  2026-12-06) and the recipes and engine changed in many commits. The dry runs saved: `dryrun-{primary,lab,mac}-before.sh`
  (325, 305, 340 lines). `~/Himinbjorg` untouched (its mtimes compared).

## P1.2 · ⏸ if a stamp differs (XS)

- Acceptance: every row is `match`, but LHAPDF (gate 8) and those whose recipe changed since their build for a reason
  `git log` names. Listed in `Implementation_Notes.md` with the commit and key.
- **Stop** if a row other than LHAPDF's is `differs`: report the table and wait (00_Plan.md's milestone). Such a package
  rebuilds on the lab PC whatever this round does.
- Log: 2026-12-12 **⏸ stopped here**: 24 of 26 differ (above). Reported to the developer; Implementation_Issues has it.
