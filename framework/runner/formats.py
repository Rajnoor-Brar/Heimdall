"""The files plot reads, by their ending (round 51, doc:live-formats): one table, asked by every reader.

A `yoda` file is read by YODA as it is (`.yoda`, `.yoda.gz`, `.yoda.h5`); a `foreign` one is converted to a `.yoda`
file first (`.root`, `.csv`, `.tsv`, a HEPData
submission: `.zip`, `.tar.gz`, `.tgz`, `.yaml`). The ending alone decides a file's kind, never its content.
"""

from __future__ import annotations

import csv
import math
import re
from pathlib import Path

#: Each ending a reader accepts, and its kind: `yoda` (YODA reads it as it is) or `foreign` (converted first).
ENDINGS = {".yoda": "yoda", ".yoda.gz": "yoda", ".yoda.h5": "yoda", ".root": "foreign", ".csv": "foreign",
           ".tsv": "foreign", ".zip": "foreign", ".tar.gz": "foreign", ".tgz": "foreign", ".yaml": "foreign"}

#: A HEPData submission's endings (round 51 P3): an archive of one, or a single-file submission.
HEPDATA_ENDINGS = (".zip", ".tar.gz", ".tgz", ".yaml")

#: The endings YODA reads as they are: a chain's products plot draws.
YODA_ENDINGS = tuple(e for e, k in ENDINGS.items() if k == "yoda")


def ending(path) -> str | None:
    """The table's ending `path` has (the longest, should two match), else None; a bare ending is no file."""
    name = Path(str(path)).name
    found = [e for e in ENDINGS if name.endswith(e) and len(name) > len(e)]
    return max(found, key=len) if found else None


def kind(path) -> str | None:
    """`yoda`, `foreign`, or None for a file plot does not read."""
    end = ending(path)
    return ENDINGS[end] if end else None


def readable(path) -> bool:
    """Whether plot reads this file: a YODA file, or one it converts."""
    return kind(path) is not None


def is_yoda(path) -> bool:
    """Whether YODA reads this file as it is."""
    return kind(path) == "yoda"


def said() -> str:
    """The endings, as a refusal names them: `.yoda, .yoda.gz, .yoda.h5 or .root`."""
    names = list(ENDINGS)
    return ", ".join(names[:-1]) + f" or {names[-1]}"


def glob() -> str:
    """The endings as a bash extglob of file names, for completion: `@(*.yoda|*.yoda.gz|…)`."""
    return "@(" + "|".join(f"*{e}" for e in ENDINGS) + ")"


# ── CSV and TSV (round 51 P2): a table of bins, converted to Estimate1Ds ───────────────────────────────────────

#: A table's own columns; errors are `err`, `err+`/`err-`, `err_<source>`, `err_<source>+`/`err_<source>-`.
TABLE_COLUMNS = ("path", "xlow", "xhigh", "y")
_ERR = re.compile(r"^err(?:_(\w+))?([+-]?)$")


def _refused(path: Path, line: int | None, said: str):
    from .errors import HeimdallError
    where = f"{path}:{line}" if line else str(path)
    return HeimdallError(f"{path.name}: {said}", where=where,
                         hint="a table's header names xlow, xhigh, y, its errors (err, err+/err-, err_<source>…) "
                              "and an optional path (doc:live-formats)")


def _errors(path: Path, line: int, header: list[str]) -> dict[str, tuple[str | None, str | None]]:
    """Each error source a header names (`` for `err`), its (minus, plus) columns: one column for both when symmetric.
    An unknown column, or one side of an asymmetric pair without the other, is refused."""
    sides: dict[str, dict[str, str]] = {}
    for column in header:
        if column in TABLE_COLUMNS:
            continue
        match = _ERR.match(column)
        if not match:
            raise _refused(path, line, f"unknown column '{column}'")
        sides.setdefault(match.group(1) or "", {})[match.group(2)] = column
    out = {}
    for source, got in sides.items():
        if "" in got and len(got) > 1:
            raise _refused(path, line, f"'{got['']}' is given both whole and by side")
        if "" in got:
            out[source] = (got[""], got[""])
        elif "+" in got and "-" in got:
            out[source] = (got["-"], got["+"])
        else:
            given, missing = (got["+"], "-") if "+" in got else (got["-"], "+")
            raise _refused(path, line, f"'{given}' without '{given[:-1]}{missing}'")
    return out


