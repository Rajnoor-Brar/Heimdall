# 09 · Functional spec

## 1 · The default · closed 2.1

`[errand] library` defaults to `true`. With nothing written:
- a new errand's points are pooled in `records/<A>/library/` and linked from its Run;
- a point another errand of the Assignment made with the same identity is linked, and not run again;
- `library = false` turns it off, and `"only"` keeps its meaning.

## 2 · An existing Run · closed 1.1

| The point's folder in its Run | Under the new default |
|---|---|
| a link into the library | pooled, as today |
| absent, or an empty folder | pooled: the link is made |
| a folder holding anything | **the Run's own**: run, skipped and drawn as today |

Once a run, when any point is its own:
```
library: 12 point(s) of this Run are its own, not pooled: heimdall library adopt <A>/<E>/<R> pools them
```

## 3 · `--rerun` of a pooled point · closed 3.1 (the start's lines existed)

```
heimdall run <A>/<E> --rerun --plan
  …
  rerun pools: 3 library point(s) that other Runs link too, replaced for them as well:
    3f2a9c1e0b7d4a55  linked by <A>/<E2>/04_scan, <A>/<E3>/02_dr
```
The same lines come at the run's start. Nothing is refused.

## 4 · Copying a Run · closed 3.3 (the live doc's Stable pages need)

A pooled point in a Run is a relative link into the library. To copy a Run's folder on its own, follow the links:
```bash
cp -rL results/<A>/<E>/<R> /somewhere/
```
The guide's page on outputs says this where it says a Run's folder can be copied anywhere and drawn.

## 5 · On a cluster · closed 3.2

`heimdall cluster` with pooling on prints once:
```
library: points are pooled under a file lock (flock); on a cluster file system that does not share locks between nodes, two tasks may fill one entry (see the guide's housekeeping page)
```

## 6 · Merging libraries (parked)

Not built. The issue holds why: keys hold the Assignment's path and each tool's build, so only another work dir on this machine, with the same Assignment name and builds, could share entries.
