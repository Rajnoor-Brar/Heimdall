# 02 · Functional spec

## 1 · Polarity, as the reader sees it

| Registry word | Shown in every header and in the reading key | Glyph (HTML, PDF) | ASCII (`--plain`) | Means |
|---|---|---|---|---|
| `lower` | Lower the Better · floor 0 | ↓0 | `[v0]` | the smaller the better, and it cannot go below 0 |
| `lower` (no floor) | Lower the Better · no floor | ↓ | `[v]` | the smaller the better, toward −∞ |
| `higher` | Higher the Better | ↑ | `[^]` | the larger the better |
| `one` | Target One | →1 | `[=1]` | closest to 1 |
| `zero` (new) | Target Zero | →0 | `[=0]` | closest to 0, either side |
| `descriptor` | Descriptor | ○ | `[o]` | shown, never scored |

A metric's column header holds the glyph. The first use on a page holds the words beside it, and the reading key lists all five.

**Scoring.** A Target Zero metric is scored on its absolute value: −0.9 and 0.9 cost the same. Its thresholds are on |value|. `pull_autocorr` becomes Target Zero, with its thresholds unchanged (0.35 good, 0.8 bad).

**What changes for an older Run.** `heimdall rank` and a report re-rank a stored `statistics.csv` with today's polarity (V282). A Run whose pages had a negative `pull_autocorr` gets a higher loss than before, and may move down the leaderboard. The metric's values in the CSV do not change.

## 2 · The trim's floor

```toml
[ranking]
trim     = 0.2      # as today
trim_min = 5        # new: fewer peer groups than this, and nothing is trimmed
```

- With 3 or 4 peer groups: the marginal's mean is the plain mean, and its "Made by" reads `not trimmed: 3 peer groups, fewer than trim_min = 5`.
- With 5 or more: as today.
- `trim_min = 0` restores today's rule (at least one trimmed from each end once there are 3).

## 3 · The key-metrics table

Under each quantity's marginal, in the summary (PDF and HTML), the report, and `heimdall rank --detail`:

| `pdf` | χ² significance ↓ | Poisson deviance ↓0 | pull autocorrelation →0 | … |
|---|---|---|---|---|
| NNPDF 2.3 | 3.1 | 4.2 | 0.21 | |
| MSHT 20 | 2.4 | 3.8 | 0.18 | |

- A row per value of the quantity; a column per default and shown metric.
- A cell is the median, over the value's points, of each point's own median over its pages.
- Cells are shaded by cost, as the leaderboard's "Metric values" are (V296).
- "Made by": `the median over this value's points of each point's median over its pages; a plain level, not matched against peers as the marginal above is`.

**Done when.** The fixture Run's summary shows the table under each marginal in all three renderers. `pull_autocorr = -0.9` and `0.9` cost the same. Three peer groups are not trimmed, and the record says so.