def table_objects(path) -> list:
    """The Estimate1Ds a `.csv` or `.tsv` table holds (round 51 P2.1): one per `path` column value, in the order first
    met (else one, `/<file stem>`); each row a bin [xlow, xhigh) with value y and its errors as sources (`err` the
    unnamed one, `err_<source>` that source: `stat` is the engine's statistical part). Rows of an object must
    increase without overlap; a gap between them is a bin with no value (each
    source there none, so every bin has the sources the table names). `#` lines are comments. Refused, naming the
    line: no header, an unknown column, a missing edge, a non-number, edges that overlap or do not increase, one
    side of an error without the other."""
    path = Path(path)
    delimiter = "\t" if path.name.endswith(".tsv") else ","
    with path.open(newline="", encoding="utf-8") as handle:
        lines = [(n, text) for n, text in enumerate(handle, 1) if text.strip() and not text.lstrip().startswith("#")]
    if not lines:
        raise _refused(path, None, "no header row (and no rows)")
    rows = list(zip((n for n, _ in lines), csv.reader([t for _, t in lines], delimiter=delimiter)))
    head_line, header = rows[0]
    header = [c.strip() for c in header]
    if not {"xlow", "xhigh", "y"} <= set(header):
        missing = ", ".join(c for c in ("xlow", "xhigh", "y") if c not in header)
        raise _refused(path, head_line, f"no header row naming {missing}")
    errors = _errors(path, head_line, header)

    def number(line: int, cells: dict, column: str) -> float:
        text = (cells.get(column) or "").strip()
        if not text:
            raise _refused(path, line, f"no value in '{column}'")
        try:
            return float(text)
        except ValueError:
            raise _refused(path, line, f"'{text}' in '{column}' is not a number") from None

    objects: dict[str, list[tuple]] = {}
    for line, cells in rows[1:]:
        if len(cells) != len(header):
            raise _refused(path, line, f"{len(cells)} cells under a header of {len(header)}")
        cells = dict(zip(header, cells))
        name = (cells.get("path") or "").strip() or f"/{path.name.split('.')[0]}"
        if not name.startswith("/"):
            name = "/" + name
        lo, hi = number(line, cells, "xlow"), number(line, cells, "xhigh")
        if not hi > lo:
            raise _refused(path, line, f"xhigh {hi:g} is not above xlow {lo:g}")
        bins = objects.setdefault(name, [])
        if bins and lo < bins[-1][1]:
            raise _refused(path, line, f"the bin [{lo:g}, {hi:g}) overlaps or precedes [{bins[-1][0]:g}, "
                                       f"{bins[-1][1]:g}) of {name}")
        errs = {s: (abs(number(line, cells, m)), abs(number(line, cells, p))) for s, (m, p) in errors.items()}
        bins.append((lo, hi, number(line, cells, "y"), errs))

    return [_estimate(name, bins, list(errors)) for name, bins in objects.items()]


