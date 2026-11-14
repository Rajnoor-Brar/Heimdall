---
id: live-library-default
summary: the points library is on by default; a point's folder of a Run's own stays its own, said once a run
affects: outputs, housekeeping, settings-errand
---

**Now holds:** `[errand] library` defaults to `true`: with nothing written, a new errand's generation points are pooled in `records/<A>/library/` and linked from its Run, and a point another errand of the Assignment made with the same identity is linked and not run again. `library = false` keeps every point in the Run's own folders; `"only"` keeps its meaning.

*A Run's own folders.* A point whose folder in its Run (`records/<A>/<E>/<R>/points/<name>`) is a folder of the Run's own holding anything, not a link, is the Run's own under `library = true` or `"only"`: it is planned with no library key, so it is run, skipped and drawn as it was, and nothing of it is moved, linked or rewritten (`library.own_folder`). A point with no folder, or an empty one, is pooled: its link is made. A link into the library is pooled as before. Once a run, and in `--plan`, when any point is the Run's own while the configuration pools: `library: N point(s) of this Run are its own, not pooled: heimdall library adopt <A>/<E>/<R> pools them`. `link_into` still refuses a folder of the Run's own that filled between the plan and the link.

**No longer holds:** a point is pooled only when its errand writes `library = true`; turning `library` on for a Run with points of its own is refused at its start (`… is a folder of this Run's own, and the point is to be pooled`).

**Decisions:**
- **V316** A point's own folder is decided at plan time, from its records folder (`points/<name>`), and keeps the point its Run's own until `heimdall library adopt` pools it; nothing is adopted automatically, and no library key changes.
- **V317** A pooled point whose entry holds only its lock (`.lock`) is `to run`, not `incomplete`: the lock of a pooled point is in its entry, so taking it begins nothing.
