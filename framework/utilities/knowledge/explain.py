"""`heimdall utils explain` (rank 5): a key of any table, of [plot]'s tree or of a tool's settings, said with its type, default,
doc and where it is set (`explain`, `plot_paths`)."""

from __future__ import annotations

import json
import re
import subprocess
import textwrap
from pathlib import Path

from utilities.knowledge import knowledge
from core.errand import schema
from core.primitives.errors import HeimdallError, did_you_mean
from core.primitives.paths import find_work


#: A table as `heimdall utils explain` takes it (the file's name) → its schema table.
TABLES = {"file": "file", "errand": "errand", "cfgs": "cfg", "quantities": "quantity", "tools": "tool", "plot": "plot",
          "data": "data", "across_from": "across_from", "figures": "figure", "stats": "stats", "slurm": "slurm"}


#: A schema table as the file writes it, in a key's title.
TITLES = {"cfg": "[cfgs.<name>]", "quantity": "[quantities.<q>]", "point": "[quantities.<q>].points[]", "tool": "[tools.<name>]",
          "figure": "[plot.figures.<f>]", "data": "[plot.data]", "across_from": "[plot.across_from]"}


# ── heimdall utils explain ────────────────────────────────────────────────────────────────────────────────

def module_settings(key: str) -> list[str]:
    """`heimdall utils explain <Name>.exe[.<setting>]`: a module program's settings, as it lists them itself
    (`<Name>.exe --describe`, src/Module.hh): name, type, default, doc. Found in the work dir's build/."""
    name, _, setting = key.partition(".exe")
    setting = setting.lstrip(".")
    exe = Path(name + ".exe")
    if not exe.is_file():
        work = find_work()
        found = sorted((work / "build").rglob(f"{exe.name}")) if work is not None else []
        if not found:
            raise HeimdallError(f"no program {exe.name} built in this work dir", hint="heimdall utils build makes it (build/<A>/)")
        exe = found[0]
    try:
        done = subprocess.run([str(exe), "--describe"], capture_output=True, text=True, encoding="utf-8", timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise HeimdallError(f"{exe.name} --describe did not answer: {error}") from None
    rows = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
    if done.returncode != 0 or not rows and done.stderr.strip():
        raise HeimdallError(f"{exe.name} --describe failed", hint=(done.stderr.strip().splitlines() or [""])[-1][:200])
    if setting:
        chosen = [r for r in rows if r["name"] == setting]
        if not chosen:
            raise HeimdallError(f"{exe.name} reads no setting '{setting}'",
                           hint=did_you_mean(setting, [r["name"] for r in rows]) or ", ".join(r["name"] for r in rows))
        rows = chosen
    lines = [f"{exe} — the settings it reads ([tools.<name>.config]; an unknown one is refused)"]
    width = max((len(r["name"]) for r in rows), default=4)
    for row in rows:
        default = json.dumps(row["default"]) if row["type"] == "str" else row["default"]
        lines.append(f"  {row['name']:{width}}  {row['type']:5}  default {default}" + (f"  {row['doc']}" if row["doc"] else ""))
    if not rows:
        lines.append("  (none read before it asks for its input: read settings first, src/Module.hh)")
    return lines


def _quantity_lines(key: str) -> list[str]:
    """`heimdall utils explain <quantity>`: a vocabulary name's shape, unit, doc, who declared it, and how each tool
    maps it; [] for a name the vocabulary lacks."""
    from core.errand import quantities as qmod
    entry = qmod.vocabulary().get(key) if "." not in key else None
    if entry is None:
        return []
    mapped = {tool: table["compatible_quantities"][key] for tool, table in qmod.load_master("", None)["quantities"].items()
              if key in table["compatible_quantities"]}
    source = ("declared by " + entry["declared"]) if "declared" in entry else "the vocabulary: framework/schemas/quantities.toml"
    lines = [f"quantity '{key}' ({source})", f"  shape    {qmod._shape_text(entry['shape'])}"]
    lines += [f"  unit     {entry['unit']}"] if entry.get("unit") else []
    lines += ["  per beam yes, in the run's beam order"] if entry.get("per_beam") else []
    lines += [f"  doc      {entry['doc']}"] if entry.get("doc") else []
    lines += (["  tools    " + "; ".join(f"{t} {m}" for t, m in sorted(mapped.items()))] if mapped
              else ["  tools    none map it: a tool table gives it a key"])
    return lines


#: What a table is, for `heimdall utils explain <table>`.
TABLE_TEXT = {
    "file": "[file]: how the file is read: imports, presets, a master, vars, meta",
    "errand": "[errand]: the errand's name, assignment and defaults, which every configuration starts from",
    "cfg": "[cfgs.<name>]: one configuration: what it varies, fixes and runs",
    "quantity": "[quantities.<q>]: a quantity: its points, fixed point and bindings",
    "tool": "[tools.<name>]: a tool table; its folder's own keys are `heimdall utils tools <folder>`",
    "plot": "[plot]: the pages, every one drawn by matplotlib", "figure": "[plot.figures.<f>]: one figure's pages", "data": "[plot.data]: reference data",
    "across_from": "[plot.across_from]: the runs drawn together and how (the drawing's [from])",
    "slurm": "[slurm]: heimdall run --with slurm's keys (machine.toml, heimdall.toml, the errand file, a configuration)",
    "stats": "[stats]: what the statistics compute",
}


def _ranking_names() -> list[str]:
    from stats import means, metrics
    return [*metrics.REGISTRY, *means.REGISTRY]


def _ranking_lines(name: str) -> list[str]:
    """`heimdall utils explain ranking`: the keys of [ranking], the metrics by category and the means; `ranking.<name>` one in full."""
    from stats import means, metrics, presets
    if name in metrics.REGISTRY:
        m = metrics.REGISTRY[name]
        thresholds = f"good {m.thresholds[0]:g}, bad {m.thresholds[1]:g}" if m.thresholds else "none (give [ranking].thresholds to rank by it)"
        pool = ", and the page's other curves" if m.pool else ""
        return [f"metric {name}: {metrics.CATEGORIES[m.category]}", f"  polarity   {metrics.shown_name(m)} {metrics.glyph(m)}: {metrics.phrase(m)}", f"  thresholds {thresholds}",
                *([f"  because    {m.why}"] if m.why else []), f"  on         {'by default' if name in presets.ranking_metrics() else 'when named in [stats].metrics'}",
                f"  needs      {'a reference' if m.needs_reference else 'no reference'}{pool}",
                f"  {m.note}"]
    if name in means.REGISTRY:
        m = means.REGISTRY[name]
        return [f"mean {name}: {m.kind}", f"  guard   {m.guard}", f"  error   {m.error_kind}", *([f"  takes   {', '.join(m.settings)}"] if m.settings else []), f"  {m.note}"]
    lines = ["[ranking]: how the statistics become a loss (heimdall utils explain ranking.<key> for a key, ranking.<metric or mean> for one in full)"]
    lines += [f"  {k:12} {knowledge.plain(c['doc'])[:90]}" for k, c in schema.keys("ranking").items()]
    for category, title in metrics.CATEGORIES.items():
        lines += ["", f"metrics, {title.lower()}:"]
        lines += [f"  {n:14} {'(default) ' if n in presets.ranking_metrics() else ''}{m.note[:80]}" for n, m in metrics.REGISTRY.items() if m.category == category]
    lines += ["", "means (scalar over pages; ensemble over histograms):"]
    lines += [f"  {n:18} {m.kind:8} {m.error_kind:11} {m.note[:60]}" for n, m in means.REGISTRY.items()]
    return lines


def _special(key: str) -> list[str] | None:
    """What explain answers beyond a key of the schema: a table, a tool folder's option, a
    style key, a report's recipe, machine.toml, [static]."""
    from core.tools import tools_folders
    word = re.sub(r"\.+", ".", key.replace("[", "").replace("]", ".")).strip(".")      # [plot.axes.y].gutter as written
    if word == "stack" or word.startswith("stack."):                     # recipes/config/settings.toml
        stack = {k: (v, c) for k, v, c in schema.stack_entries()}
        name = word.removeprefix("stack").lstrip(".")
        if name in stack:
            return _stack_lines(name, stack[name])
        return ["the stack's build settings (recipes/config/settings.toml; heimdall u-env stack build key=value, or machine.toml's [settings])",
                *(f"  {k:24} {knowledge.plain(c)[:90]}" for k, (_, c) in stack.items() if k.startswith(name)),
                "  (heimdall utils explain stack.<key> for one in full)"]
    if word == "ranking" or (word.startswith("ranking.") and word[8:] in _ranking_names()):
        return _ranking_lines(word.removeprefix("ranking").lstrip("."))
    table = TABLES.get(word)
    if table and "." not in word:
        return [TABLE_TEXT.get(table, f"[{table}]"), *(f"  {k:16} {e.get('doc', '')}" for k, e in schema.keys(table).items()),
                "  (heimdall utils explain <table>.<key> for one in full)"]
    if word in ("machine.toml", "machine"):
        return ["machine.toml (Himinbjorg's; recipes/config/machine.template.toml): this machine's layer",
                "  [settings] [env] [packages.<name>]  the stack's build: over the recipes and toolkits",
                "  [slurm]                              heimdall run --with slurm's defaults for every work dir here; a login node",
                "  [run] with                           \"slurm\" or \"direct\": how heimdall run runs its points here"]
    if word.startswith("report.section."):                  # V209: [[report.section]]'s keys are the schema's section
        word = word.removeprefix("report.")
    if word in ("report", "section", "report.section", "report.toml"):
        tables = ("section",) if word.endswith("section") else schema.REPORT_TABLES
        return ["a report's recipe: [report] and its [[report.section]]s, in configs/<A>/<E>.toml ([report] alone), "
                "an errand file or a folder's report.toml",
                *(f"  {('report.' if t == 'section' else '') + t + '.' + k:30} {e.get('doc', '')}"
                  for t in tables for k, e in schema.keys(t).items())]
    if word.split(".")[0] in schema.REPORT_TABLES and word.count(".") == 1:
        table, key = word.split(".")
        entry = schema.keys(table).get(key)
        if entry is not None:
            return [f"{word} (a report's recipe)", f"  type     {entry.get('type', '')}",
                    *([f"  default  {entry['default']}"] if "default" in entry else []), f"  {entry.get('doc', '')}"]
    if (plotted := _plot_lines(word.split("."))) is not None:
        return plotted
    parts = word.split(".")
    if parts[0] == "tools":
        parts = parts[1:]
    if len(parts) == 2 and parts[0] in tools_folders.folders():
        option = tools_folders.folders()[parts[0]].spec.get("options", {}).get(parts[1])
        if option is not None:
            return [f"{parts[0]}'s option {parts[1]} (its tool folder's [options])",
                    f"  kind     {option.get('kind', 'any')}" + (", required" if option.get("required") else ""),
                    *([f"  default  {option['default']}"] if "default" in option else []),
                    *([f"  {option['doc']}"] if option.get("doc") else [])]
    return None


def _plot_lines(parts: list[str]) -> list[str] | None:
    """A key of [plot]'s tree by its path (`plot.axes.y.range`, `plot.curves.errors`, `plot.figures.<f>.axes.x.label`):
    the runner's key its table's schema entry gives, or a look key, base.toml's at the same path; a table of the tree
    (`plot.axes.x`) its keys. None for what is not [plot]'s tree."""
    if parts[0] != "plot" or len(parts) < 2:
        return None
    paths = schema.tree("plot")
    at = tuple(p if not (n == 1 and parts[1] == "figures") else "*" for n, p in enumerate(parts[1:]))
    table = schema._entry(paths, at)
    if table is not None and at:                                 # a table of the tree: its keys
        known = schema.known_keys(table)
        about = knowledge.plain(schema.keys("plot").get(parts[-1], {}).get("doc", "")) if len(at) == 1 else ""
        return [about or f"[{'.'.join(parts)}]: a table of [plot]'s tree",
                *(f"  {k:16} {knowledge.plain(e.get('doc', ''))[:90]}" for k, e in known.items()),
                "  (heimdall utils explain plot.<table>.<key> for one in full)"]
    entry = schema._entry(paths, at[:-1])
    if entry is None or "checked_by" in entry:
        return None
    found = schema.known_keys(entry).get(parts[-1])
    if found is None:
        return None
    title = f"[{'.'.join(parts[:-1])}].{parts[-1]}"
    if found.get("look"):
        return [f"{title} (a look key: framework/schemas/style/base.toml's {found['look']}; a style file's too)",
                f"  default  {found['default']}", *([f"  {found['doc']}"] if found.get("doc") else [])]
    return _key_lines(title, found)


def plot_paths() -> list[str]:
    """Every key of [plot]'s tree by its path (`plot.axes.y.range`), look keys too; a figure's are [plot]'s."""
    return [f"plot.{'.'.join(at + (k,))}" for at, entry in schema.tree("plot").items() if "*" not in at
            and "checked_by" not in entry for k in schema.known_keys(entry)]


def _other_table(parts: list[str]) -> tuple[str, dict] | None:
    """A key in a table of another: a figure's own, a report's section, a point's row."""
    last, entries = parts[-1], None
    if parts[:2] == ["plot", "figures"]:
        entries = schema.spec().get("figure", {})
    elif parts[:2] == ["report", "section"]:
        entries = schema.keys("section")
    elif parts[0] == "quantities" and "points" in parts[1:-1]:
        entries = schema.keys("point")
    return (f"{'.'.join(parts)}", entries[last]) if entries and last in entries else None


def _stack_lines(name: str, value_comment: tuple[str, str]) -> list[str]:
    value, comment = value_comment
    return [f"stack.{name} (recipes/config/settings.toml; heimdall u-env stack build {name}=…, or machine.toml's [settings])",
            f"  default  {value}", *([f"  {knowledge.plain(comment)}"] if comment else [])]


def _key_lines(title: str, entry: dict) -> list[str]:
    """A key in full: its type, default, values and meaning."""
    lines = [title]
    lines.append(f"  type     {schema.type_name(entry['type'])}" +
                 (f" ({schema.type_name(entry['items'])} each)" if entry.get("items") else ""))
    if "choices" in entry:
        lines.append("  choices  " + ", ".join(c if isinstance(c, str) else str(c).lower() for c in entry["choices"]))
    if "min" in entry:
        lines.append(f"  min      {entry['min']}")
    if "default" in entry:
        lines.append(f"  default  {entry['default']!r}")
    if entry.get("required"):
        lines.append("  required")
    if entry.get("inherit"):
        lines.append("  a configuration inherits it from [errand]")
    if entry.get("default_ok"):
        lines.append(f'  "default": {knowledge.KEYWORDS["default_ok"][1]}')
    if entry.get("native_ok"):
        lines.append(f'  "native": {knowledge.KEYWORDS["native_ok"][1]}')
    if entry.get("doc"):
        lines.append(f"  {entry['doc']}")
    if entry.get("notes"):
        lines += [""] + [f"  {line}" for line in textwrap.wrap(entry["notes"], 96)]
    return lines


def explain(key: str) -> list[str]:
    """A key's type, default, choices, bounds, inheritance and doc, from framework/schemas/run.toml.
    `plot.axes.y.gutter`, `[plot.axes.y].gutter`, `plot.curves.errors` (a look key), `errand.events`,
    `quantities.<q>.to`, `tools.<tag>.copies`, `plot.figures.<figure>.axes.y.label`, `cfgs.<name>.threads` or
    `cfgs.threads` (a configuration's); a bare key is looked up in every table."""
    if re.search(r"\.exe\b", key):                                      # a module program's own settings
        return module_settings(key)
    special = _special(key)
    if special is not None:
        return special
    vocab = _quantity_lines(key)                                        # a quantity's name too (V58)
    if vocab and not any(key in schema.keys(t) for t in schema.tables()):
        return vocab

    parts = [p for p in key.replace("[", "").replace("]", ".").split(".") if p]
    if not parts:
        raise HeimdallError("explain which key?", hint="e.g. heimdall utils explain plot.axes.y.gutter")
    if parts[0] == "plot" and len(parts) >= 2:                          # [plot]'s tree answers by the whole path alone
        raise HeimdallError(f"no key '{key}' in the schema", hint=did_you_mean(".".join(parts), plot_paths())
                            or "[plot]'s keys are written by their table: plot.axes.y.range, plot.curves.errors")
    found, table = [], None
    if len(parts) >= 2 and parts[0] in TABLES:                          # cfgs.vary, cfgs.<name>.threads, tools.<tag>.card
        table = TABLES[parts[0]]
        name = parts[-1]
        if name in schema.keys(table):
            found.append((table, name))
    else:
        found = [(table, parts[-1]) for table in schema.tables() if parts[-1] in schema.keys(table)]
    if not found and (other := _other_table(parts)) is not None:
        return _key_lines(*other)
    if not found and len(parts) == 1 and any(k == parts[0] for k, _, _ in schema.stack_entries()):
        return _stack_lines(parts[0], next((v, c) for k, v, c in schema.stack_entries() if k == parts[0]))
    if not found:
        every = sorted({k for t in schema.tables() for k in schema.keys(t)})
        near = did_you_mean(f"{parts[0]}.{parts[-1]}", [f"{parts[0]}.{k}" for k in schema.keys(table)]) if table else None
        raise HeimdallError(f"no key '{key}' in the schema", hint=near or did_you_mean(parts[-1], every) or
                       "keys are written as plot.axes.y.gutter, errand.events, cfgs.<name>.threads, quantities.<q>.points")
    lines = []
    if len(parts) == 1 and parts[0] in (stack := {k: (v, c) for k, v, c in schema.stack_entries()}):   # a stack setting too
        lines += [*_stack_lines(parts[0], stack[parts[0]]), ""]
    for table, name in found:
        lines += _key_lines(f"{TITLES.get(table, f'[{table}]')}.{name}", schema.keys(table)[name])
    return lines + ([""] + vocab if vocab else [])
