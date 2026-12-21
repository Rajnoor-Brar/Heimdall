"""`heimdall u-res rank`: a Run's leaderboard, marginals and baselines, read from its statistics.csv with no page drawn.

The numbers are stats/ranking.py's; this module finds the tables, lays settings over what each was ranked with, and prints.
A Run's folder holds statistics/<set>/statistics.csv (and statistics.json: the `[ranking]` it was ranked with and each point's
values); `<A>/<E>` names every Run under it, and `<A>/<E>/across` the errand's own folder (its Runs together).
"""

from __future__ import annotations

import csv
import dataclasses
import json
import math
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

from core.errand import derived
from plots import plotdoc
from plots import statstable
from core.primitives.errors import HeimdallError
from core.primitives.paths import results_root


@dataclass
class Table:
    run: str                       # <A>/<E>/<R>, or <A>/<E> for an errand's own (across)
    serial: str
    set: str
    csv: Path


def parse_filter(text: str) -> object:
    """`--baseline`: `quantity=tag[,quantity=tag…]` a filter, anything else a point's name."""
    if "=" not in text:
        return text.strip()
    out = {}
    for part in text.split(","):
        key, _, value = part.partition("=")
        if not key.strip() or not value.strip():
            raise HeimdallError(f"--baseline: '{part}' is not quantity=tag", hint="--baseline generator=py8,pdf=NNPDF23lo, or a point's name")
        out[key.strip()] = value.strip()
    return out


def _serial(folder: Path) -> str:
    try:
        source = tomllib.loads((folder / plotdoc.FILE).read_text(encoding="utf-8")).get("source", {})
    except (OSError, tomllib.TOMLDecodeError):
        return ""
    return str(source.get("serial", "")) if source.get("serial") is not None else ""


def across_of(target: str) -> tuple[str, bool]:
    """A target and whether it names an errand's own statistics: `<A>/<E>/across` is `<A>/<E>`'s own folder."""
    name = target.rstrip("/")
    return (name[: -len("/across")], True) if name.endswith("/across") and name.count("/") >= 2 else (target, False)


def older_line(run: str, csv: Path, found: int) -> str:
    """The line a reader says of a table of an older format (V555), skipped."""
    return (f"statistics/{csv.parent.name}/ is format {found}, from before round 42: skipped "
            f"(heimdall u-res stats {run} removes it)")


def tables_of(target: str, sets: str | None, across: bool) -> list[Table]:
    """The statistics tables the target names: a Run's folder, `<A>/<E>`'s Runs (a folder of folders), or with `across` the
    errand's own; `sets` (comma-separated) those sets, else every set found."""
    wanted = {s.strip() for s in sets.split(",") if s.strip()} if sets else None
    name = target.rstrip("/") or target                      # an absolute path keeps its leading /
    base = Path(name) if name.startswith("/") else results_root() / name
    if not base.is_dir():
        raise HeimdallError(f"no results folder '{name}'", hint="a Run <A>/<E>/<R>, or <A>/<E> for each of its Runs")
    from stats import folders as stat_folders
    runs = sorted(p for p in base.iterdir() if (p / "statistics").is_dir())
    folders = [base] if across or not runs else runs         # an errand's own statistics are `<A>/<E>/across`'s; its Runs are the rest
    found = []
    for folder in folders:
        shown = str(folder.relative_to(results_root())) if folder.is_relative_to(results_root()) else str(folder)
        for set_, table in stat_folders.tables(folder / "statistics"):
            if wanted is not None and set_ not in wanted:
                continue
            if (old := statstable.format_of(table)) < statstable.FORMAT:   # V555: a plot set's, from before round 42
                print(older_line(shown, table, old), file=sys.stderr)
                continue
            if stat_folders.before(table):                                 # round 53: moved by the next stats
                print(stat_folders.before_line(shown, set_), file=sys.stderr)
                continue
            found.append(Table(shown, _serial(folder), set_, table))
    if not found:
        raise HeimdallError(f"no statistics in {name}" + (f" for {', '.join(sorted(wanted))}" if wanted else ""),
                            hint="heimdall u-res stats <run> measures them")
    return found


