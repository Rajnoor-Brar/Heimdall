# Review C: plotting (rounds 08, 09)

Rules: [README](README.md). Cite review A's suite counts. Paint and mpl output is checked by drawing into scratch only.

## Rounds

- **08 mpl backend** (`08_mpl_backend`, built between round 01's P2 and P3):
  - mpl drawn from the page document and `base.toml`, with every key in both backends;
  - one colour grammar;
  - palettes as data (`framework/plot/palettes.toml`).
- **09 plot tree** (`09_plot_regroup`): `[plot]` as one tree by object, the look's keys at `base.toml`'s paths (`886b383`, `b9ace3b`, `b3f663a`, `1c3abf7`, `68b68f4`). 426 work-dir files rewritten by `forge/rewrites/09/rewrite.py`.

## Riskiest claims, to prove or break

1. **Every look key is drawn by both backends**, or refused for the one that lacks it.
   - Take each key of `base.toml`.
   - Draw a fixture page with it set in each backend.
   - Check that the output changed, or that the refusal names the backend.
2. **The tree's paths and the readers agree:** every path `base.toml` names is read by Paint's and mpl's style readers, and nothing reads a path it lacks.
3. **Round 09's rewrite** maps each old key to the path that draws the same.
   - On a scratch copy of the fixture work dir, rewrite with `forge/rewrites/09/rewrite.py`.
   - Draw before and after, and compare the pages: PNGs byte for byte where the backend is deterministic.
4. **One colour grammar:** every colour key takes the same forms, and refuses the same bad ones.
5. **Round 09's partial backup (I-182) came from a seam that overwrote a backup.** Check that the script now never shares a path with a real backup. This overlaps I-183.

## Extra sweeps

- Numbers both Paint and `stats/` compute (I-148).
- Duplicated drawing logic between `framework/plot/mpl/` and Paint's style reader.
