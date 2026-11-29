# P5: the work-dir rewrite

As [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), with the script `forge/rewrites/08/rewrite.py`.

## P5.1 The rewrite · S (⏸ if the dry run finds a change)
- **What it rewrites,** in each work dir's `configs/**/*.toml`, its style files (`[plot].root_style`'s files), each Run's snapshot config and each `results/…/plot.toml`:
  - `[plot] logx`, `logy` and `logz`, and a figure's `logx` and `logy` → `[plot.style.axes] scale = { x = "log", … }`, or the figure's `style.axes.scale`. `true` is `"log"` and `false` is `"linear"`. A key equal to the analysis's own default is still written, so nothing changes silently;
  - a ROOT colour name or number (`kBlue+1`, `"kBlack"`, `4`) in a colour key → `#rrggbb`. It is resolved by PyROOT in the stack (`ROOT.gROOT.GetColor(ROOT.TColor.GetColor(name)).AsHexString()`, or `GetColor(n)` for a number) when `import ROOT` works. Otherwise the line is listed in the report as unresolved, and the write does not start until it is resolved by hand;
  - a ROOT marker number in `data.marker` or a quantity's styles → its name from `plot/markers.toml`. A number with no name is listed as unresolved.
- **Also listed:** a style key that P1.2 or P1.3 made meaningful for mpl and that was refused before, which cannot be in a work dir. A dry run that finds one has found a file mpl never drew: it is listed.
- **Acceptance:** [the index's five steps](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), for these keys:
  - `forge/rewrites/08/report.txt` exists;
  - an unresolved colour or marker line in it stops the write until the developer resolves it by hand;
  - after the word, the backup and the write. `--verify` finds each written file's identities equal, and each Run's `plot --plan` pages equal to the dry run's;
  - `heimdall check` is clean in each work dir.
- **Files:** none in git, as [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it) says: `$HEIMDALL/forge/rewrites/08/`, `$HEIMDALL/forge/backups/08/`, and after the word the work-dir files the report names.
- **Check:** `taskset -c 0-5 nice -n 10 python3 $HEIMDALL/forge/rewrites/08/rewrite.py --dry-run`, then, if non-empty, the word, the backup, the write and `--verify`; `heimdall check` in each work dir, and `heimdall plot <A>/<E>/<R> --plan` for one Run of each work dir (read-only).
- **Seam:** [the index's rewrite seam](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), in `$HEIMDALL/forge/scratch/08/work`, seeded with:
  - `logy = true` under one errand file's `[plot]`. The write gives `[plot.style.axes] scale = { y = "log" }`;
  - `colour = "kBlue+1"` in one quantity's styles. The write gives a `#rrggbb` from PyROOT, or the report lists it as unresolved when `import ROOT` fails;
  - `marker = 20` in its style's `data` table. The write gives `marker = "circle"`.
- **Blocked by:** P4.3.
- **Log:** 2026-11-25, nothing to rewrite. The script is `forge/rewrites/08/rewrite.py`: each change is made on the parsed TOML and on the text, and the text parsed again must equal it, or the line is unresolved and nothing is written (every work dir surveyed before any is written). The seam on `forge/scratch/08/work` (seeded in `Demo/validation.toml`, which plans without built plugins): the dry run listed exactly `plot.logy: True → style.axes.scale.y = "log"`, `quantities.energies.points[0].style.colour: kBlue+1 → #0000cc` (PyROOT) and `plot.style.data.marker: 20 → circle`; the write gave them (backup `forge/backups/08/workdir-1.tgz`); `--verify` passed (the file read as expected; 11 errand files' identities; the seeded one plans now, refused before by its old forms); `heimdall check Demo/validation` ok; again with no seed, an empty report. An unnamed marker (7) was listed unresolved and nothing written. The work dirs (3, `workdirs.toml`'s order): 0 files to rewrite in each. One unresolved line, not this round's: work dir 3's one configuration holds a merge conflict's markers and does not parse. A grep had shown the `colour` keys in work dir 1 are all a set's colour axis naming a tag, and `logy` only in comments. **Found:** `heimdall plot RUN --plan` is not read-only: a Run without a plot document gets one written (and its `report.toml`) before the plan. The dry run's recording of each Run's plan so wrote 21 documents and 21 recipes into work dir 1's `results/` (new files: 212 TOMLs before, 254 after, none overwritten). Left as they are, for the developer (Implementation_Issues).