def flags_of(args) -> dict:
    """The command's flags that reach the engine, as `[ranking]` keys: `--by`, `--baseline`, `--trim`, `--head-to-head`,
    `--detail` (each the source "--<flag>" in the record)."""
    flags: dict = {}
    if getattr(args, "by", None):
        flags["by"] = [b.strip() for b in args.by.split(",") if b.strip()]
    if getattr(args, "baseline", None):
        flags["baseline"] = parse_filter(args.baseline)
    if getattr(args, "trim", None) is not None:
        flags["trim"] = args.trim
    if getattr(args, "head_to_head", None):
        flags["head_to_head"] = args.head_to_head
    if getattr(args, "detail", False):
        flags["detail"] = True
    return flags


def settings_for(table: Table, flags: dict | None = None):
    """The settings a table was ranked with, the command's `flags` over them, and its points' values."""
    from stats import ranking
    side = statstable.sidecar(table.csv) or {}
    values = dict(side.get("values") or {}) or statstable.point_values(table.csv.parent)   # a table from before the sidecar held them
    settings = ranking.settings_of(side.get("ranking"), flags, side.get("ranking_sources"))
    derived.refuse_in_by(settings.by, _plot_of(statstable.run_folder(table.csv.parent)), "--by" if (flags or {}).get("by") else None)
    return settings, values


def _plot_of(folder: Path) -> dict:
    """The [plot] of the plot document in `folder` ({} without one): what its derived axes are."""
    try:
        return tomllib.loads((folder / plotdoc.FILE).read_text(encoding="utf-8")).get("plot", {})
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def ranked(table: Table, flags: dict | None = None, rows: list | None = None):
    """(rows, settings, values, the ranking) of one table; `rows` replace its own (a Run's rows over the pages Runs share)."""
    from stats import ranking
    st, values = settings_for(table, flags)
    side = statstable.sidecar(table.csv) or {}
    rows = [r for r in (rows if rows is not None else statstable.read(table.csv)) if not str(r.get("object", "")).startswith("/overlay/")]
    return rows, st, values, ranking.rank(rows, st, side.get("page_weights"), values)


def _times(v: float) -> str:
    """A log ratio as the ratio itself."""
    return "–" if v != v or math.isinf(v) else f"×{math.exp(v):.2f}"


def _num(v: float, digits: int = 3) -> str:
    return "–" if v != v else "∞" if math.isinf(v) else f"{v:.{digits}g}"


def _grid(headers: list[str], rows: list[list[str]], left: int = 1) -> list[str]:
    widths = [max(len(h), *(len(r[i]) for r in rows)) if rows else len(h) for i, h in enumerate(headers)]
    line = lambda cells: "  ".join(c.ljust(w) if i < left else c.rjust(w) for i, (c, w) in enumerate(zip(cells, widths))).rstrip()  # noqa: E731
    return [line(headers), line(["-" * w for w in widths]), *(line(r) for r in rows)]


def plain_terminal() -> bool:
    """Whether stdout cannot print the Unicode glyphs (it is not UTF-8): the ASCII forms are printed then."""
    encoding = (getattr(sys.stdout, "encoding", None) or "").lower().replace("-", "").replace("_", "")
    return encoding != "utf8"


def observables(n: int, of: int) -> str:
    """The leaderboard's observables column (A8): n of N, a point short of them marked (E3)."""
    return f"{n} of {of}" + (" *" if 0 < n < of else "")


def leaderboard_of(result) -> list[dict]:
    """The ranking's points in its order: `rank` is None for a vetoed point and one with no loss."""
    from stats import metrics
    return [{"stratum": p.stratum, "rank": p.rank, "point": p.point, "loss": p.loss, "worst_page": p.worst_page,
             "worst": p.worst_loss, "vetoed": p.vetoed, "failed_pages": p.failed_pages, "gate_reason": p.gate_reason,
             "dominated": p.dominated, "pages": p.n_pages, "of_pages": p.of_pages,
             "values": {k: v if math.isfinite(v) else None for k, v in p.values.items()},     # NaN: no page had a number
             "categories": {metrics.CATEGORIES[k]: v for k, v in p.categories.items()},
             "shares": {metrics.CATEGORIES[k]: v for k, v in p.shares.items()}} for p in result.points]


def labels_of(rows: list[dict]) -> dict:
    """Each point's label (round 50 P1.4): its rows' `curve`, where a stat set writes the label; a point whose
    curve is its own name is left out."""
    return {r["point"]: r["curve"] for r in rows if r.get("point") and r.get("curve") and r["curve"] != r["point"]}


def report_of(table: Table, flags: dict | None = None) -> dict:
    """One table's leaderboard, marginals (when its points' values are known), baseline (when set) and head to head (when
    asked), each with its "Made by" from the record, and the record itself, as plain data."""
    from stats import ranking
    rows, st, values, result = ranked(table, flags)
    method = result.method
    out = {"run": table.run, "serial": table.serial, "set": table.set, "metrics": list(st.metrics), "flat": result.flat,
           "labels": labels_of(rows), "leaderboard": leaderboard_of(result), "notes": list(result.notes), "method": method.as_dict(),
           "made_by": {"leaderboard": method.made_by("leaderboard"), "values": method.made_by("values", list(st.metrics))},
           "detail": st.detail}
    if values:
        out["marginals"] = [{"quantity": m.quantity, "headline": m.headline, "strata": list(m.strata), "confounded": m.confounded,
                             "values": [dataclasses.asdict(r) for r in m.rows],
                             "made_by": method.made_by("marginal", quantity=m.quantity),
                             "key_metrics": {value: {n: v if math.isfinite(v) else None for n, v in cells.items()}
                                             for value, cells in ranking.key_metrics(result, values, m, list(st.metrics)).items()},
                             "key_metrics_made_by": method.made_by("key_metrics", list(st.metrics), m.quantity)}
                            for m in result.marginals]
        if result.baseline is not None:
            b = result.baseline
            out["baseline"] = {"filter": b.filter, "unmatched": [{"stratum": c, "point": p, "why": w} for c, p, w in b.unmatched],
                               "rows": [{"stratum": r.stratum, "point": r.point, "partner": r.partner, "loss": r.loss, "base": r.base,
                                         "delta": r.delta, "baseline": r.is_baseline, "objects": r.objects} for r in b.rows],
                               "made_by": method.made_by("baseline")}
    pages = ranking.matched_pages(rows, st.head_to_head)
    if pages:
        out["head_to_head"] = {"pages": [ranking.head_to_head(rows, page, st) for page in pages],
                               "made_by": method.made_by("head_to_head")}
    elif st.head_to_head:
        out["warning"] = f"--head-to-head: no page '{st.head_to_head}' in this table"
    if not values and (st.by or st.baseline):
        out["warning"] = "this table's points have no values (its statistics.json and plot.toml name none): no marginals or baseline"
    return out


def runs_of(tables: list[Table], flags: dict | None = None) -> list[dict]:
    """An errand's Runs, a row each: the Run's loss over the pages its Runs share (the objects every Run has), with its serial:
    the `[ranking].over_objects` mean of its passing points' losses, its best point and its worst page; a vetoed point is
    counted beside, never in the loss nor the best."""
    from stats import means
    by_set: dict = {}
    for t in tables:
        by_set.setdefault(t.set, []).append(t)
    out = []
    for set_, group in by_set.items():
        rows_of = {t.run: [r for r in statstable.read(t.csv) if not r.get("is_reference")] for t in group}
        shared = set.intersection(*({str(r["object"]).rsplit("/", 1)[-1] for r in rows} for rows in rows_of.values())) if rows_of else set()
        for t in group:
            keep = [r for r in statstable.read(t.csv) if str(r["object"]).rsplit("/", 1)[-1] in shared]
            _, st, _, result = ranked(t, flags, keep)
            good = [p for p in result.points if p.loss == p.loss and not p.vetoed]     # a vetoed point is counted beside
            best = min(good, key=lambda p: p.loss, default=None)
            worst = max(good, key=lambda p: p.worst_loss, default=None)
            out.append({"run": t.run, "serial": t.serial, "set": set_, "points": len(good), "pages": len(shared),
                        "vetoed": sum(1 for p in result.points if p.vetoed),
                        "loss": means.evaluate(st.over_objects, [p.loss for p in good]) if good else math.nan,
                        "best": best.point if best else "", "best_loss": best.loss if best else math.nan,
                        "worst_page": worst.worst_page if worst else ""})
    return out


