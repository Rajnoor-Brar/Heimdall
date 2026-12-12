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
- Log:

## P1.2 · ⏸ if a stamp differs (XS)

- Acceptance: every row is `match`, but LHAPDF (gate 8) and those whose recipe changed since their build for a reason
  `git log` names. Listed in `Implementation_Notes.md` with the commit and key.
- **Stop** if a row other than LHAPDF's is `differs`: report the table and wait (00_Plan.md's milestone). Such a package
  rebuilds on the lab PC whatever this round does.
- Log:
