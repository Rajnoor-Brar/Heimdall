---
id: live-ranking-broken
summary: A point whose integrity cost is past bad is broken, and leaves the marginals with gates on or off; its count stands beside the vetoed.
affects: ranking
issue: I-157
---

# Broken points leave the marginals (live)

## Now holds

- Under the thresholds cost, a point whose integrity category cost (the rms over its pages) is above 1, its value at the bad threshold, is **broken** (`ranking.is_broken`, `BROKEN`). It is in no marginal and no peer group's mean, with gates on or off. The leaderboard still ranks it.
- A marginal row counts its broken points beside its vetoed ones (`MarginalRow.broken`). The column reads `vetoed, broken` in `rank` and in the summary's marginal table. The strata note says `N vetoed, N broken`. A vetoed point that is also broken counts as vetoed.
- A headline with broken points out ends `; N broken point(s) left out (integrity past bad)`. The record's Marginals stage has the choice `broken` (lead "Broken points: out"), or "none counted" under another cost.
- On the B1 benchmark with defaults, jet_dr's indistinguishable values are dr04, dr16 and dr02, as with gates on. dr32 is no longer among them.

## No longer holds

- With gates off (the default), a broken point stays in its strata. Its noise, a unit of loss between strata, made dr32 on B1 read indistinguishable from the best (×0.84 ± 0.19) and made B3's broken PDF read the same.

## Decisions

- **V437** A point past bad in integrity leaves the marginals by default, counted as broken, and the headline and record say so. Gates stay opt-in: the leaderboard is right without them, and only the marginal's means needed protecting.

## Stable pages need

- `ranking` § Marginals: broken points are out, as the vetoed are; the `vetoed, broken` column; the headline's tail.
- `ranking` § The method record: the `broken` choice.