def _made(lines: list[str]) -> list[str]:
    """A table's "Made by", under it."""
    return [f"  made by: {line}" for line in lines]


def method_lines(report: dict) -> list[str]:
    """`--method`: a table's whole record, stage by stage, and no table."""
    from stats import ranking
    head = f"{report['run']}" + (f" (run {report['serial']})" if report["serial"] else "") + f" · {report['set']}"
    out = [head]
    for stage in ranking.Method.STAGES:
        choices = report["method"].get(stage) or []         # a record before round 44 has no views
        if choices:
            out.append(f"{ranking.Method.TITLES[stage]}:")
            out += [f"  {ranking.Method.line(ranking.Choice(**c))}" for c in choices]
    return out + [""]


#: The summary's column words (ranking.BOARD_HEADERS, ranking.MARGINAL_HEADERS, ranking.SAME_AS_BEST), shortened where the
#: terminal's table would pass 80 characters; every other word is the summary's own.
SHORT = {"worst page (highest loss)": "worst page", "± standard error": "± SE", "× vs best value": "× vs best",
         "set aside each end": "set aside", "groups with no peer": "no peer", "same as best (within 2 SE)": "same as best",
         "best loss, untrimmed": "best"}


def _header(words_glyph: tuple, ascii: bool) -> str:
    from stats import metrics
    words, glyph = words_glyph
    if ascii:
        glyph = {form[0]: form[1] for form in metrics.FORMS.values()}.get(glyph, glyph)
    return f"{SHORT.get(words, words)} {glyph}".strip()