def _estimate(name: str, bins: list[tuple], sources: list[str]):
    """An Estimate1D of `bins` ((low, high, value or None, {source: (down, up)}), increasing, apart or touching): a
    gap between two a bin without a value, as is a bin whose value is None; every bin carries each of `sources`,
    zero where it has none, so the engine's `stat` part stays whole (plot/engine/load.py `_stat`)."""
    import yoda
    edges = [bins[0][0]]
    at = []                                                 # each row's bin, 1-based
    for lo, hi, _, _ in bins:
        if lo > edges[-1]:
            edges.append(lo)
        edges.append(hi)
        at.append(len(edges) - 1)
    estimate = yoda.Estimate1D(edges, name)
    for index in range(1, len(edges)):
        for source in sources:
            estimate.bin(index).setErr((0.0, 0.0), source)
    for index, (_, _, y, errs) in zip(at, bins):
        b = estimate.bin(index)
        if y is not None:
            b.setVal(y)
        for source, (down, up) in errs.items():
            b.setErr((-abs(down), abs(up)), source)
    return estimate


# ── Converted once (round 51 P2.2) ────────────────────────────────────────────────────────────────────────────

def foreign_text(path) -> str:
    """A foreign file's objects as YODA text: a table's Estimate1Ds (table_objects); a HEPData submission's
    (hepdata_objects, what it skips said once); a ROOT file's objects (root_objects), App_yd2rt's file its one curve
    (hepfiles.root_text)."""
    path = Path(path)
    if ending(path) in (".csv", ".tsv") or is_hepdata(path):
        import io

        import yoda
        if is_hepdata(path):
            from .errors import say_once
            found, skipped = hepdata_objects(path)
            for line in skipped:
                say_once(f"{path}:{line}", f"{path.name}: {line}")
        else:
            found = table_objects(path)
        out = io.StringIO()
        yoda.writeYODA(found, out)
        return out.getvalue()
    from . import hepfiles
    if not _yd2rt(path):                                    # any ROOT file: each class its YODA object (P4.1)
        import io

        import yoda
        from .errors import say_once
        found, skipped = root_objects(path)
        for line in skipped:
            say_once(f"{path}:{line}", f"{path.name}: {line}")
        out = io.StringIO()
        yoda.writeYODA(found, out)
        return out.getvalue()
    return hepfiles.root_text(path)                          # App_yd2rt's (a `paths` tree): its own reading


def _yd2rt(path) -> bool:
    """Whether a ROOT file is App_yd2rt's: it holds a `paths` tree, each object's YODA path."""
    import uproot
    with uproot.open(path) as file:
        return "paths" in {k.split(";")[0] for k in file.keys(recursive=False)}


def as_yoda(path, folder) -> Path:
    """The file YODA reads for `path`: a `yoda` kind as it is; a `foreign` one converted to
    `folder`/<name>.<sha16>.yoda (sha16 of its full path, so two files of one name never meet), stamped by the
    source's size and mtime beside it and converted again once either changes (R3)."""
    import hashlib
    path = Path(path).resolve()
    if is_yoda(path):
        return path
    if kind(path) is None and not is_hepdata(path):
        from .errors import HeimdallError
        raise HeimdallError(f"{path.name} is no file plot reads", where=str(path), hint=f"plot reads {said()}")
    key = hashlib.sha256(str(path).encode()).hexdigest()[:16]
    target = Path(folder) / f"{path.name.split('.')[0]}.{key}.yoda"
    stamp = target.with_suffix(".stamp")
    held = [p.stat() for p in sorted(path.rglob("*")) if p.is_file()] if path.is_dir() else [path.stat()]
    digest = " ".join(f"{h.st_size} {h.st_mtime_ns}" for h in held) + (f" {ref_name(path)}" if is_hepdata(path) else "")
    if target.is_file() and stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == digest:
        return target
    text = foreign_text(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".partial")
    partial.write_text(text, encoding="utf-8")
    partial.replace(target)
    stamp.write_text(digest, encoding="utf-8")
    return target


# ── HEPData's submission format (round 51 P3) ─────────────────────────────────────────────────────────────────

def is_hepdata(path) -> bool:
    """A HEPData submission: an archive or single-file `.yaml` by its ending, or a folder holding submission.yaml."""
    path = Path(path)
    return ending(path) in HEPDATA_ENDINGS or (path.is_dir() and (path / "submission.yaml").is_file())


