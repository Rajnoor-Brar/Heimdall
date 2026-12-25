"""A Run's snapshot and its marks (rank 3), V158, V223: the files a Run's config/ keeps (`write_snapshot`), each point's
given cards and identity (`write_given`, `given_of`), and its mark and labels (`run_mark`, `read_labels`)."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import tomllib
from pathlib import Path

from core.primitives.errors import HeimdallError
from core.primitives.paths import config_name, heimdall_root, portable
from core.primitives.paths import SNAPSHOT as _SNAPSHOT
from . import old_runs
from .record import FORMAT, check_format, git_state, now
from core.primitives.fileio import write_atomic
from .tools_point import PointPlan


# ── a run's snapshot (V158) ─────────────────────────────────────────────────────────────────────

#: A record's snapshot: records/<A>/<E>/<R>/configs/<A>/… (its files, as configs/ holds them) and this file.
SNAPSHOT = _SNAPSHOT


def with_shards(plans: list) -> list:
    """The plans and each merged point's shards: a merged point plans only its merges, its shards the tools (design 22)."""
    return [*plans, *(shard for plan in plans for shard in getattr(plan, "shards", ()))]


def snapshot_files(errand, plans: list) -> list[Path]:
    """The files a run read from its configs: its errand file, every file it imports, its [report]'s templates, the
    base cards and configs its points read, its tools' own filters, its [plot].style_file and its master."""
    from core.primitives.paths import resolve
    from core.errand.config_imports import _import_path
    wanted = [Path(errand.path), *map(Path, errand.imported), *map(Path, getattr(errand, "templates", []))]   # V209: its reports' too
    wanted += [_import_path(n, errand.assignment, f"{errand.path}: [file].presets", errand.folder)
               for n in getattr(errand, "presets", [])]                                # its presets, as it read them
    wanted += [base for plan in with_shards(plans) for step in plan.rendered.values() for base in step.card_base]
    for tool in errand.tools.values():
        if tool.filters:
            wanted.append(resolve(tool.filters, "filters", assignment=errand.assignment, folder=errand.folder))
    style = (errand.plot or {}).get("style_file")
    if isinstance(style, str) and style not in ("default", "native"):
        wanted.append(resolve(style if style.endswith(".toml") else f"{style}.toml", "style_file", assignment=errand.assignment, folder=errand.folder))
    if errand.master_toml:
        wanted.append(resolve(errand.master_toml, "master", assignment=errand.assignment, folder=errand.folder))
    return list(dict.fromkeys(p.resolve() for p in wanted if p.is_file()))


def write_snapshot(errand, configuration, plans: list, stages: list = (), *, target: Path | None = None,
                   old: Path | None = None) -> Path | None:
    """records/<A>/<E>/<R>/configs/ (V158): the files the run read from its configs, as configs/ holds them (an errand file
    given by path goes in as <A>/<its name>, the files beside it beside it), and snapshot.toml: the config's name, the configuration,
    the -D overrides, each file's sha256, the files read from elsewhere (./… and absolute: datasets,
    modules, tool folders, read live), Heimdall's revision and when; and what the Run was given (`write_given`, with
    `stages`: (folder, plan) of its pre, post and combined stages). Written whole, then put in place; a run of its own
    snapshot writes only what it was given, in place (its config files and snapshot.toml are what it ran with). Returns
    the folder, or None. `target`: where it goes instead of the Run's configs/ (the initiator's `configs.new/`), and
    `old`: the given it keeps unchanged points from (the Run's `configs/`; default `target`)."""
    from core.primitives.paths import configs_root
    if not plans:
        return None
    target = Path(target) if target is not None else plans[0].folders.config
    old = Path(old) if old is not None else target
    if Path(errand.path).resolve().is_relative_to(target.resolve()):
        write_given(errand, configuration, plans, target, target, stages)
        return None
    root = configs_root().resolve()
    name = config_name(errand)
    files: dict[str, str] = {}
    live: list[str] = []
    staging = target.with_name(f"{target.name}.{os.getpid()}.tmp")
    shutil.rmtree(staging, ignore_errors=True)
    own = Path(errand.path).resolve().parent
    from core.errand.config_imports import SNAPSHOT_PRESETS, presets_root
    for path in snapshot_files(errand, plans):
        if path.is_relative_to(presets_root().resolve()):         # one of Heimdall's presets: kept beside the configs
            rel = Path(SNAPSHOT_PRESETS) / path.name
        elif path.is_relative_to(root):
            rel = path.relative_to(root)
        elif path.is_relative_to(own):                         # an errand file given by path, and what is beside it
            rel = Path(name).parent / path.relative_to(own)    # (its cards, its imports): under its assignment, as there
        else:
            live.append(portable(path))
            continue
        (staging / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, staging / rel)
        files[str(rel)] = hashlib.sha256(path.read_bytes()).hexdigest()
    import tomli_w
    meta = {"snapshot": {"config": name, "configuration": configuration.key, "sets": list(errand.sets),
                         "heimdall": git_state(heimdall_root()).get("revision", ""), "written": now()},
            "files": files, **({"live": {"files": live}} if live else {})}
    staging.mkdir(parents=True, exist_ok=True)
    (staging / SNAPSHOT).write_text("# A run's snapshot: the config it ran with. heimdall draw|run|status "
                                    "<A>/<E>/<R> read it; edit it to restyle that run alone.\n"
                                    + tomli_w.dumps(meta), encoding="utf-8")
    write_given(errand, configuration, plans, staging, old, stages)
    if target.exists():
        shutil.rmtree(target)
    staging.rename(target)
    return target


