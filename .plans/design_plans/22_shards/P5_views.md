# P5 · Views and migration

## The work

- **Plots, stats, reports and status read merged points** as points: `plot_points`, sets and figures address them by their names. Under `stack`, a legend's and a table's event count says "N events per component".
- **A shard's curve:** `<point>/<shard>` addresses one shard's product in a set or a figure, to see one seed's scatter. Today that takes a second configuration without `combine` (seed_sweep's `spread`).
- **`status` and `runs`** count shards within points (`12 points (48 shards): 30 shards done`).
- **Migration:**
  - an old Run's `<cfg>/<group>/` folders stay readable: the plot stage draws them as before, marked as an old combined group;
  - a rerun of such a Run makes merged points, its replica points coming from the library as shards;
  - `combine = ["replica"]` keeps its meaning;
  - `copies` from P1.
- **Docs:**
  - live docs for P1–P5 (V31 renamed, V35 replaced by merged points, the new decisions);
  - the errand-file page says `suffix`'s three forms for the count in a folder's name (gate item 12);
  - `guide/scale.md`'s replicas, merged; the Sherpa page's "several Sherpas for one curve".

## Checks

- The seed-sweep fixture drawn from merged points, its pages matching today's within rounding.
- An old Run with `<cfg>/<group>/` still drawn.
- `<point>/<shard>` curves drawn.
- `status`'s counts.
- `test_docs`.

Blocked by: P4.
