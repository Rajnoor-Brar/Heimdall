---
id: live-scales
summary: a colour scale's range, one rule for every scale: the values' least to greatest, floored by min_spread, centred, clipped to its kind, said when widened
affects: plots-style, plots-statistics
issue: none
code: framework/plot/scale.py, framework/plot/mpl/backend.py, framework/plot/figures/views.py, framework/runner/look.py, framework/runner/plot_style.py, framework/schema/look.toml, framework/stats/style.toml, framework/plot/style/base.toml
---

# A colour scale's range (live)

## Now holds

- **`plot/scale.py` `range_of(values, kind, min_spread, log, centre)`** → `Range(lo, hi, widened, said)` (round 44 P2.1, K11). The values' least to greatest; a shared scale passes the union of its panels' values.
  - **`min_spread`** floors the range: an absolute number (`0.5`) or a percentage of the larger end's magnitude, max(|lo|, |hi|) (`"1%"`); off: none, `false` or 0. A narrower range is widened to it, centred on the values' midpoint; a wider one is untouched.
  - **`kind`** is `loss`, `cost`, `correlation`, `share` or `value`. The range stays within the kind's bounds, shifted while it fits: a loss and a cost never below 0, a share within 0–1, a correlation within −1–1.
  - **A diverging scale** (a `centre`; a correlation's is 0) is symmetric about its centre, widened symmetrically.
  - **On a log scale** the floor is a percentage only, read as a factor (`"1%"`: hi/lo at least 1.01), centred on the geometric midpoint; an absolute one is refused.
  - **Values all equal** and no floor to part them: ±10 %; (−1, 1) about 0; ×/÷ 1.1 on a log scale.
  - **`said`**, the footer's line when widened: "colour scale widened to its least spread, 0.9815 = 1 % of 98.15; the values span 0.01".
- **Its keys** (P2.2), each of the looks' kind `spread` (`look.toml`; `look.py` checks it by `scale.spread_of`, naming the key):
  - **plot:** `[heat] min_spread` and `[curves] min_spread` in `base.toml` and its layers, default `false`: today's pages keep their bytes. `heimdall utils check` refuses a number in `heat.min_spread` where `axes.z.scale` is log (`plot_style.check_spreads`); a sweep's scale is log by its values (above 0, a factor 100 apart), so `curves.min_spread` is refused where it is drawn.
  - **stats:** `framework/stats/style.toml`'s `[scale] min_spread` (`false`) and `[scale.kind.<kind>] min_spread`: loss `"1%"`, cost `0.1`, share `0.05`, correlation and value `false`. `scale.least_of(look, kind)`: the kind's own, else (false) `[scale]`'s. Laid over by the house's `style.toml` `[stats]` tables, as every stats look.
  - A look, not a statistic: in a drawing's stamp, never the numbers stamp or the method record.
- **The three scales on it** (P2.3): a page's heat map (`backend._heatmap`, floored by `heat.min_spread`), a sweep's curves (`_sweep_scale`, by `curves.min_spread`) and the landscape (`landscape._norm`, no floor: it keeps its drawing until `duet` replaces it). Their bytes are unchanged but where every value is equal: a sweep's ±1 and the landscape's +1 are ±10 % now, a log heat map's single value ×/÷ 1.1. A plot page has no footer: a widened plot scale shows on its colour bar alone.
- **R42's worked table** (`test_scale.py`), the values 98.14 and 98.15:

  | `min_spread` | Range | They fall at |
  |---|---|---|
  | off | 98.14 – 98.15 | 0.00 and 1.00 |
  | `0.5` | 97.895 – 98.395 | 0.49 and 0.51 |
  | `"1%"` | 97.654 – 98.636 | 0.495 and 0.505 |

## Decisions

- **V557** (K11) One range rule for every colour scale, `scale.range_of`: a least spread per kind, the range centred on the values and the widening said. It supersedes the three rules' equal-values cases (a heat map's ±10 %, a sweep's ±1, the landscape's +1) with ±10 %. Gave up: each scale its own min → max.

## Stable pages need

- `plots-style`: `min_spread`, its forms, and the equal-values rule.
- `plots-statistics`: a view's colour scale and its footer line.