def record_of(path) -> str:
    """A submission's record name, its objects' analysis part (R4): the file's name without its endings, or the
    folder's (`ins1116258v2`)."""
    path = Path(path)
    end = ending(path)
    return path.name[:-len(end)] if end else path.name


def rivet_names(record: str) -> list[str]:
    """The stack's Rivet analyses of `record` (ins<N>…): each whose .info gives InspireID <N> (its name ends _I<N>).
    HEPData's YAML archive does not name its analysis; Rivet's catalogue does. None outside a work dir's reach."""
    found = re.match(r"ins(\d+)", record)
    if not found:
        return []
    from . import hepfiles
    from .errors import HeimdallError
    try:
        places = hepfiles.rivet_dirs()
    except HeimdallError:
        return []
    number, names = found.group(1), set()
    for place in places:
        for info in place.glob(f"*_I{number}.info") if place.is_dir() else ():
            if re.search(rf"^InspireID:\s*{number}\s*$", info.read_text(encoding="utf-8", errors="replace"), re.M):
                names.add(info.stem)
    return sorted(names)


def ref_name(path) -> str:
    """A submission's objects' analysis part (the developer's choice, 2026-12-13): the Rivet analysis its record is, when the stack's Rivet has exactly one (/REF/ZEUS_2012_I1116258/…, as HEPData's own YODA export names them);
    else the record's name (R4, /REF/ins1116258v1/…)."""
    record = record_of(path)
    names = rivet_names(record)
    return names[0] if len(names) == 1 else record


class _Submission:
    """A submission's files by name, read in place: a folder's, an archive's (never unpacked), or one file."""

    def __init__(self, path: Path):
        self.path = path
        self.files: dict[str, bytes] = {}
        name = path.name
        if path.is_dir():
            self.files = {str(p.relative_to(path)): p.read_bytes() for p in path.rglob("*") if p.is_file()}
        elif name.endswith(".zip"):
            import zipfile
            with zipfile.ZipFile(path) as z:
                self.files = {i.filename: z.read(i) for i in z.infolist() if not i.is_dir()}
        elif name.endswith((".tar.gz", ".tgz")):
            import tarfile
            with tarfile.open(path, "r:gz") as t:
                self.files = {m.name: t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
        else:
            self.files = {"submission.yaml": path.read_bytes()}
        tops = sorted((n for n in self.files if n.rsplit("/", 1)[-1] == "submission.yaml"), key=lambda n: n.count("/"))
        if not tops:
            raise _hepdata_refused(path, "no submission.yaml")
        self.top = tops[0]
        self.folder = self.top.rsplit("/", 1)[0] + "/" if "/" in self.top else ""

    def documents(self, name: str) -> list:
        import yaml
        if name not in self.files:
            raise _hepdata_refused(self.path, f"'{name}' is missing")
        return [d for d in yaml.load_all(self.files[name], Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)) if d]

    def tables(self) -> list[dict]:
        """Each table's document, its data merged in (a data_file's, or inline), in submission.yaml's order."""
        out = []
        for doc in self.documents(self.top):
            if "data_file" in doc:
                [data] = self.documents(self.folder + str(doc["data_file"]))[:1] or [{}]
                out.append({**doc, **data})
            elif "dependent_variables" in doc:
                out.append(doc)
        return out


def _hepdata_refused(path: Path, said: str, table: str | None = None):
    from .errors import HeimdallError
    return HeimdallError(f"{path.name}: {said}" + (f" (table '{table}')" if table else ""), where=str(path),
                         hint="a HEPData submission: submission.yaml and its tables' data files (doc:live-formats)")


