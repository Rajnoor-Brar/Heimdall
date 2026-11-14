# Implementation issues

Each finding left open: its output and what it blocks.

- **2026-11-15 · 1.2 · mpl draws no `errors = "band"`.** `curves.errors` is not an mpl key (`backend.toml` does not honour it). Beside the root backend it is allowed and ignored, so R1's `errband` figure (d02, `style.curves.errors = "band"`) is shaded in Paint and drawn with bars in mpl. Its PNGs were unchanged by 1.2 in both backends. This breaks the plan's "root and mpl agree on what is shaded" for that key alone; the envelope and the merge band agree. Nothing in this round is blocked by it: drawing `errors = "band"` in mpl is its own change.