BASELINE = "baseline.toml"


POINT = "point.toml"


def _plain(value):
    """A value TOML can hold: None dropped from tables and lists, a path or other object as its text."""
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items() if v is not None}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value if v is not None]
    return value if isinstance(value, (str, int, float, bool)) else str(value)


def _toml(data: dict) -> str:
    import tomli_w
    return tomli_w.dumps(_plain(data))


def write_given(errand, configuration, plans: list, into: Path, old: Path, stages: list = ()) -> None:
    """What a Run was given, its own files in records/<A>/<E>/<R>/configs/ (auto-serial), written before any point runs:
    `baseline.toml` (`serials.baseline_parts` and its sha256), each tool's processed base card `<tag>.base.<ext>`
    (its table's cards merged, before any point's own cards or values; none, no file), and a folder a point by its name (`stages`: (folder, plan) of
    the pre, post and combined stages alike): `point.toml` (its values, identity, library key, seed, what its values
    wrote and the rest it was given) and each tool's final card and config as the tool reads them. A point whose
    identity is its folder's in `old` keeps that folder as it was. Every file by `write_atomic`."""
    from . import cards, serials
    from .tools_point import DRY
    into.mkdir(parents=True, exist_ok=True)
    (into.parent / DRY).unlink(missing_ok=True)       # a dry run's Run, taken back (round 47 P5)
    parts = serials.baseline_parts(errand, configuration)
    write_atomic(into / BASELINE, "# The Run's baseline: what every point is given before its own values.\n"
                 + _toml({"sha256": serials.digest(parts), "parts": parts}))
    based: set[str] = set()
    for plan in [*with_shards(plans), *(p for _, p in stages)]:
        for step in plan.rendered.values():
            if step.tag in based or step.card_combined is None or not step.card_shared:
                continue
            based.add(step.tag)
            rules = step.folder.spec.get("card", {})
            if step.card_sources:                         # style append: the bases merged, no point's lines
                text = "\n".join(cards.write(cards.merge(step.card_sources[:step.card_shared], rules), rules)) + "\n"
            else:                                         # render.py writes the whole card: the bases as they are
                text = "".join(b.read_text(encoding="utf-8") for b in step.card_base[:step.card_shared])
            write_atomic(into / f"{step.tag}.base{step.card_combined.suffix}", text)
    for name, plan in [*((p.point.name, p) for p in plans), *stages]:
        folder = into / name
        was = old / name
        if _given_identity(was) == plan.identity and _given(was).get("seed") == plan.seed \
                and was.resolve() != folder.resolve():          # a random seed drawn again is not in its identity
            shutil.rmtree(folder, ignore_errors=True)
            shutil.copytree(was, folder)
            continue
        folder.mkdir(parents=True, exist_ok=True)
        stage = {"stage": name} if any(q is plan for _, q in stages) else {}
        write_atomic(folder / POINT, _toml({**_point_given(errand, plan), **stage}))
        for step in plan.rendered.values():
            for path in (step.card_combined, step.config_path):
                if path is not None and path in plan.writes:
                    write_atomic(folder / path.name, plan.writes[path])