def lines_of(report: dict) -> list[str]:
    from stats import metrics, ranking
    ascii = plain_terminal()
    down = "[v]" if ascii else "↓"                    # a difference; a metric says its own (metrics.glyph)
    loss = _header(("loss", "↓0"), ascii)
    head = f"{report['run']}" + (f" (run {report['serial']})" if report["serial"] else "") + f" · {report['set']}"
    out = [head, f"metrics: {', '.join(report['metrics'])}", ""]
    board = report["leaderboard"]
    named = lambda p: report.get("labels", {}).get(p, p)                     # noqa: E731  a point by its label (round 50)
    categories = list(dict.fromkeys(k for s in board for k in s["categories"]))
    strata = len({s["stratum"] for s in board}) > 1
    short = any(0 < s["pages"] < s.get("of_pages", 0) for s in board)        # coverage any (A8): n of N, said where short
    headers = ["", "point", *(_header(h, ascii) for h in ranking.BOARD_HEADERS), *(_header((c, "↓0"), ascii) for c in categories),
               *(["observables"] if short else [])]
    body = [[(f"{s['rank']}." if s["rank"] else "–") + (f" {s['stratum']}" if strata else ""), named(s["point"]), _num(s["loss"]), s["worst_page"].rsplit("/", 1)[-1] or "–",
             _num(s["worst"]), *(_num(s["categories"].get(p, math.nan)) for p in categories),
             *([observables(s["pages"], s.get("of_pages", 0))] if short else [])] for s in board]
    out += ["Leaderboard:", *_grid(headers, body, 2)]
    out += [f"  vetoed: {named(s['point'])}: {s['gate_reason']}" for s in board if s["vetoed"]]
    out += _made(report["made_by"]["leaderboard"]) + [""]
    if report.get("detail"):
        names = [n for n in report["metrics"] if n in metrics.REGISTRY]
        rows = [[named(s["point"]), *(_num(s["values"].get(n, math.nan)) for n in names)] for s in board]
        out += ["Metric values:", *_grid(["point", *(f"{n} {metrics.glyph(metrics.REGISTRY[n], ascii)}" for n in names)], rows)]
        out += _made(report["made_by"]["values"]) + [""]
    for m in report.get("marginals", []):
        rows = [[v["value"], _times(v["effect"]) + ("*" if v["mark"] else ""), _num(v["effect_se"], 2),
                 "best" if v["same_as_best"] and v["vs_best"] == 0 else SHORT[ranking.SAME_AS_BEST] if v["same_as_best"]
                 else f"{_times(v['vs_best'])} ± {_num(v['vs_best_se'], 2)}", _times(v["level"]).lstrip("×"), _num(v["best"]), str(v["n"]), f"{v['g']} + {v['g']}",
                 f"{v['vetoed']}, {v['broken']}", str(v["unmatched"])] for v in m["values"]]
        out += [f"By {m['quantity']}: {m['headline']}",
                *_grid([m["quantity"], *(_header(h, ascii) for h in ranking.MARGINAL_HEADERS)], rows),
                *(f"  * {v['value']}: {v['mark']}" for v in m["values"] if v["mark"])]      # under it: a mark never widens it
        out += ([f"  {ranking.separated(m['strata'])}: {m['confounded']}"] if m["confounded"] else []) + _made(m["made_by"]) + [""]
        if report.get("detail") and m.get("key_metrics"):
            names = [n for n in report["metrics"] if n in metrics.REGISTRY]
            rows = [[value, *(_num(cells.get(n) if cells.get(n) is not None else math.nan) for n in names)]
                    for value, cells in m["key_metrics"].items()]
            out += [f"Key metrics by {m['quantity']}:",
                    *_grid([m["quantity"], *(f"{n} {metrics.glyph(metrics.REGISTRY[n], ascii)}" for n in names)], rows)]
            out += _made(m["key_metrics_made_by"]) + [""]
    if "baseline" in report:
        b = report["baseline"]
        given = ", ".join(f"{k} = {v}" for k, v in b["filter"].items())
        rows = [[named(r["point"]) + (" (baseline)" if r["baseline"] else ""), named(r["partner"]), _num(r["loss"]), _num(r["base"]), f"{r['delta']:+.3g}"]
                for r in b["rows"]]
        out += [f"Baseline {given} (negative: better):",
                *_grid(["point", "against", loss, _header(("baseline", "↓0"), ascii), f"Δloss {down}"], rows, 2)]
        out += [f"  unmatched: {named(u['point'])} ({u['why']})" for u in b["unmatched"]] + _made(b["made_by"]) + [""]
    if "head_to_head" in report:
        for match in report["head_to_head"]["pages"]:
            members = match["points"]
            diff = {(p["a"], p["b"]): p["loss"] for p in match["pairs"]}
            diff.update({(b_, a): -v for (a, b_), v in list(diff.items())})
            rows = [[named(a), *("–" if a == b_ else f"{diff[(a, b_)]:+.3g}" for b_ in members), _num(match["losses"][a])]
                    for a in members]
            out += [f"Head to head: {match['page']} (the row's loss less the column's):",
                    *_grid(["point", *map(named, members), loss], rows)]
        out += _made(report["head_to_head"]["made_by"]) + [""]
    if report.get("warning"):
        out += [report["warning"], ""]
    return out + [f"note: {n}" for n in report["notes"]]


#: What rank prints beyond the polarity glyphs, as a terminal that is not UTF-8 can print it.
ASCII_TEXT = str.maketrans({"·": "-", "–": "-", "—": "-", "×": "x", "±": "+/-", "≈": "~", "≥": ">=", "≤": "<=", "Δ": "d",
                            "₂": "2", "²": "^2", "χ": "chi", "σ": "sigma", "ℓ": "l", "→": "->", "…": "...", "’": "'"})


def say(text: str) -> None:
    """Print `text` as this terminal can take it: unchanged on UTF-8, else in ASCII forms, and any sign still left
    replaced rather than refused (rank never fails on its own output)."""
    encoding = getattr(sys.stdout, "encoding", None) or "ascii"
    if encoding.lower().replace("-", "").replace("_", "") != "utf8":
        text = text.translate(ASCII_TEXT).encode(encoding, "replace").decode(encoding)
    print(text)


