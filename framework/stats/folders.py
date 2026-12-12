"""A Run's statistics/ laid out (doc:live-stats-folders): each stat set's tables in `numbers/`, its views in `views/`,
its summary (summary.html, summary.pdf, summary/) beside them. With `all` its only declared set, they lie in
statistics/ itself; with sets of its own, each set's in statistics/<set>/, `all`'s too. The measurement store,
statistics/table/, is the Run's, beside them either way.

`numbers` is the folder every reader is given (a set's tables, statistics.csv, set.json, stamps): its views, its
summary and its Run are found from it. `arrange` moves a statistics/ into the layout its sets call for: a folder of
the layout before (a set's tables beside its views/) and a flat layout that now has sets, or the reverse; a rename,
nothing measured.
"""

from __future__ import annotations

import shutil
from pathlib import Path

ALL = "all"
NUMBERS, VIEWS, TABLE = "numbers", "views", "table"
#: What a set's folder holds beside numbers/ and views/: its summary.
SUMMARY = ("summary.html", "summary.pdf", "summary", "explorer.html", "explorer.data.json")   # round 57: the explorer beside it
#: Names no stat set may take: they are a flat statistics/'s own.
RESERVED = (NUMBERS, VIEWS, TABLE, *SUMMARY)


def nested(names) -> bool:
    """Whether sets lie in statistics/<set>/: when a set other than `all` is declared."""
    return any(n != ALL for n in names)


def numbers_of(statistics: Path, name: str, names) -> Path:
    """Set `name`'s numbers folder, `names` the sets declared."""
    return (statistics / name if nested(names) else statistics) / NUMBERS


def views_of(numbers: Path) -> Path:
    return numbers.parent / VIEWS


def summary_of(numbers: Path) -> Path:
    """The folder a set's summary.html is in."""
    return numbers.parent


def statistics_of(numbers: Path) -> Path:
    return numbers.parent if numbers.parent.name == "statistics" else numbers.parent.parent


def run_of(numbers: Path) -> Path:
    """The Run folder a set's numbers are of (its plot.toml's)."""
    return statistics_of(numbers).parent


def set_name(numbers: Path) -> str:
    return ALL if numbers.parent.name == "statistics" else numbers.parent.name


def found(statistics: Path) -> dict[str, Path]:
    """Each set measured under `statistics`, {name: numbers}: the flat one as `all`, then each statistics/<set>/'s."""
    out = {ALL: statistics / NUMBERS} if (statistics / NUMBERS).is_dir() else {}
    for folder in sorted(p for p in statistics.iterdir() if p.is_dir()) if statistics.is_dir() else ():
        if folder.name not in RESERVED and (folder / NUMBERS).is_dir():
            out.setdefault(folder.name, folder / NUMBERS)
    return out


def _move(source: Path, target: Path, moved: list) -> None:
    if source.exists() or source.is_symlink():
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            shutil.rmtree(target) if target.is_dir() else target.unlink()
        shutil.move(str(source), str(target))
        moved.append((source, target))


def _split(folder: Path, root: Path, moved: list) -> None:
    """A set's folder of the layout before (its tables beside its views/) into `root`: views/ to views/, its summary
    beside, everything else into numbers/."""
    for item in sorted(folder.iterdir()):
        if item.name == VIEWS:
            _move(item, root / VIEWS, moved)
        elif item.name in SUMMARY:
            _move(item, root / item.name, moved)
        elif item.name != NUMBERS:
            _move(item, root / NUMBERS / item.name, moved)


def old(folder: Path) -> bool:
    """A set's folder of the layout before: its statistics.csv or set.json directly in it."""
    return any((folder / f).is_file() for f in ("statistics.csv", "statistics.json", "set.json"))


def arrange(statistics: Path, names) -> list[tuple[Path, Path]]:
    """`statistics` moved into the layout `names` (the sets declared) call for; what was moved, (from, to) each. A
    folder of the layout before that no declared set owns is left as it is (measure.stale's to judge)."""
    moved: list = []
    if not statistics.is_dir():
        return moved
    deep = nested(names)
    for folder in sorted(p for p in statistics.iterdir() if p.is_dir() and p.name not in RESERVED):
        if old(folder) and (folder.name == ALL or folder.name in names):                                   # the layout before: statistics/<set>/ its tables, views/
            if folder.name == ALL and not deep:
                _split(folder, statistics, moved)
                shutil.rmtree(folder) if not any(folder.iterdir()) else None
            else:
                staged = folder.with_name(f".{folder.name}.arranging")
                folder.rename(staged)
                _split(staged, folder, moved)
                staged.rmdir() if not any(staged.iterdir()) else None
    flat, inner = statistics / NUMBERS, statistics / ALL
    if deep and flat.is_dir():                            # a first set of its own: all's into statistics/all/
        for name in (NUMBERS, VIEWS, *SUMMARY):
            _move(statistics / name, inner / name, moved)
    elif not deep and (inner / NUMBERS).is_dir():         # its sets gone: all's back into statistics/
        for name in (NUMBERS, VIEWS, *SUMMARY):
            _move(inner / name, statistics / name, moved)
        if inner.is_dir() and not any(inner.iterdir()):
            inner.rmdir()
    return moved


def tables(statistics: Path) -> list[tuple[str, Path]]:
    """Each set's statistics.csv under `statistics`, (set, path): the layout's, then each folder of the layout before
    (statistics/<set>/statistics.csv, not moved yet: `before` tells it) for its readers to say and skip."""
    out = [(name, numbers / "statistics.csv") for name, numbers in found(statistics).items()
           if (numbers / "statistics.csv").is_file()]
    for folder in sorted(p for p in statistics.iterdir() if p.is_dir()) if statistics.is_dir() else ():
        if folder.name not in RESERVED and (folder / "statistics.csv").is_file():
            out.append((folder.name, folder / "statistics.csv"))
    return out


def before(csv: Path) -> bool:
    """Whether a statistics.csv is of the layout before round 53 (beside its views/, not in numbers/)."""
    return csv.parent.name != NUMBERS


def before_line(run: str, name: str) -> str:
    return (f"statistics/{name}/ is of the layout before round 53 (its tables beside views/): skipped "
            f"(heimdall u-res stats {run} moves it into numbers/ and views/)")