def _number(text, of: float | None = None) -> float | None:
    """A value or error as HEPData writes it: a number, `'5%'` of `of`, `''` none (0); a non-number None."""
    if isinstance(text, (int, float)) and not isinstance(text, bool):
        return float(text)
    text = str(text).strip()
    if text == "":
        return 0.0
    try:
        if text.endswith("%"):
            return float(text[:-1]) / 100.0 * (of or 0.0)
        return float(text)
    except ValueError:
        return None


def _errors_of(value: dict, y: float | None) -> dict[str, tuple[float, float]]:
    """A dependent value's errors by label ("" for none), (down, up), a label met twice adding in quadrature."""
    out: dict[str, tuple[float, float]] = {}
    for e in value.get("errors") or []:
        label = str(e.get("label") or "")
        if "symerror" in e:
            down = up = abs(_number(e["symerror"], y) or 0.0)
        elif "asymerror" in e:
            pair = e["asymerror"] or {}
            down, up = abs(_number(pair.get("minus", ""), y) or 0.0), abs(_number(pair.get("plus", ""), y) or 0.0)
        else:
            continue
        d0, u0 = out.get(label, (0.0, 0.0))
        out[label] = (math.hypot(d0, down), math.hypot(u0, up))
    return out


def hepdata_objects(path) -> tuple[list, list[str]]:
    """A HEPData submission's 1D tables (round 51 P3.1): each dependent column an Estimate1D at
    /REF/<name>/d<NN>-x01-y<MM> (R4; <name> its ref_name, the Rivet analysis or the record; the table counted from 1 in submission.yaml's order, a `Custom Rivet
    identifier` qualifier naming it instead), its errors as sources by label (`stat` the engine's statistical
    part), a percentage of the value resolved, a missing side 0, a non-number a bin without a value. Also what was
    skipped, each a line: a table of several independent variables, a table of points (no low/high), a bin with
    an infinite edge, a column whose bins overlap. Refused, naming the file and table: a data file that is missing, a column of another
    length than its independent variable."""
    path = Path(path)
    record = ref_name(path)
    objects, skipped = [], []
    if len(several := rivet_names(record_of(path))) > 1:
        skipped.append(f"{record} is Rivet's {', '.join(several)}: its objects keep the record's name")
    for number, table in enumerate(_Submission(path).tables(), 1):
        name = str(table.get("name") or f"Table {number}")
        xs, ys = table.get("independent_variables") or [], table.get("dependent_variables") or []
        if len(xs) != 1:
            skipped.append(f"table '{name}' has {len(xs)} independent variables: only 1D tables are read")
            continue
        edges = xs[0].get("values") or []
        if any("low" not in x or "high" not in x for x in edges):
            skipped.append(f"table '{name}' is of points, not bins: skipped")
            continue
        for column, y in enumerate(ys, 1):
            values = y.get("values") or []
            if len(values) != len(edges):
                raise _hepdata_refused(path, f"column {column} has {len(values)} values for {len(edges)} bins", name)
            ident = next((str(q.get("value")) for q in y.get("qualifiers") or []
                          if str(q.get("name", "")).lower() == "custom rivet identifier"), None)
            obj = f"/REF/{record}/" + (ident or f"d{number:02d}-x01-y{column:02d}")
            bins, sources, infinite = [], {}, 0
            for x, v in sorted(zip(edges, values), key=lambda xv: float(xv[0]["low"])):
                lo, hi = float(x["low"]), float(x["high"])
                if not (math.isfinite(lo) and math.isfinite(hi)):
                    infinite += 1
                    continue
                if bins and lo < bins[-1][1]:
                    skipped.append(f"table '{name}': its bins overlap, so {obj} is not read")
                    bins = []
                    break
                val = _number(v.get("value", "-"))
                errs = _errors_of(v, val) if val is not None else {}
                sources.update(dict.fromkeys(errs))
                bins.append((lo, hi, val, errs))
            if infinite:
                skipped.append(f"table '{name}': {infinite} bin(s) with an infinite edge skipped in {obj}")
            if bins:
                objects.append(_estimate(obj, bins, list(sources)))
    return objects, skipped


