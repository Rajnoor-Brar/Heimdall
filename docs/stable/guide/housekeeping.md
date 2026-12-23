---
id: housekeeping
summary: check, status, clean, reproduce, diff, archiving an assignment and reinstating it, and pinning which stack a study was made with
code: framework/core/cli/rec.py, framework/core/offices/configs.py, framework/utilities/archive/archive.py, framework/core/cli/lib.py, framework/utilities/reproduce/reproduce.py, framework/core/cli/commands.py
---

# Housekeeping

```bash
heimdall utils check                         # every config: validated, every point planned; runs nothing
heimdall utils ls Demo                       # every config and its configurations (* = what heimdall run runs)
heimdall status Demo/jets              # each point: complete, stale, failed (and why), stopped or to run
heimdall u-env stack status                 # each package's version
heimdall u-rec clean Demo/jets --plan        # what the runner made and no plan uses
heimdall u-rec reproduce records/…/<point>/provenance.json   # the point again, beside it, compared
heimdall u-lib list                  # the points library: its entries, who made and who links them
heimdall u-rec diff Demo/jets/01_a 02_b      # two Runs of one Errand: what differs
heimdall u-lib archive Demo --plan           # what would be packed into archives/, and removed
heimdall u-lib reinstate Demo-20261208-1400.tar.gz   # back into an empty work dir's Demo
```

- **`check`** exits 2 when any config is not well: use it before a long sweep, or as a pre-commit hook.
- **`clean`** never removes a result. It lists first and asks (`--yes` elsewhere), and refuses while a Run is live. A point's folder is its record, so a stray one goes only with `--records`. An older drawing's page folders (`plots/<set>/root/`, `mpl/`, `yoda/`, and the same under `compare/` and `statistics/<set>/figures/`) are listed as kept, read by nothing now: remove them by hand.
- **`archive A`** packs `records/<A>/` with its library, `results/<A>/`, `reports/<A>/` and a copy of `configs/<A>/` and `modules/<A>/` into `<work>/archives/<A>-<stamp>.tar.gz`, `MANIFEST.json` first (each file's size and sha256). The Runs' `logs/` go in with them (`--no-logs` leaves them out, but for `attempts.jsonl`); their keys and live state never do. It reads the archive back against its manifest, and only then, unless `--keep`, removes those folders but `configs/` and `modules/`: **what it left out is deleted with them**. It asks for the word `archive` (`--yes` elsewhere), and is refused while a job of the work dir runs or the disk is short.
- **`reinstate FILE`** unpacks into this work dir, or `--into`'s, whose `records/<A>/`, `results/<A>/` and `reports/<A>/` must hold nothing, each named when it does: an archive's report is never merged over one there. Every member is checked before a byte is written: an absolute path, `..`, a special file or a link leading out is refused. A `configs/<A>/` that differs is kept aside in `archives/<file>.configs/`, and said.
- **Which stack a study was made with:** `[file.meta] versions = { pythia8 = "8.317" }`. A different stack is a warning in `check` and `--plan`, never a refusal.
- **`reproduce`** stops and says what changed when the setup no longer matches the provenance.
- **A record of another format** is refused by the commands that read it ([provenance](../internals/provenance.md)): run it again.
- **`diff <A>/<E>/<R1> <R2>`** compares two Runs of one Errand from their records, read only: the errand file each ran with key by key (`old → new`), the configuration and `-D` overrides, any other snapshot file by hash with its changed lines, and for each point either has what each Run gave it (`configs/<point>/point.toml`: its values, the lines they wrote, the rest of each tool's parts, so a point that failed or never ran is compared too; `identity.json` when either Run lacks it). Equal points are counted, not listed; points only one Run has are named. `<R2>` may be the folder alone. Heimdall's own revision is not a difference. Runs of different Errands, or one Run with itself, are refused.
- **The library's locks** are file locks (`flock`). On a cluster file system that does not share them between nodes (Lustre with `localflock`, old NFS), two jobs may fill one library entry, or draw one Run, at once; a Slurm submission says so once when a configuration pools.
