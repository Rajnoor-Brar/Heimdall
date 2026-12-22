# Round 67 · P3 · The stable docs

L8 a, by `docs/rules/work.md` § Crystallising. Your order for it is L8 a.

Each part: every drifted page of its folder read against the code it names; each claim kept only if the code bears it out; the live docs' claims merged into the page that owns them, rewritten, not appended; what was dropped, and why, in the log. Its check: `test_docs` (⧗ its place after the merge), and `heimdall docs --drift` lists no page of the folder.

| Part | Pages | Its live docs | Watch for |
|---|---|---|---|
| P3a start, examples | 9 | overhaul-cli | every command on the page run once in scratch |
| P3b guide: runs (watching, slurm, scale, failures, outputs, housekeeping, sites) | ⧗ about 12 | overhaul-app, -cli, -readers, -slurm, -old-runs | `parallelism`; the app; a page for it |
| P3c guide: errands, plots, statistics | ⧗ about 12 | overhaul, draw-default-totality | C11's clash text (I-289); `plots-sets` § Which are drawn |
| P3d internals | 25 | overhaul, -readers, -slurm | `run-queue` retired or rewritten to what G25's plan says; `provenance` § Costs (V707) |
| P3e tools | 14 | none | mostly paths; `tool-contract` is P3d's |
| P3f setup | 10 | recipes-layout, overhaul-slurm | the base's new packages (⧗ P12d); the image's venv (⧗ P14a) |

**P3g · The decisions, and the end (S).**
- V623 to V708, and round 66's, moved to their area files in `design/decisions/`. One superseded is dropped, naming what replaced it (V668 by P14a, V697 and V703 by round 66's P1).
- The live docs deleted but `live/README.md`; `CRYSTAL.toml`'s commit set; the generated pages and `MAP.md` made again.
- **Check:** `heimdall docs --drift` empty; `test_docs`; a search of `docs/stable` for the old tree's names (`framework/runner`, `launches/`, `cluster/`, `run.jsonl`, `parallelism`: 88 lines on 2026-12-22) finds only history in `design/decisions/`.

**Blocked by:** P0. ⧗ P12b's live pages, which say what each part takes.

**Log:**