# ── heimdall utils hepdata <record> (round 51 P3.3): the fetch's own parts ────────────────────────────────────

#: A record as the command names it: ins<N>, or ins<N>v<V> for one version.
HEPDATA_RECORD = re.compile(r"^ins(\d+)(?:v(\d+))?$")
HEPDATA_SITE = "https://www.hepdata.net"
_SERVED = re.compile(r"HEPData-ins(\d+)-v(\d+)-yaml(\.tar\.gz|\.tgz|\.zip)")


def hepdata_url(record: str) -> str:
    """The record's YAML archive at HEPData: its latest version, or the one `record` names (ins<N>v<V>)."""
    found = HEPDATA_RECORD.match(record)
    if not found:
        from .errors import HeimdallError
        raise HeimdallError(f"'{record}' is not a HEPData record", hint="ins<N> or ins<N>v<V>, as ins1116258v1")
    number, version = found.groups()
    return f"{HEPDATA_SITE}/record/ins{number}?format=yaml" + (f"&version={version}" if version else "")


def hepdata_served(record: str, disposition: str) -> tuple[str, str]:
    """What HEPData served for `record`, by its answer's Content-Disposition (HEPData-ins<N>-v<V>-yaml.tar.gz): the
    name to keep it as under datasets/hepdata/ (ins<N>v<V> and the served ending), and the url pinned to that
    version, which datasets.toml records (R5)."""
    from .errors import HeimdallError
    found = _SERVED.search(disposition or "")
    number = HEPDATA_RECORD.match(record).group(1)
    if not found or found.group(1) != number:
        raise HeimdallError(f"HEPData's answer for {record} is not its YAML archive", where=disposition or "(no file name)",
                            hint=f"see {HEPDATA_SITE}/record/ins{number}")
    version = found.group(2)
    return f"ins{number}v{version}{found.group(3)}", hepdata_url(f"ins{number}v{version}")


def user_agent() -> str:
    """Heimdall's own User-Agent: HEPData answers Python's urllib default with 403. `Heimdall/<revision>`, its first 12
    characters; `Heimdall/local` from a checkout with changes (setup.revision says none)."""
    from .setup import revision
    return f"Heimdall/{revision()[:12] or 'local'}"


def open_url(url: str, timeout: float = 60):
    """urllib's answer for `url`, asked as Heimdall (user_agent)."""
    import urllib.request
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": user_agent()}), timeout=timeout)


def fetch_hepdata(record: str, folder: Path, *, opener=None, out=print) -> tuple[Path, str, str]:
    """`record`'s YAML archive into `folder` (datasets/hepdata/): its size said before it is kept, written through a
    .partial; (the file, its pinned url, its sha256). One already there with the same bytes is kept as it is."""
    import hashlib
    opener = opener or open_url
    url = hepdata_url(record)
    with opener(url) as answer:
        name, pinned = hepdata_served(record, answer.headers.get("Content-Disposition", ""))
        size = answer.headers.get("Content-Length")
        out(f"HEPData {record}: {name}, {int(size) / 1e3:.1f} kB" if size and size.isdigit() else
            f"HEPData {record}: {name}, its size not said")
        data = answer.read()
    target = Path(folder) / name
    sha = hashlib.sha256(data).hexdigest()
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".partial")
    partial.write_bytes(data)
    partial.replace(target)
    return target, pinned, sha


# ── ROOT (round 51 P4): each class a YODA object ──────────────────────────────────────────────────────────────

#: Not converted from a ROOT file: Rivet's raw and temporary twins, its counters, an entries twin.
_ROOT_LEFT = ("RAW/", "TMP/", "_XSEC", "_EVTCOUNT")


