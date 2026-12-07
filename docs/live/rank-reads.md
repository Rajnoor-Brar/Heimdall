---
id: live-rank-reads
summary: rank reads a set's tables as measured (round 50 P3): --within Q=V, a stratum's board at its places; --analysis ID, an analysis' tables; --by-page is --by-observable
affects: ranking, commands
issue: none
code: framework/runner/rankcmd.py, framework/runner/cli_parse.py, framework/runner/groups.py, framework/runner/complete.py
---

# rank reads a set's tables (live)

## Now holds

- **`rank <run> --within Q=V [Q=V …]`** (round 50 P3.1, R42 S-24): the set's leaderboard (`statistics/<set>/leaderboard.csv`) of the points holding every value given, each at its place in the set, never ranked again: `<run> · <set> · within pdf=NNPDF23lo: 5 of its 46 point(s), at their places in the set`, a row its order there, its set rank, its label, its loss and its worst observable. Pairs are words of their own or comma-separated. A quantity the set does not vary is refused naming its quantities; a value it never held, naming its values of that quantity (`its values of pdf: …`); a set measured without a leaderboard.csv, naming `heimdall u-res stats`. `--json` gives the rows as written.
- **`rank <run> --analysis ID`** (P3.1): that analysis' tables as the set holds them, `<id>.csv` then `<id>/**.csv`, a grid each headed by its path in the set's folder, numbers to 3 figures; `--json` the rows as written. An analysis the set lacks is refused naming those it holds (`stats.analyses.REGISTRY`'s order: a file `<id>.csv` or a folder `<id>/` of tables).
- **Both read over Runs together**: `rank <A>/<E> --within …` prints each (Run, set)'s block in turn, as `--sets` chooses the sets; neither ranks, so `--by`, `--baseline` and the other engine flags do not reach them.
- **`--by-observable OBS`** (P3.2) is the old `--by-page`: one observable's board and its marginals' headlines, by its whole name or its last part; its JSON's list is `observables`, each `{observable, board, marginals}` (`pages`, `page` before). `--by-page` is refused naming it (`groups.RETIRED`): `rank --by-page is gone (round 50): rank --by-observable OBS prints one observable's board`.

## No longer holds

- `rank --by-page PAGE` and `rankcmd.by_page_of`, `_by_page`; their JSON's `pages` list.

## Stable pages need

- `ranking`: `--within` and `--analysis` beside the leaderboard's flags; `--by-observable` for `--by-page`.
- `commands`: generated.
