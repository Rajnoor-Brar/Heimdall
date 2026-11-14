# Implementation issues

Each finding left open: its output and what it blocks.

- **2026-11-15 · 1.2 · mpl draws no `errors = "band"`.** `curves.errors` is not an mpl key (`backend.toml` does not honour it). Beside the root backend it is allowed and ignored, so R1's `errband` figure (d02, `style.curves.errors = "band"`) is shaded in Paint and drawn with bars in mpl. Its PNGs were unchanged by 1.2 in both backends. This breaks the plan's "root and mpl agree on what is shaded" for that key alone; the envelope and the merge band agree. Nothing in this round is blocked by it: drawing `errors = "band"` in mpl is its own change.

- **2026-11-15 · 1.2 · `make` holds App_Pythia and App_yd2rt out of date.** `make -n -d`: `Prerequisite 'src/App_Pythia.cc' is newer than target …/apps/App_Pythia.exe`, and so `src/Kit.hh`, `src/Status.hh`, `src/App_yd2rt.cc`. The binaries are from 2026-10-27; the sources were touched by `4f25f50` (2026-11-02), in comments only (`git show 4f25f50` changes no line that is not `//`). Any `make all` or `make test` would rebuild both, and every identity that ran them would rerun. This round builds Paint by its own target alone (`make -n src/Apps/Paint.exe` names only Paint). Whether to touch the binaries or rebuild is the developer's choice.
