# P2 `archive` and `reinstate`

`heimdall u-lib archive A` packs an assignment into one file in `<work>/archives/`, then clears its records and results. `heimdall u-lib reinstate FILE` unpacks such a file into this work dir or another. The spelling, the format and what goes in are gate 2 Q6–Q10.

## Context (read 2026-12-01)

- **An assignment's folders:** `records/<A>/` (`paths.records_root`, `paths.py:324`), `results/<A>/` (`:319`), `reports/<A>/` (`:339`), `configs/<A>/` and `modules/<A>/`. A built `build/<A>/` and `.cache/` (`:333`, rebuilt on demand) also hold A's files. The errand file's `assignment` names these folders ([errand file](../../../docs/stable/guide/errand-file.md)).
- **The library lives inside the assignment:** `records/<A>/library/<key16>/` and `results/<A>/library/<key16>/`, with its index `records/<A>/library/points.jsonl` (`library.py:5–9`). A Run's `points/<name>` is a **relative** symlink to its entry (`library.link_into`, `library.py:127`). The links stay inside `records/<A>/` and `results/<A>/`, so a tar of those two folders keeps them working wherever it is unpacked.
- **Paths in records are portable:** an identity writes known roots as placeholders (`{work}`, `{heimdall}`, `{stack}`, …; `paths.portable`, `paths.py:521`). A point unpacked into another work dir keeps its identity. Whether that work dir sees it **complete** depends on that work dir's tools hashing the same (its module programs, built in its own `build/<A>/`, and its stack). If they do not, `status` shows the point as stale, as for any changed tool.
- **A job going:** `house_status.runs_here(work_root)` (V182) is what `clean` and `library adopt` use to refuse or wait (`cli_house.py:130`, `:195`).
- **Python's `tarfile`** writes `.tar.gz` with no extra program. The stack's Python is 3.14, whose `tarfile` also writes `.tar.zst`.
- **The runs registry** (`<Himinbjorg>/runs/`) names Run folders. Once they are archived, `runs --again` of such an entry runs it afresh. This is not an error: the registry's history is left as it is.

## Design

**`archive A`**
1. Refused while a job of this work dir runs (`runs_here`), or when A has no `records/<A>/`.
2. **The plan:** each folder that goes in (gate 2 Q7), with its size, the archive's path `archives/<A>-<YYYYMMDD-HHMM>.tar.gz`, and the folders that will be cleared (Q8). `paths.check_free` is checked against the uncompressed size, as an upper bound. With `--plan`, it stops here. Otherwise it asks for the typed word `archive`, unless `--yes`.
3. **The pack:** a `.partial` file, renamed when complete. Its first member is `MANIFEST.json`: the assignment, the work dir's title, the Heimdall commit, the date, each folder taken, and each file's size and sha256. Symlinks are stored as symlinks. Members are paths relative to the work dir (`records/<A>/…`), so the archive unpacks into a work dir as it stands.
4. **The check:** the written file is read back, member by member, against the manifest (names, sizes, sha256). Any difference, and nothing is cleared: the archive is kept, said to be faulty, and the command fails.
5. **The clear** (not with `--keep`): the cleared folders are removed. `archives/` keeps the file. The command prints the archive's path and size, and the space freed.

**`reinstate FILE [--into WORKDIR]`**
1. FILE is a path, or an archive's name in this work dir's `archives/`. WORKDIR defaults to this work dir.
2. The manifest is read first. Refused when `records/<A>/` or `results/<A>/` in WORKDIR holds anything (Q9), or when a job of WORKDIR runs.
3. **Safe unpacking:** each member is checked before it is written. Refused for an absolute path, a `..` part, a symlink whose target leaves `records/<A>/` or `results/<A>/`, or a device file. With Python 3.14, this is `tarfile`'s `data` filter, with the library's link rule checked on top.
4. `configs/<A>/` and `modules/<A>/` are written where absent. Where present and different, the archive's copies go to `archives/<name>.configs/` and the command says so (Q9).
5. Afterwards: the sha256s are checked against the manifest; `library verify A` is run, and its lines are printed; and the command suggests `heimdall build` and then `heimdall status` when the module sources were written.

**`heimdall u-lib archives`** (an optional third command, if wanted): lists `archives/`, each file's assignment, date, size and whether it has been reinstated.

## Not yet specified

- `.cache/`'s layout: is A's part separable? To read at the round. If it is not separable, the clear leaves `.cache/` alone, and `clean` takes it later.
- Archiving a single Run (`A/E/R`) rather than a whole assignment. Recommended: not in this plan. A Run's library links reach entries that other Runs share, so a Run's archive would need the library's links resolved. That is a later plan, if wanted.

## Checks

- A scratch work dir with an assignment that has two Runs sharing three library entries, one point of a Run's own, `results/`, `reports/` and a `logs/` folder. Archive it, then check that `records/<A>/` and `results/<A>/` are gone, `configs/<A>/` is kept, and the archive holds no `logs/`.
- Reinstate it into a second scratch work dir. Every file's sha256 matches the original's, `points/<name>` links resolve, and `library verify` is clean.
- A truncated archive (its last 1 KB cut) fails the check, and nothing is cleared.
- A crafted archive with `../x`, an absolute path or an outward symlink is refused before anything is written.
- Reinstating into a work dir whose `records/<A>/` holds anything is refused, and nothing is written.
