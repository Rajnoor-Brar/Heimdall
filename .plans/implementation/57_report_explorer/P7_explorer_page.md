# P7 · The explorer page (E-8; D9, D16, R42 § Where they are used)

**P7.1 The page** (M).
- `statistics/<set>/explorer.html` (round 53's layout: beside the summary), the shell's `explorer` kind, written by the stats stage after the set's views, a drawing job of its own stamped by `costs.csv`, `explorer.json`, the views it shows as images and `DOCUMENT_CODE`.
- Its data embedded in `<script type="application/json">` (D16), escaped so no `</script>` can close it; the same JSON written beside it for scripts.
- Past `[web] explorer_max_kb` (2000, a key in `schema/documents.toml`) it embeds no costs and opens in recorded mode, saying why.
- Check: `pytest -q tests/runner/test_documents_html.py tests/runner/test_views_stage.py`.
- Blocked by: P6.2, P4.1.

**P7.2 Its views live** (M).
- Sliders per category and per observable (or per group) over the recorded weights; on change the page re-ranks (P6) and redraws, as SVG: `leaderboard` (bars stacked by category, ★ the leader), `parallel` (one line a point over the quantities' axes and the loss, brushable: a range on an axis keeps the points within), `duet` (each pair of quantities, a cell each stratum's best loss), each observable's board.
- The rest of the set's views as their recorded images, each marked "recorded".
- The page says when its order differs from the recorded one, and by how many places at the top 10.
- Python tests: the page's structure, ids, the embedded JSON parsing to the table, every link resolving. Node: the redraws' data (which points, which order, which cells) from a fixture, not their pixels.
- Check: `pytest -q tests/runner/test_documents_html.py tests/runner/test_documents_js.py`.
- Blocked by: P7.1.

**P7.3 The snippet and recorded mode** (S).
- `data-copy`: a `[stats.sets.<name>]` snippet holding the weights chosen (`category_weights`, the observables' `weights`), copied to the clipboard, which a stat set reads as it is (`heimdall check` on a fixture errand with it: clean).
- Recorded mode (U3): the sliders off, each view its recorded image, the reason said at the top.
- Check: `pytest -q tests/runner/test_documents_html.py tests/runner/test_documents_js.py tests/runner/test_config.py`.
- Blocked by: P7.2.

**P7.4 Milestone and live doc** (S). The copy's `explorer.html` for `all` and `antikt` under `forge/scratch/round57/study/`, its path in Progress for the developer to open. `docs/live/documents.md` § The explorer. **V602:** the explorer re-weighs categories and observables over the recorded category costs by the chain's own means, held to Python by a parity test; a chain it cannot follow is shown as recorded.
- Blocked by: P7.3.