def _root_object(obj, path: str, divide_width: bool):
    """One ROOT object as YODA's: a TH1 an Estimate1D of its contents and errors (`stat`), divided by its bins'
    widths when asked; a TProfile an Estimate1D of its means and their errors; a TGraph (any errors) a Scatter2D;
    a TH2 an Estimate2D. None for another class."""
    import yoda
    name = obj.classname
    if name.startswith(("TH1", "TProfile")) and not name.startswith(("TProfile2D", "TProfile3D")):
        edges = [float(e) for e in obj.axis().edges()]
        estimate = yoda.Estimate1D(edges, path)
        for i, (y, e) in enumerate(zip(obj.values(), obj.errors()), 1):
            width = edges[i] - edges[i - 1] if divide_width and not name.startswith("TProfile") else 1.0
            estimate.bin(i).set(float(y) / width, [float(e) / width, float(e) / width], "stat")
        return estimate
    if name.startswith("TH2"):
        xs, ys = [float(e) for e in obj.axis(0).edges()], [float(e) for e in obj.axis(1).edges()]
        estimate = yoda.Estimate2D(xs, ys, path)
        values, errors = obj.values(), obj.errors()
        for i in range(len(xs) - 1):
            for j in range(len(ys) - 1):
                area = (xs[i + 1] - xs[i]) * (ys[j + 1] - ys[j]) if divide_width else 1.0
                e = float(errors[i][j]) / area
                estimate.binAt((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2).set(float(values[i][j]) / area, [e, e], "stat")
        return estimate
    if name.startswith("TGraph"):
        from . import hepfiles
        scatter = yoda.Scatter2D(path)
        for x, xl, xh, y, yl, yh in hepfiles.root_rows(obj):
            point = yoda.Point2D(x, y, 0.0, 0.0)
            point.setXErrs(abs(xl), abs(xh))
            point.setYErrs(abs(yl), abs(yh))
            scatter.addPoint(point)
        return scatter
    return None


def root_objects(path, *, divide_width: bool = False, select: list[str] = ()) -> tuple[list, list[str]]:
    """A ROOT file's objects as YODA's (round 51 P4.1, read with uproot, imported here alone), each at /<its key>:
    _root_object's classes, those `select`'s globs match (on the YODA path, else its last part) when given. Left
    out: Rivet's /RAW and /TMP twins, its counters, an entries twin. Also what was not converted, each a line (a
    class none is read as)."""
    import fnmatch

    import uproot
    out, skipped = [], []
    with uproot.open(path) as file:
        for key, classname in file.classnames().items():
            key = key.split(";")[0]
            if classname == "TDirectory" or key.startswith(_ROOT_LEFT) or "/RAW/" in key or key.endswith("__entries"):
                continue
            target = "/" + key
            if select and not any(fnmatch.fnmatch(target, g) or fnmatch.fnmatch(key.rsplit("/", 1)[-1], g) for g in select):
                continue
            made = _root_object(file[key], target, divide_width)
            if made is None:
                skipped.append(f"{target} is a {classname}: not converted")
            else:
                out.append(made)
    return out, skipped


def root_to_yoda(source, target, *, select: list[str] = (), divide_width: bool = False, say=None) -> int:
    """The rt2yd tool's work (round 51 P4.2): `source`'s objects (root_objects) written to `target` as YODA text,
    what was not converted said on stderr. 0 when something was written; a file with nothing to convert refused."""
    import sys

    import yoda
    say = say or (lambda line: print(f"rt2yd: {line}", file=sys.stderr))
    found, skipped = root_objects(source, divide_width=divide_width, select=list(select))
    for line in skipped:
        say(line)
    if not found:
        from .errors import HeimdallError
        raise HeimdallError(f"{Path(source).name} holds nothing to convert" + (f" matching {list(select)}" if select else ""),
                            where=str(source))
    with open(target, "w", encoding="utf-8") as handle:
        yoda.writeYODA(found, handle)
    say(f"{len(found)} object(s) into {Path(target).name}")
    return 0