def _given(folder: Path) -> dict:
    try:
        return tomllib.loads((folder / POINT).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def _given_identity(folder: Path) -> str | None:
    return _given(folder).get("identity")


def given_seeds(configs: Path) -> dict[str, int]:
    """Each point's seed as its launch planned it: configs/<point>/point.toml's (a worker plans the Run again, and a
    random seed drawn there would not be the launch's)."""
    out = {}
    for path in configs.glob(f"*/{POINT}"):
        if seed := _given(path.parent).get("seed"):
            out[path.parent.name] = int(seed)
    return out


def given_of(plan: PointPlan) -> dict:
    """What configuration recorded of a point, its Run's config/<point>/point.toml; {} when there is none."""
    try:
        return tomllib.loads((plan.folders.config / plan.point.name / POINT).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def _point_given(errand, plan: PointPlan) -> dict:
    """A point's point.toml: inputs only, never its state; `card_checked`: its cards read in configuration (else at its
    start), not an identity part."""
    values = {}
    for name, index in getattr(plan.point, "choice", {}).items():
        quantity = errand.quantities.get(name)
        if quantity is not None:
            values[name] = {"tag": quantity.tags[index] if index < len(quantity.tags) else str(index),
                            "value": quantity.values[index]}
    writes, given = {}, {}
    swept = tuple(f"[quantities.{name}]" for name in values)
    for tag, step in plan.rendered.items():
        parts = dict(step.identity_parts)
        point_card = step.card_sources[len(step.card_base)] if len(step.card_sources) > len(step.card_base) else None
        entries = point_card.entries if point_card is not None else ()
        writes[tag] = {"card": [e.line for e in entries if e.origin.startswith(swept)],   # what its values wrote
                       **{k: parts.pop(k) for k in ("options", "flags", "config_values") if k in parts}}
        if own := step.card_base[step.card_shared:]:                    # the point's own cards, after its table's
            writes[tag]["cards"] = [{"name": c.name, "sha256": hashlib.sha256(c.read_bytes()).hexdigest()} for c in own]
        parts.pop("card", None)
        runner = [e.line for e in entries if not e.origin.startswith(swept)]   # events, threads, fixed values
        given[tag] = {**parts, **({"runner_lines": runner} if runner else {})}
    return {"name": plan.point.name, "index": getattr(plan.point, "index", 0), "identity": plan.identity,
            **({"library": plan.library[:16]} if plan.library else {}), "seed": plan.seed,
            "card_checked": plan.card_checked, "values": values, "writes": writes, "given": given}


#: A configuration folder's mark (V223): records/<A>/<E>/<R>/mark, the source of truth; its plot document's
#: [source].mark is written from it. No file, no mark.
MARK_FILE = "mark"
#: The mark's name before round 10: its file and its label are refused when read, as they would be lost unsaid.
OLD_MARK = "tag"


#: A label's key: what an across axis `@<key>` is called (lower case, so a quantity's name never collides by case alone).
LABEL_KEY = re.compile(r"[a-z][a-z0-9_]{0,29}")


#: Keys an across page already has as attributes of its own (`mark` is the Run's mark, a label like the rest).
RESERVED_LABELS = ("run", "events", "configuration")


def check_label_key(key, where: str | None = None) -> str:
    if not isinstance(key, str) or not LABEL_KEY.fullmatch(key):
        raise HeimdallError(f"the label name {key!r} is not one: a lower-case letter, then lower-case letters, digits and '_', at most 30",
                            where=where, hint="e.g. shower=new, pdfset=v2")
    if key == OLD_MARK:
        raise HeimdallError(f"'{OLD_MARK}' was the mark's name: it cannot be a label", where=where,
                            hint=f"the mark is '{MARK_FILE}'; for a label, pick another name")
    if key in RESERVED_LABELS:
        raise HeimdallError(f"'{key}' is an attribute of every across page already: it cannot be a label", where=where,
                            hint="pick another name: " + f"{key}_ or a more particular one")
    return key


def read_labels(record: Path) -> dict[str, str] | None:
    """A Run's labels, `mark` among them, from records/<A>/<E>/<R>/mark: None when the Run has never had any. The file is
    TOML (`format`, `record.FORMAT`; `[labels]`); an empty one is a mark `heimdall mark --clear` took, which reads as `mark = ""` (so
    its configuration's `mark` key does not give it again)."""
    from core.errand.config_model import check_mark
    where = str(record / MARK_FILE)
    if (record / OLD_MARK).exists():
        raise HeimdallError(f"a '{OLD_MARK}' file, the mark's file before round 10: it is not read", where=str(record / OLD_MARK),
                            hint=f"heimdall mark RUN <its mark> writes '{MARK_FILE}'; then remove '{OLD_MARK}'")
    try:
        text = (record / MARK_FILE).read_text(encoding="utf-8")
    except OSError:
        return None
    if not text.strip():
        return {"mark": ""}
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise HeimdallError(f"the mark file cannot be read: {error}", where=where,
                            hint="heimdall mark RUN --clear writes it again") from None
    check_format(data, where)
    labels = data.get("labels", {})
    if not isinstance(labels, dict):
        raise HeimdallError("[labels] is not a table", where=where, hint="heimdall mark RUN --clear writes it again")
    out = {}
    for key, value in labels.items():
        if key != "mark":
            check_label_key(key, where)
        out[key] = value if key == "mark" and value == "" else check_mark(value, where)
    return out


def checked_label(value, where: str) -> str:
    from core.errand.config_model import check_mark
    return check_mark(value, where)


def run_mark(record: Path) -> str | None:
    """The mark of the configuration folder whose record is `record`: None when it has never had one, "" when
    `heimdall mark --clear` took it (so its configuration's `mark` key does not give it again)."""
    labels = read_labels(record)
    return None if labels is None else labels.get("mark")


def run_labels(record: Path) -> dict[str, str]:
    """A Run's labels other than its mark."""
    return {k: v for k, v in (read_labels(record) or {}).items() if k != "mark"}


def write_labels(record: Path, labels: dict[str, str] | None) -> None:
    """A folder's labels written into its record (None: the file removed). A `mark` of "" is kept (cleared, as above);
    the plot document is the caller's."""
    if labels is None:
        (record / MARK_FILE).unlink(missing_ok=True)
        return
    import tomli_w
    ordered = {k: labels[k] for k in sorted(labels, key=lambda k: (k != "mark", k))}
    write_atomic(record / MARK_FILE, tomli_w.dumps({"format": FORMAT, "labels": ordered}))


def write_run_mark(record: Path, mark: str | None, cleared: bool = False) -> None:
    """A folder's mark written into its record, its other labels kept (None: the mark removed; `cleared`: kept as
    none). The plot document is the caller's."""
    labels = {k: v for k, v in (read_labels(record) or {}).items() if k != "mark"}
    if mark or cleared:
        labels["mark"] = mark or ""
    write_labels(record, labels or None)


def record_of(name: str, need_snapshot: bool = True) -> Path | None:
    """The record a command's config argument names (V158): `<A>/<E>/<R>` (three parts, where a config
    has two), or a path to such a folder of records/ or results/ (or into it); None when it names a config.
    A record without a snapshot (it ran before V158) is refused, with the way to give it one."""
    from core.primitives.paths import records_root, results_root
    if not isinstance(name, str) or name.endswith(".toml"):
        return None
    path = Path(name).expanduser()
    candidate = None
    if path.is_absolute() or name.startswith(("./", "../")) or (path.exists() and path.is_dir()):
        resolved = path.resolve()
        for root in (records_root().resolve(), results_root().resolve()):
            if resolved.is_relative_to(root) and len(resolved.relative_to(root).parts) >= 3:
                candidate = records_root() / Path(*resolved.relative_to(root).parts[:3])
                break
        else:
            return None
    elif name.count("/") == 2 and all(name.split("/")):
        candidate = records_root() / name
    if candidate is None or not (candidate.is_dir() or (results_root() / candidate.relative_to(records_root())).is_dir()):
        return None
    old_runs.refuse(candidate)
    if need_snapshot and not (candidate / "configs" / SNAPSHOT).is_file():
        rel = candidate.relative_to(records_root())
        raise HeimdallError(f"the record {rel} has no snapshot: it ran before Runs kept the errand file they ran with",
                       where=str(candidate / "configs"),
                       hint="run its errand file again: the Run it makes keeps one")
    return candidate


def read_snapshot(record: Path) -> dict:
    data = tomllib.loads((record / "configs" / SNAPSHOT).read_text(encoding="utf-8"))
    snap = data.get("snapshot", {})
    if not snap.get("config") or not snap.get("configuration"):
        raise HeimdallError("a snapshot names its config and configuration", where=str(record / "configs" / SNAPSHOT))
    return snap
