# Implementation Notes

Each decision made off the plan: its date, step, why and where.

## 2026-11-30, P2.1: what P2.2 and P2.3 move in `tests/golden/identity_parts.json`

Read from the file, nothing run (at b71a39f). It has 193 entries (`<errand>|<configuration>|<point>`). **192 move, and 1 stays:** `Demo/whizard|single|point`, whose card has no inert line and whose argv no prepare path.

- **P2.2, inert lines: 185 entries.** Each has a `pythia` step whose card holds lines of `Init:`, `Next:`, `Print:` or `Stat:`. Its identity's card loses them; the written card keeps them. No other tool's card holds such a line.
  - The keys found: `Init:showChangedParticleData`, `Init:showChangedSettings`, `Init:showMultipartonInteractions`, `Next:numberShowEvent`, `Next:numberShowInfo`, `Next:numberShowProcess`, `Next:showScaleAndVertex` (154 entries each), `Next:numberCount` (31), `Print:quiet` (29). `Stat:` is in none.
  - By errand file and configuration (points):
    - `Decay/decay`: `costheta` (3); `cuts_grid` (12); `energy` (3); `masswindow` (4); `replicas` (3); `sets` (3); `single` (1), 29 in all.
    - `Demo/inproc_jets`: `energies` (4); `energy_pdf` (16); `mpi_grid` (6); `mpi_onoff` (2); `mpi` (3); `pdf` (4); `process` (2); `pthatmin` (4); `radius` (3); `replicas` (3); `single` (1), 48 in all.
    - `Demo/inproc_validation`: `default` (4); `mpi` (2); `ptref` (4); `single` (1), 11 in all.
    - `Demo/jets`: `delphes` (1); `energies` (4); `energy_pdf` (16); `inproc` (1); `mpi_grid` (6); `mpi_onoff` (2); `mpi` (3); `pdf` (4); `process` (2); `pthatmin` (4); `radius` (3); `replicas` (3); `single` (1), 50 in all.
    - `Demo/madgraph`: `single` (1), its Pythia shower.
    - `Demo/seed_sweep`: `default` (20); `spread` (20), 40 in all.
    - `Demo/validation`: `default` (4); `single` (1), 5 in all.
    - `Generators/generators`: `compare` (1), its Pythia point.
- **P2.3, a prepare path: 8 entries.** The golden test masks the scratch root, so the path reads `{scratch}/cache/<A>/<tool>/<hash>/…`; after P2.3 it is a token.
  - In the preparing step's own argv: `Demo/herwig|single|point` (herwig, 1 path), `Demo/sherpa|single|point`, `Demo/sherpa|pdf|MSTW08lo`, `Demo/sherpa|pdf|NNPDF23lo` (sherpa, 2 each: `RESULT_DIRECTORY`, `SHERPA_CPP_PATH`), `Demo/madgraph|single|point` (madgraph, 1; its card's `launch {prepared}/process` is a token already), `Generators/generators|compare|hw7` (herwig, 1), `Generators/generators|compare|sh3` (sherpa, 2).
  - **In another step's argv:** `Demo/herwig|export|point`, whose `probe` (an `exec` step) lists herwig's prepared `point.run`. `_portable_parts` is point-wide, and a prepare dir is a step's: as P2.3 is written ("the prepare step's `.cache/` path"), the probe's path would stay absolute, and I-135 would hold for that point. **The question this raises is asked with the yes** (below).
  - `Demo/madgraph|single|point` moves under both.
- **The grep check:** `grep -c` over the file counts lines, not entries, and the file is one entry a line: `Init:` 154, `Next:` 185, `Print:` 29, `Stat:` 0, `{scratch}/cache/` 8, `.cache/` 0 (masked), `{prepared}` 1 (madgraph's card). Every entry the counts reach is named above.
- **What it costs on disk:** every recorded point of these tools reruns when next asked for (round 04's plan: 4,749 of work dir 1's 5,810 hold display keys). Old Runs stay drawable (V158).
- **The developer's answers (2026-11-30):** yes, build P2. A prepare dir in another step's parts hashes as `{prepared:<tag>}` (the probe's, `{prepared:herwig}`), the step's own as `{prepared}`: no absolute cache path is left in an identity.

## 2026-11-30, P2.5: I-135 is done

`{prepared}` hashes as a token (P2.3, `57c93cf`), with the inert keys, in one identity change, and the golden file says so (P2.4, `a451c24`: no `{scratch}/cache` path is left in it). The close deletes I-135 from `.plans/Issues.md`. P2.5's acceptance names `cards.md`'s sidecar; there is no such page, and the card sidecar's keys are `tool-contract`'s, so the live doc names that page instead.