def plain(value):
    """`value` for JSON: a number that is not finite (NaN, ±inf: a point with no loss, a value with one stratum) as null,
    through dicts, lists and tuples."""
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    return value


def run(args) -> int:
    """`heimdall u-res rank AE|AER [--sets S] [--by QUANTITIES] [--baseline q=value] [--trim ALPHA] [--head-to-head PAGE|all]
    [--detail] [--method] [--json]`; `<A>/<E>/across` is the errand's own statistics. `--within Q=V …` and `--analysis
    ID` read a set's tables as measured, a block a (Run, set) in turn, over an errand's Runs too (round 50 P3.1)."""
    target, across = across_of(args.target)
    tables = tables_of(target, args.draw_sets, across)
    if getattr(args, "within", None):
        return _within(args, tables)
    if getattr(args, "analysis", None):
        return _analysis(args, tables)
    flags = flags_of(args)
    by_run = {t.run for t in tables}
    if len(by_run) > 1 and not across:                  # an errand's Runs: a row a Run
        runs = runs_of(tables, flags)
        if args.json:
            print(json.dumps(plain({"runs": runs}), indent=2, allow_nan=False, default=str))
            return 0
        for set_ in dict.fromkeys(r["set"] for r in runs):
            mine = [r for r in runs if r["set"] == set_]
            say(f"{args.target} · {set_}: each Run's loss over the {mine[0]['pages']} page(s) its Runs share (lower is better)")
            rows = [[r["serial"] or "–", r["run"], str(r["points"]), str(r["vetoed"]), _num(r["loss"]), r["best"] or "–",
                     _num(r["best_loss"]), r["worst_page"].rsplit("/", 1)[-1] or "–"] for r in mine]
            say("\n".join(_grid(["run", "folder", "points", "vetoed", "loss", "best point", "best", "worst page"], rows, 2)) + "\n")
        return 0
    if getattr(args, "by_value", False):
        return _by_value(args, tables, flags)
    if getattr(args, "by_observable", None):
        return _by_observable(args, tables, flags)
    reports = [report_of(t, flags) for t in tables]
    if args.json:
        print(json.dumps(plain({"tables": reports}), indent=2, allow_nan=False, default=str))
        return 0
    shown = method_lines if getattr(args, "method", False) else lines_of
    say("\n".join(line for r in reports for line in shown(r)))
    return 0


def by_value_of(table: Table, flags: dict | None = None) -> dict:
    """One table's best points per quantity value (item 11): its sidecar's best_n ([stats] best_n when it was measured,
    else 5), from its ranking (stats.ranking.best_by_value)."""
    from stats import ranking
    rows, _, values, result = ranked(table, flags)
    n = int((statstable.sidecar(table.csv) or {}).get("best_n") or 5)
    return {"run": table.run, "serial": table.serial, "set": table.set, "best_n": n, "labels": labels_of(rows),
            "rows": ranking.best_by_value(result, values, n) if values else []}


def _by_value(args, tables: list[Table], flags: dict) -> int:
    """`rank --by-value`: a table's best_by_value, a block a quantity, a row a (value, place)."""
    found = [by_value_of(t, flags) for t in tables]
    if args.json:
        print(json.dumps(plain({"tables": found}), indent=2, allow_nan=False, default=str))
        return 0
    loss = _header(("loss", "↓0"), plain_terminal())
    for f in found:
        say(f"{f['run']}" + (f" (run {f['serial']})" if f["serial"] else "") + f" · {f['set']}: each value's best {f['best_n']} point(s) by loss")
        if not f["rows"]:
            say("no quantity is varied among the ranked points (or their values are unknown)\n")
            continue
        for quantity in dict.fromkeys(r["quantity"] for r in f["rows"]):
            rows = [[r["value"] if r["place"] == 1 else "", str(r["place"]), f["labels"].get(r["point"], r["point"]),
                     _num(r["loss"]), str(r["rank"])]
                    for r in f["rows"] if r["quantity"] == quantity]
            say(f"By {quantity}:\n" + "\n".join(_grid([quantity, "", "point", loss, "rank"], rows, 3)) + "\n")
    return 0


