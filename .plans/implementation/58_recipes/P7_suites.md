# P7 · The suites; the report

Blocked by: P0–P6 · Size: —

## P7.1 · Fast, then slow (—)

- Acceptance: at the round's last commit, each alone (`pgrep -af pytest` empty first), under the stack and light:
  - `taskset -c 0-5 nice -n 10 python -m pytest -q -m 'not slow'` (about 22 min)
  - `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow` (about 50 min)
  Counts into `00_Plan.md`'s Progress. A failure is an `Implementation_Issues.md` entry with its output; nothing is
  deselected; if a run fails or is interrupted, nothing is restored.
- Log:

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
- Log:
