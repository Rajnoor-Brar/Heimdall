"""`heimdall utils ls` (rank 5, V74): a work dir's configurations, which import which, and the tools none uses; and
`heimdall u-rec mark`'s lines (`mark_lines`).

doc:everyday. The house commands are one module each: `house_explain`, `house_status` (and `runs`, `show`, `log`),
`house_clean`, with the terminal's colours in `house_render`. Nothing in them runs a tool.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from . import config as configmod
from . import config_chain, config_imports
from .errors import HeimdallError
from .paths import configs_root, records_root, results_root


# ── heimdall utils ls ─────────────────────────────────────────────────────────────────────────────────────

def importers() -> dict[str, list[str]]:
    """Every config another one imports ([config] or [file] import), with the configs that import it:
    <A>/<E> → [<A>/<E>, …]."""
    root = configs_root()
    out: dict[str, list[str]] = {}
    for path in sorted(root.glob("*/*.toml")):
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            continue
        given = (data.get("file") or data.get("config") or {}).get("import", [])
        for entry in given if isinstance(given, list) else [given]:
            name = entry.get("from") if isinstance(entry, dict) else entry
            if not isinstance(name, str):
                continue
            name = name.removesuffix(".toml")
            full = name if "/" in name else f"{path.parent.name}/{name}"
            out.setdefault(full, []).append(str(path.relative_to(root).with_suffix("")))
    return out


def unused_tools(errand) -> list[str]:
    """This file's own tool tables that no configuration runs (tools, pre, post, an @quantity's choice)
    or names in generate_cards: likely left over (an import's spare tables are its own business)."""
    used: set[str] = set()
    for configuration in errand.configurations.values():
        for groups in (configuration.chain, configuration.pre, configuration.post):
            for group in groups:
                for entry in group:
                    if entry.startswith("@") and entry[1:] in errand.quantities:
                        used |= {t for v in errand.quantities[entry[1:]].values for t in config_chain.fragment_tags(v)}
                    used.add(entry)
        used |= {entry.partition(":")[0] for entry in configuration.generate_cards}
    return [f"[tools.{tag}] is defined but no configuration runs it or names it in generate_cards"
            for tag in errand.tools if tag not in used and f"tools.{tag}" not in errand.included]


def config_names(assignment: str | None = None) -> list[str]:
    """Every configs/<folder>/<E>.toml that has an [errand], as <folder>/<E>; one with [run] too (the names
    before the Assignment/Errand names), so that reading it says what rewrites it."""
    root = configs_root()
    names = []
    for path in sorted(root.glob(f"{assignment or '*'}/*.toml")):
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
            has_run = "errand" in data or "run" in data
        except (OSError, tomllib.TOMLDecodeError):
            has_run = True                                   # a broken file is listed, and says so
        if has_run:
            names.append(str(path.relative_to(root).with_suffix("")))
    return names


#: `heimdall utils ls --json`'s keys: a row a configuration (a config that does not load: its `config` and `error` alone).
LS_COLUMNS = [("config", "config"), ("assignment", "assignment"), ("run", "run"), ("sweep_runs", "sweep_runs"),
              ("configuration", "configuration"), ("runs", "runs"), ("about", "about"), ("error", "error")]


def ls_rows(assignment: str | None = None) -> list[dict]:
    """Each config's configurations, a row each: the config (configs/<folder>/<E>), its assignment, its run's name, whether it runs several (sweep_runs), the configuration,
    whether a plain `heimdall run` runs it (`runs`), its description (or title); a config that does not load, its error."""
    names = config_names(assignment)
    if not names:
        raise HeimdallError(f"no errand file under {configs_root() / (assignment or '')}", hint="a config has an [errand] table")
    rows = []
    for name in names:
        try:
            errand = configmod.load(name)
        except HeimdallError as error:
            rows.append({"config": name, "error": error.message})
            continue
        swept = set(errand.runs(None)) if errand.sweep_runs else {errand.raw.get("errand", {}).get("configuration")}
        for key, configuration in errand.configurations.items():
            rows.append({"config": name, "assignment": errand.assignment, "run": config_imports.shown_name(errand),
                         "sweep_runs": bool(errand.sweep_runs),
                         "configuration": key, "runs": key in swept,
                         "about": configuration.description or (configuration.title if configuration.title != key else "")})
    return rows


def ls(assignment: str | None = None) -> list[str]:
    """Each config, then each configuration: its title and description, and whether a sweep runs it (`*`)."""
    lines, config = [], None
    for row in ls_rows(assignment):
        if "error" in row:
            lines.append(f"{row['config']}   (does not load: {row['error']})")
            continue
        if row["config"] != config:
            config = row["config"]
            elsewhere = row["assignment"] != config.split("/", 1)[0]       # an assignment other than its folder
            lines.append(f"{config}   run {row['run']}" + (f"   assignment {row['assignment']}" if elsewhere else "")
                         + ("   sweep_runs" if row["sweep_runs"] else ""))
        lines.append(f"  {'*' if row['runs'] else ' '} {row['configuration']:16s} {row['about']}")
    from . import report_sources
    found = report_sources.recipes(assignment)                  # V207: the reports' recipes
    if found:
        lines.append("reports: " + ", ".join(found) + "   (heimdall u-res report <recipe>.toml <source>)")
    return lines


# ── heimdall u-rec mark ───────────────────────────────────────────────────────────────────────────────────

def mark_lines(record: Path, words: list[str] | None = None, clear: bool = False) -> list[str]:
    """`heimdall u-rec mark RECORD [WORD …] [--clear]` (V223): the folder's mark and labels, or them set or removed, in its record
    (records/<A>/<E>/<R>/mark, the source of truth) and, when the folder has one, its plot document's [source]. A word
    `key=value` sets that label, `key=` removes it, and a bare word is the mark (`mark=<word>`); `--clear` removes all, and a
    mark that stays cleared, so its configuration's `mark` key does not give it again."""
    from .config_model import check_mark
    from .plotdoc import path_of, write_mark
    from .record_snapshot import check_label_key, read_labels, write_labels
    rel = record.relative_to(records_root())
    words = list(words or [])
    if clear and words:
        raise HeimdallError("a mark to give and --clear: one or the other", hint=f"heimdall u-rec mark {rel} --clear")
    had = read_labels(record)
    shown = {k: v for k, v in (had or {}).items() if v}
    if not words and not clear:
        return [f"{rel}: " + ", ".join(f"{k}={v}" if k != "mark" else str(v) for k, v in shown.items()) if shown else f"{rel} has no mark"]
    labels = dict(had or {})
    said = []
    for word in words:
        key, equals, value = word.partition("=")
        if not equals:                                       # a bare word: the mark
            was = labels.get("mark")
            labels["mark"] = check_mark(word, "heimdall u-rec mark WORD")
            said.append(f"marked {word}" + (f" (was {was})" if was and was != word else ""))
            continue
        if key != "mark":
            check_label_key(key, f"heimdall u-rec mark {word}")
        if value:
            labels[key] = check_mark(value, f"heimdall u-rec mark {word}")
            said.append(f"{key} = {value}")
        else:
            labels.pop(key, None)
            said.append(f"{key} removed")
        if key == "mark" and not value:
            labels["mark"] = ""
    if clear:
        labels = {"mark": ""}
    write_labels(record, labels)
    document = path_of(results_root() / rel)
    if document.is_file():
        write_mark(document, labels.get("mark"), {k: v for k, v in labels.items() if k != "mark"})
    if clear:
        gone = [f"its mark {shown['mark']}" if k == "mark" else f"{k}={v}" for k, v in shown.items()]
        return [f"{rel}: " + ", ".join(gone) + " removed" if shown else f"{rel} has no mark"]
    return [f"{rel}: " + ", ".join(said)]