def by_observable_of(table: Table, observable: str, flags: dict | None = None) -> dict:
    """One table's leaderboard of `observable` (its whole name, else the observables whose name ends in it) and its
    marginals (item 12, stats.ranking.page_board and page_marginals; round 50 P3.2: `--by-page` before)."""
    from stats import ranking
    rows, _, values, result = ranked(table, flags)
    found = [p for p in ranking.pages_of(result) if p == observable or p.endswith("/" + observable)]
    return {"run": table.run, "serial": table.serial, "set": table.set, "labels": labels_of(rows),
            "observables": [{"observable": p, "board": ranking.page_board(result, p),
                             "marginals": [{"quantity": m.quantity, "headline": m.headline,
                                            "values": [dataclasses.asdict(r) for r in m.rows]}
                                           for m in ranking.page_marginals(result, p, values)]} for p in found]}


def _by_observable(args, tables: list[Table], flags: dict) -> int:
    """`rank --by-observable OBS`: each matching observable's leaderboard, then its marginals' headlines."""
    found = [by_observable_of(t, args.by_observable, flags) for t in tables]
    if not any(f["observables"] for f in found):
        raise HeimdallError(f"rank --by-observable: no observable '{args.by_observable}' in {args.target}",
                            hint="an observable's name as its statistics.csv's `page` column holds it, or its last part")
    if args.json:
        print(json.dumps(plain({"tables": found}), indent=2, allow_nan=False, default=str))
        return 0
    loss = _header(("loss", "↓0"), plain_terminal())
    for f in found:
        for p in f["observables"]:
            say(f"{_where(f)} · {p['observable']}: its points by their loss on it")
            say("\n".join(_grid(["", "point", loss, "rank"], [[f"{r['place']}.", f["labels"].get(r["point"], r["point"]), _num(r["loss"]),
                                                                str(r["rank"] or "–")]
                                                              for r in p["board"]], 2)))
            say("\n".join(f"By {m['quantity']}: {m['headline']}" for m in p["marginals"]) + "\n")
    return 0


def _where(found: dict) -> str:
    """A block's heading: its Run (and serial) and its set."""
    return f"{found['run']}" + (f" (run {found['serial']})" if found["serial"] else "") + f" · {found['set']}"


def _rows(path: Path) -> list[dict]:
    """A set's table as written, its `#` lines (a view's colour range) skipped."""
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(line for line in handle if not line.startswith("#")))


def pairs_of(given: list[str]) -> dict:
    """`--within`'s quantity=value pairs (each its own word, or comma-separated)."""
    out = {}
    for part in (p for word in given for p in word.split(",") if p.strip()):
        key, _, value = part.partition("=")
        if not key.strip() or not value.strip():
            raise HeimdallError(f"rank --within: '{part}' is not quantity=value", hint="rank <run> --within pdf=NNPDF23lo jet_dr=dr04")
        out[key.strip()] = value.strip()
    return out


def within_of(table: Table, pairs: dict) -> dict:
    """The set's leaderboard (leaderboard.csv) of the points holding every value of `pairs`, each row as measured: its place
    is the set's, never ranked again (round 50 P3.1). A quantity or value the set never held is refused, naming them."""
    side = statstable.sidecar(table.csv) or {}
    values = dict(side.get("values") or {}) or statstable.point_values(table.csv.parent)
    held: dict = {}
    for point in values.values():
        for quantity, value in point.items():
            held.setdefault(quantity, set()).add(str(value))
    for quantity, value in pairs.items():
        if quantity not in held:
            raise HeimdallError(f"rank --within: {_where(vars(table))} varies no quantity '{quantity}'",
                                hint=f"its quantities: {', '.join(sorted(held))}" if held else "its points' values are unknown")
        if value not in held[quantity]:
            raise HeimdallError(f"rank --within {quantity}={value}: {_where(vars(table))} never held it",
                                hint=f"its values of {quantity}: {', '.join(sorted(held[quantity]))}")
    board = table.csv.parent / "leaderboard.csv"
    if not board.is_file():
        raise HeimdallError(f"rank --within: {_where(vars(table))} has no leaderboard.csv",
                            hint=f"heimdall u-res stats {table.run} measures it")
    rows = _rows(board)
    return {"run": table.run, "serial": table.serial, "set": table.set, "within": pairs, "of": len(rows),
            "labels": labels_of(statstable.read(table.csv)),
            "board": [r for r in rows if all(str(values.get(r["point"], {}).get(q)) == v for q, v in pairs.items())]}


