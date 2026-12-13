# P7 · The suites; the report

Blocked by: P0–P6 · Size: —

## P7.1 · Fast, then slow (—)

- Acceptance: at the round's last commit, each alone (`pgrep -af pytest` empty first), under the stack and light:
  - `taskset -c 0-5 nice -n 10 python -m pytest -q -m 'not slow'` (about 22 min)
  - `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow` (about 50 min)
  Counts into `00_Plan.md`'s Progress. A failure is an `Implementation_Issues.md` entry with its output; nothing is
  deselected; if a run fails or is interrupted, nothing is restored.
- Log: 2026-12-13, each alone, light, under the stack. Fast at `91815a62`: 5103 passed, 9 failed, 7 skipped
  (`forge/scratch/round58/p7-fast.txt`, 24 min 47 s). Eight are known before the round (Implementation_Issues: rt2yd's
  page; the seven palette, drawing, plot and runs tests failing at `7d774422`). The ninth was this round's:
  `test_sizes::test_each_file_is_one_job`, P5b having taken `cli_parse.py` to 802 lines; fixed (`8bc2b1f1`,
  Implementation_Notes), and `test_sizes`, the CLI, site, image and docs tests rerun: 740 passed, 1 failed (rt2yd).
  Slow at `8bc2b1f1`: 173 passed, 0 failed (`p7-slow.txt`, 17 min 37 s).

## P7.2 · The report (XS)

- Acceptance: one report to the developer, with:
  - the commits; P1's table (matched, differs, why); P3.4's patch table;
  - what moves on the lab PC at its next build: LHAPDF, Pythia8, App_Pythia (gate 8); pdfsets (gate 9); MadGraph
    (its helper and patch now hashed); nothing else;
  - **the Mac's pin lines** (gate 11), to add to the Mac's `~/Himinbjorg/machine.toml` by hand:
    ```toml
    [packages.root]
    release = "6.42.00"
    [packages.fastjet]
    release = "3.5.3"
    [packages.yoda]
    release = "2.1.5"
    [packages.rivet]
    release = "4.1.5"
    [packages.madanalysis5]
    release = "1.11.3"
    ```
    and that the Mac's first build after them is `./install.sh --ask` (its `[install]` written), expected to find every
    package `built` but MadGraph (hashed helper), FastJet (two patches hashed), LHAPDF (its data folder, as on Linux);
  - what is the developer's: the Mac's rebuild and suites (I-82), the lab PC's LHAPDF rebuild (with I-209).
- Log: 2026-12-13, the report given to the developer in the session (commits, P1, P3.4, what moves, the Mac's pin
  lines, what is the developer's).
