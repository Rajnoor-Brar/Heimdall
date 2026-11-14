---
id: live-library-default
summary: the points library is on by default; a Run's own folders stay its own; --rerun --plan and heimdall cluster say what pooling changes
affects: outputs, housekeeping, settings-errand
---

**Now holds:** `[errand] library` defaults to `true`: with nothing written, a new errand's generation points are pooled in `records/<A>/library/` and linked from its Run, and a point another errand of the Assignment made with the same identity is linked and not run again. `library = false` keeps every point in the Run's own folders; `"only"` keeps its meaning.

*A Run's own folders.* A point whose folder in its Run (`records/<A>/<E>/<R>/points/<name>`) is a folder of the Run's own holding anything, not a link, is the Run's own under `library = true` or `"only"`: it is planned with no library key, so it is run, skipped and drawn as it was, and nothing of it is moved, linked or rewritten (`library.own_folder`). A point with no folder, or an empty one, is pooled: its link is made. A link into the library is pooled as before. Once a run, and in `--plan`, when any point is the Run's own while the configuration pools: `library: N point(s) of this Run are its own, not pooled: heimdall library adopt <A>/<E>/<R> pools them`. `link_into` still refuses a folder of the Run's own that filled between the plan and the link.

*What the user is told.* `heimdall run <A>/<E> --rerun --plan`, when a pooled point's entry is linked by other Runs too, lists them: `rerun pools: N library point(s) that other Runs link too, replaced for them as well:`, then a line an entry, `  <key16>  linked by <A>/<E2>/<R>, …`, from the library's index (`points.jsonl`); without `--rerun`, or when this Run alone links the entry, nothing. The run's start says the same, a point a line (`note: --rerun replaces the library point <name> for every Run that links it: …`). Nothing is refused. `heimdall cluster` (and `--dry-run`), when any configuration pools, says once: `library: points are pooled under a file lock (flock); on a cluster file system that does not share locks between nodes, two tasks may fill one entry (see the guide's housekeeping page)`.

*Points of one physics.* Two points of one Run (or of one sweep) whose inputs differ in name only have one key, so one entry: run at once, the second is skipped as running in another session, and in a sweep a later configuration's is from the library.

Three fixtures' keys (Herwig, MadGraph, Sherpa) hold an absolute cache path, so their entries never pool across checkouts or moved work dirs (I-135): this does not block the default, which pools within a work dir.

**No longer holds:** a point is pooled only when its errand writes `library = true`; turning `library` on for a Run with points of its own is refused at its start (`… is a folder of this Run's own, and the point is to be pooled`).

**Decisions:**
- **V316** A point's own folder is decided at plan time, from its records folder (`points/<name>`), and keeps the point its Run's own until `heimdall library adopt` pools it; nothing is adopted automatically, and no library key changes.
- **V317** A pooled point whose entry holds only its lock (`.lock`) is `to run`, not `incomplete`: the lock of a pooled point is in its entry, so taking it begins nothing.
- **V318** `library` defaults to `true` (no flag, no migration): a key is a point's identity, unchanged, so nothing reruns because of the flip, and no file of an existing Run is moved.
- **V319** The own-folder line is said once a run (before the library's links are made) and by `--plan`, and names `heimdall library adopt`; nothing is adopted for the user.
- **V320** `--rerun --plan` lists, from the index, the entries this rerun replaces for other Runs, an entry by its key's 16 digits; the run's start keeps its line a point.
- **V321** `heimdall cluster` says the flock caveat once, for a submission and a dry run, when any configuration pools; `--status` and `--cancel` do not.

**Stable pages need:** [outputs](../stable/guide/outputs.md): "The points library" opens "With `[errand] library = true`": it is the default now, and `false` keeps a Run's points its own; that a Run's own folders stay its own until `adopt`; and, where a Run's folder is said to copy anywhere and draw, that a pooled point is a relative link into the library, so a Run's folder is copied on its own by following the links, `cp -rL results/<A>/<E>/<R> /somewhere/`. [housekeeping](../stable/guide/housekeeping.md): that the library's lock is a file lock (`flock`), which a cluster file system that does not share locks between nodes (Lustre mounted with `localflock`, old NFS) holds on one node only, so two tasks may fill one entry. [identity](../stable/internals/identity.md) (`:35`): "unless the errand asks for the points library" — it asks unless it says `library = false`. [settings-errand](../reference/settings/errand.md) is generated.