def _within(args, tables: list[Table]) -> int:
    """`rank --within Q=V …`: each (Run, set)'s leaderboard of the points with those values, a block each."""
    pairs = pairs_of(args.within)
    found = [within_of(t, pairs) for t in tables]
    if args.json:
        print(json.dumps(plain({"tables": found}), indent=2, allow_nan=False, default=str))
        return 0
    loss = _header(("loss", "↓0"), plain_terminal())
    shown = ", ".join(f"{q}={v}" for q, v in pairs.items())
    for f in found:
        say(f"{_where(f)} · within {shown}: {len(f['board'])} of its {f['of']} point(s), at their places in the set")
        say("\n".join(_grid(["", "rank", "point", loss, "worst observable"],
                            [[f"{i}.", r.get("rank", ""), f["labels"].get(r["point"], r["point"]), _num(_float(r.get("loss"))),
                              (r.get("worst_observable") or "–").rsplit("/", 1)[-1]] for i, r in enumerate(f["board"], 1)], 3)) + "\n")
    return 0


def _float(text) -> float:
    try:
        return float(text)
    except (TypeError, ValueError):
        return math.nan


def analyses_in(folder: Path) -> list[str]:
    """The analyses a set's folder holds, in the registry's order: `<id>.csv`, or a folder `<id>/` of tables."""
    from stats.analyses import REGISTRY
    return [i for i in REGISTRY if (folder / f"{i}.csv").is_file() or any((folder / i).rglob("*.csv"))]


def analysis_of(table: Table, analysis: str) -> dict:
    """One analysis' tables as the set holds them (`<id>.csv`, then `<id>/**.csv`), each by its path in the set's folder.
    An analysis the set lacks is refused naming those it holds."""
    folder = table.csv.parent
    held = analyses_in(folder)
    if analysis not in held:
        raise HeimdallError(f"rank --analysis: {_where(vars(table))} has no analysis '{analysis}'",
                            hint=f"its analyses: {', '.join(held)}" if held else f"it has none: heimdall u-res stats {table.run} measures them")
    files = [p for p in [folder / f"{analysis}.csv"] if p.is_file()] + sorted((folder / analysis).rglob("*.csv"))
    return {"run": table.run, "serial": table.serial, "set": table.set, "analysis": analysis,
            "tables": [{"table": p.relative_to(folder).as_posix(), "rows": _rows(p)} for p in files]}


def _analysis(args, tables: list[Table]) -> int:
    """`rank --analysis ID`: each (Run, set)'s tables of that analysis, a grid each, its numbers to 3 figures."""
    found = [analysis_of(t, args.analysis) for t in tables]
    if args.json:
        print(json.dumps(plain({"tables": found}), indent=2, allow_nan=False, default=str))
        return 0
    for f in found:
        for t in f["tables"]:
            say(f"{_where(f)} · {t['table']}: {len(t['rows'])} row(s)")
            headers = list(t["rows"][0]) if t["rows"] else []
            cells = [[_cell(r.get(h)) for h in headers] for r in t["rows"]]
            say("\n".join(_grid(headers, cells, 1) if headers else ["(no row)"]) + "\n")
    return 0


def _cell(text) -> str:
    """A table's cell as rank prints it: a number to 3 figures, a word as it is, nothing as –."""
    if text in (None, ""):
        return "–"
    value = _float(text)
    return text if value != value and text.lower() != "nan" else _num(value)
