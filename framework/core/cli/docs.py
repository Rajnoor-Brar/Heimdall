"""The docs' generated pages (rank 5; doc:docs-system): what the code states, the docs do not restate by hand.

`heimdall utils build --framework docs` writes docs/reference/, docs/client/CONTEXT.md and docs/MAP.md from the schema, base.toml,
settings.toml, the tool folders and the CLI's parser, then docs/html/pages.js, the browser's copy of every page but the live
docs; tests/test_docs.py fails while one differs.
"""

from __future__ import annotations

import argparse
import json
import re
import tomllib
from dataclasses import dataclass, field

from core.cli import parse as cli_parse
from core.primitives import colormaps
from core.cli import groups
from utilities.knowledge import knowledge
from core.errand import schema
from core.primitives.paths import heimdall_root, shipped_tools


def _cell(text: str) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


_value = schema.toml_value


def _option(action: argparse.Action) -> str:
    if action.option_strings:
        name = ", ".join(action.option_strings)
        if action.nargs != 0:
            name += f" {action.metavar or ('|'.join(map(str, action.choices)) if action.choices else action.dest.upper())}"
            name += "…" if action.nargs in ("+", "*") else ""
        return name
    shown = action.metavar or action.dest
    return f"{shown}…" if action.nargs in ("+", "*") else f"[{shown}]" if action.nargs == "?" else shown


# ── Whole generated pages (doc:docs-system) ───────────────────────────────────────────────────────

@dataclass
class Section:
    """A heading of a settings page: its keys one level down, then its sections, nested as the file's tables nest."""
    title: str
    text: str = ""
    keys: list[tuple[str, str]] = field(default_factory=list)      # (name, what follows its heading)
    subs: list[Section] = field(default_factory=list)


def _facts(kind: str, default: str, accepts: str) -> str:
    return f"| Type | Default | Acceptable |\n|---|---|---|\n| {_cell(kind)} | {_cell(default)} | {_cell(accepts) or '—'} |"


def key_block(entry: dict) -> str:
    """A key of the schema: its facts as a table, its special keywords as a list, then what it does."""
    default = "**required**" if entry.get("required") else f"`{_value(entry['default'])}`" if "default" in entry else "—"
    accepts = ", ".join(f"`{_value(c)}`" for c in entry.get("choices", []))
    if "min" in entry:
        accepts += (", " if accepts else "") + f"at least {entry['min']}"
    parts = [_facts(knowledge.kind_of(entry), default, accepts)]
    if words := knowledge.keywords_of(entry):
        parts.append("\n".join(f"- `{word}`: {means}" for word, means in words))
    prose = knowledge.sentence(knowledge.plain(entry.get("notes") or entry.get("doc", "")))
    if entry.get("page"):
        prose += " A figure may override it."
    if entry.get("inherit"):
        prose += " A configuration inherits it from `[errand]`."
    parts.append(prose.strip())
    return "\n\n".join(p for p in parts if p)


def _table(title: str, entries: dict[str, dict], text: str = "", subs: list[Section] | None = None) -> Section:
    return Section(title, text, [(k, key_block(e)) for k, e in entries.items()], subs or [])


def _literal_block(default: str, comment: str) -> str:
    """A key known by its value and its comment (base.toml, settings.toml). A comment opening `a | b | c` names its values."""
    accepts, prose = "", knowledge.plain(comment)
    if found := re.match(r"([\w.+-]+(?: \| [\w.+-]+)+)\s*(.*)", prose, re.S):
        accepts, prose = ", ".join(f"`{w}`" for w in found.group(1).split(" | ")), found.group(2)
    shown = f"`{default}`" if len(default) <= 60 else f"{len(tomllib.loads(f'v = {default}')['v'])} entries, in the file"
    return f"{_facts(knowledge.literal_kind(default), shown, accepts)}\n\n{knowledge.sentence(prose)}".rstrip()


def _nested(entries: list[tuple[str, str, str]], top: str = "") -> list[Section]:
    """Dotted keys as sections: `page.margins.left` is `left` under `margins` under `page`."""
    root = Section("")
    for dotted, default, comment in entries:
        path = dotted.split(".")
        here = root
        for part in path[:-1]:
            here = next((s for s in here.subs if s.title == f"`{part}`"), None) or _added(here, f"`{part}`")
        here.keys.append((path[-1], _literal_block(default, comment)))
    return ([Section(top, keys=root.keys)] if root.keys else []) + root.subs


def _added(parent: Section, title: str) -> Section:
    parent.subs.append(Section(title))
    return parent.subs[-1]


def _tool_options() -> list[Section]:
    out = []
    for path in sorted(shipped_tools().glob("*/tool.toml")):
        options = tomllib.loads(path.read_text(encoding="utf-8")).get("options", {})
        if options:
            out.append(Section(f"`{path.parent.name}`", keys=[(k, _facts(
                {"list": "list", "table": "table", "str": "string", "int": "integer", "float": "number", "bool": "true or false",
                 "flag": "flag"}.get(o.get("kind"), "any"),
                "**required**" if o.get("required") else f"`{_value(o['default'])}`" if "default" in o else "—", "") +
                f"\n\n{knowledge.sentence(knowledge.plain(o.get('doc', '')))}") for k, o in options.items()]))
    return out


#: A settings page: its id, summary, readers' note, and its sections from the code.
SETTINGS = {
    "errand": ("settings-errand", "every key of an errand file's [file], [errand], [cfgs.*] and [quantities.*]: type, default, values, effect",
               "Plot, tool and cluster keys have their own pages.",
               lambda: [_table("`[file]`", schema.keys("file")), _table("`[errand]`", schema.keys("errand")),
                        _table("`[cfgs.<name>]`", schema.keys("cfg")),
                        _table("`[quantities.<q>]`", schema.keys("quantity"),
                               subs=[_table("A row of `points`", schema.keys("point"))])]),
    "tools": ("settings-tools", "every key of a [tools.<name>] table, and each standard tool's own options",
              "A tool's own settings beyond these go in its card; `heimdall utils tools <folder>` shows a folder.",
              lambda: [_table("`[tools.<name>]`", schema.keys("tool"), subs=[Section("Each tool's own options", subs=_tool_options())])]),
    "plot": ("settings-plot", "every key of [plot] and its tables, its figures and runs together, and [stats] and [ranking]: type, default, values, effect",
             "The look keys of the same tables (base.toml's) have their own page.",
             lambda: [_table("`[plot]`", schema.keys("plot"), subs=[
                 *(_table(f"`{schema.HOMES[t]}`", schema.keys(t)) for t in knowledge.PLOT_TREE),
                 _table("`[plot.figures.<name>]`", schema.spec().get("figure", {})),
                 _table("`[plot.across_from]`", schema.keys("across_from"))]),
                 _table("`[stats]`", schema.keys("stats")),
                 _table("`[ranking]`", schema.keys("ranking"))]),
    "style": ("settings-style", "every look key of [plot]'s tables (a figure's, a set's, a style file's), nested as the tree nests them",
              "From `framework/schemas/style/base.toml`, which every page starts from: `output.dpi` is `[plot.output] dpi`, a "
              "style file's `[output] dpi`. A layer names only what it changes; the runner's keys of the same tables are "
              "the plot settings'.",
              lambda: _nested(schema.style_entries())),
    "report": ("settings-report", "every key of a report's recipe: [report] and [[report.section]]",
               "", lambda: [_table("`[report]`", schema.keys("report"), subs=[_table("`[[report.section]]`", schema.keys("section"))])]),
    "cluster": ("settings-cluster", "every key of [slurm], for running a job on Slurm",
                "", lambda: [_table("`[slurm]`", schema.keys("slurm"))]),
    "stack": ("settings-stack", "every setting of the stack's build: what is built, with what, how many cores, nested as the file nests them",
              "From `recipes/config/settings.toml`. Set one on the command line (`cores=8`), in a `--config` file, or in Himinbjorg's `machine.toml`.",
              lambda: _nested(schema.stack_entries(), "`[settings]`")),
    "stats-look": ("settings-stats-look", "every look key of stats' drawings (the views, landscapes, duets, the summary), nested as the file nests them",
                   "From `framework/stats/style.toml`, which every stats drawing starts from; plot's pages never read it. Laid over it, "
                   "in order: Himinbjorg's `style.toml`'s `[stats]` tables, then the work dir's (`duet.side_ticks` is such a file's "
                   "`[stats.duet] side_ticks`), then an errand file's `[stats] landscape_map` and `[stats.summary] density`. A "
                   "configuration's `style_file` reaches plot's look alone, and one holding `[stats]` is refused. One view's sizes: an errand file's `[stats.view.<view>]` "
                   "over `[layout]` (`[stats.view.duet.text] cell = 5`). A look is in a drawing's stamp alone: a change draws again, "
                   "and measures nothing. `heimdall utils explain` does not answer these keys.",
                   lambda: _nested([(k, v, _unprovenanced(c)) for k, v, c in schema.style_entries("framework/stats/style.toml")])),
}
#: Where each settings page's facts live, for the drift report.
SOURCES = {"errand": "framework/schemas/run.toml", "tools": "framework/schemas/run.toml, framework/standard/tools",
           "plot": "framework/schemas/run.toml", "style": "framework/schemas/style/base.toml", "report": "framework/schemas/report.toml",
           "cluster": "framework/schemas/run.toml", "stack": "recipes/config/settings.toml", "stats-look": "framework/stats/style.toml"}


def _unprovenanced(comment: str) -> str:
    """A look file's comment without who chose it and when (`(the developer's, 2026-12-09)`, `(round 52 P4)`): a
    reader's page says what a key does."""
    return re.sub(r"\s*\((?:the developer'?s?,?[^)]*|round \d+[^)]*|[^()]*\bK\d+)\)", "", comment).strip()


# ── heimdall.toml and machine.toml: their keys from the constants that read them ───────────────────

#: Each key of the two settings files a reader writes by hand, as (file, table, key, type, default, values, effect). A default
#: is the code's own constant; `tests/test_docs.py` holds every key the code reads to a row here.
def runs_keys() -> list[tuple[str, object, str]]:
    """[runs]' keys (the staff's, design 31): each its default and its line, read from `schemas/defaults/runs.toml`'s
    own comments, where each key has its one owner (round 65 P10d3)."""
    from core.execution import settings
    defaults, said = settings.defaults(), _said(settings.DEFAULTS)
    return [(k, v, said.get(k, "")) for k, v in defaults.items()]


def ui_keys() -> list[tuple[str, object, str]]:
    """[ui]'s keys (the app's): each its default and its line, as `runs_keys` reads `[runs]`'."""
    from core.ui import settings
    said = _said(settings.DEFAULTS)
    return [(k, v, said.get(k, "")) for k, v in settings.defaults().items()]


def _said(path) -> dict[str, str]:
    """Each key's own comment in a defaults file."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return {m[1]: m[2].strip() for line in lines if (m := re.match(r"^(\w+)\s*=\s*[^#]*#\s*(.*)$", line))}


def _file_keys() -> list[tuple[str, str, str, str, str, str]]:
    from core.offices import site
    from core.ui import settings as ui_settings
    from core.primitives.paths import DISK_DEFAULTS, KEEP_WORDS, LOG_DEFAULTS, WATCH_DEFAULTS, WITH
    unread = "accepted, and read by nothing: every launch's logs are kept"
    log = {"head": "a drawing's failure log keeps its first this many lines", "tail": "… and its last this many lines",
           **dict.fromkeys(("digests", "full", "worker_every", "runs", "compact"), unread)}
    keep = ", ".join(f"`{w}`" for w in KEEP_WORDS)
    run = lambda file: [
        (file, "[run]", "keep", "list of strings", "`[]`", keep,
         "What every run here keeps beyond `records/` and `results/`: " + "; ".join(f"`{w}`: {m}" for w, m in KEEP_WORDS.items())
         + ". The words of `machine.toml`, of `heimdall.toml` and of `heimdall run --keep` add up."),
        (file, "[run]", "with", "string", "—", ", ".join(f"`{w}`" for w in WITH),
         "How `heimdall run` runs its points when `--with` does not say: the work dir's over the machine's; "
         "unset, Slurm on a login node (a `machine.toml` with `[slurm]`), direct elsewhere."),
        *((file, "[run] log", k, "true or false" if isinstance(v, bool) else "whole number, 0 or more", f"`{_value(v)}`", "—",
           f"{log[k][0].upper()}{log[k][1:]}.") for k, v in LOG_DEFAULTS.items())]
    work = [("heimdall.toml", "[work]", "name", "string", "the folder's name", "—",
             "The work dir's title: what `gjallarhorn <title>` and `heimdall utils recognise` call it, and what a site's twin is checked against."),
            ("heimdall.toml", "[framework]", "expects", "string", "written by `heimdall utils setup`", "a git revision",
             "The Heimdall revision the work dir was made by. A Heimdall without it in its history warns."),
            *run("heimdall.toml"),
            ("heimdall.toml", "[sites.<site>]", "work", "string", "**required** for `--on <site>`", "a path on the site",
             "This work dir's twin on `<site>` (`~/` is the site's home); its one key. The site itself is `machine.toml`'s `[sites.<site>]`.")]
    machine = [
        ("machine.toml", "[install]", "toolkit", "string", "—", "a toolkit's name, `\"\"` none", "`./install.sh`'s answer, written by it: a rerun asks nothing (`--yes`)."),
        ("machine.toml", "[install]", "tools", "list of strings", "—", "tool names", "The tools added to the toolkit."),
        ("machine.toml", "[install]", "from", "string", "—", "`source`, `conda-forge`", "`conda-forge`: what exists ready-made is taken from there."),
        *run("machine.toml"),
        *(("machine.toml", "[watch]", k, "whole number", f"`{v}`", "1 to 12",
           "Accepted, and read by nothing: the app lays its own tables.") for k, v in WATCH_DEFAULTS.items()),
        *(("machine.toml", "[disk]", k, "number", f"`{v}`", "0 or more; `0` off",
           "GB a run or a drawing needs free on each filesystem it writes (`records/`, `results/`, the runs registry), else refused before writing.")
          for k, v in DISK_DEFAULTS.items()),
        *(("machine.toml", "[runs]", k, "string" if isinstance(v, str) else "whole number" if isinstance(v, int)
           else "number", f"`{v!r}`" if isinstance(v, str) else f"`{v}`", "—", meaning)
          for k, v, meaning in runs_keys()),
        *(("machine.toml", "[ui]", k, "string" if isinstance(v, str) else "number", f"`{v!r}`" if isinstance(v, str) else f"`{v}`",
           ", ".join(f"`{w}`" for w in ui_settings.CHOICES[k]) if k in ui_settings.CHOICES else "0.2 or more", meaning)
          for k, v, meaning in ui_keys()),
        *(("machine.toml", "[clients.<client>]", k, "string", "**required**" if k != "site" else "the host's short name", "—", m)
          for k, m in [("ssh", "A `Host` of `~/.ssh/config` reaching the client, its key locked to `rrsync -wo` there."),
                       ("inbox", "The folder a finished Run is pushed to, under that key's root."),
                       ("site", "This site's name on the client: where its Runs land (`sites/<site>/`).")]
          if k in site.CLIENT_KEYS),
        *(("machine.toml", "[sites]", k, "number, above 0", f"`{v}`", "—",
           {"connect_timeout": "Seconds an ssh profile of a site has to answer.",
            "retrieve_warn": "GB a `heimdall retrieve` fetches before it asks."}[k]) for k, v in site.SITES_OWN.items()),
        *(("machine.toml", "[sites.<site>]", k, t, d, a, m) for k, t, d, a, m in [
            ("ssh", "string or list of strings", "**required**", "`Host`s of `~/.ssh/config`", "The site's ssh profiles, tried in order."),
            ("with", "string", f"`\"{site.Site.with_}\"`", "`direct`, `slurm`", "How `heimdall run --on <site>` runs there unless `--with` says."),
            ("route", "string", f"`\"{site.Site.route}\"`", "`native`, `image`", "`image`: the site runs Heimdall from an Apptainer image, through its shim."),
            ("heimdall", "string", f"`\"{site.Site.heimdall}\"`", "a path on the site", "The site's Heimdall checkout (with `route = \"image\"`, the shim)."),
            ("himinbjorg", "string", "the site's own", "a path on the site", "The site's Himinbjorg, when not where its loader finds it.")]
          if k in site.SITE_KEYS)]
    return work + machine


def files_page() -> str:
    """docs/reference/files.md: heimdall.toml's and machine.toml's tables and keys, defaults from the code."""
    out = _head("files", "every table and key of a work dir's heimdall.toml and a machine's machine.toml: type, default, values, effect, which wins",
                "framework/core/primitives/paths.py, framework/core/offices/site.py, framework/core/execution/settings.py, framework/core/ui/settings.py, recipes/config/machine.template.toml")
    out += ["# heimdall.toml and machine.toml", "",
            "Generated from the code that reads them; change it there.", "",
            "| File | Where | Says | Starts from |", "|---|---|---|---|",
            "| `heimdall.toml` | a work dir's root | what this work dir is, and its defaults for every run in it | `heimdall utils setup` writes it |",
            "| `machine.toml` | Himinbjorg (`~/Himinbjorg`, or `$HIMINBJORG`) | this machine's stack build, its defaults for every work dir, and its sites | `recipes/config/machine.template.toml`, copied once |", "",
            "**Which wins.** On a key both files hold, the work dir's wins over the machine's, key by key (`[run] log`'s too); "
            "`[run] keep`'s words add up instead, with `--keep`'s. A command-line flag wins over both. `[watch]`, `[disk]`, `[runs]`, `[ui]`, "
            "`[sites]`, `[clients]` and `[install]` are the machine's alone.", "",
            "**Tables kept elsewhere.** `[slurm]` (either file; an errand file's `[slurm]` lies over them, a configuration's over that) "
            "has every key of [settings-cluster](settings/cluster.md); in `machine.toml` it also makes the machine a login node, and "
            "`[slurm.build]` gives a stack build's job its own keys. `machine.toml`'s `[settings]`, `[env]` and `[packages.<name>]` are "
            "the stack build's: [settings-stack](settings/stack.md).", "",
            "**Mistakes.** `heimdall.toml` refuses any table or key not below, naming the known ones, and a value of the wrong "
            "kind. In `machine.toml`, `[watch]`, `[disk]`, `[runs]`, `[ui]`, `[sites]`, `[clients]` and `[run] log` refuse a key they do not "
            "know; a table no part of Heimdall reads, or a key of `[run]` other than `keep`, `log` and `with`, is silently unread.", ""]
    for file in ("heimdall.toml", "machine.toml"):
        out += [f"## `{file}`", ""]
        rows = [r for r in _file_keys() if r[0] == file]
        for table in dict.fromkeys(r[1] for r in rows):
            out += [f"### `{table}`", "", "| Key | Type | Default | Acceptable | Effect |", "|---|---|---|---|---|"]
            out += [f"| `{k}` | {_cell(t)} | {_cell(d)} | {_cell(a)} | {_cell(m)} |" for _, at, k, t, d, a, m in rows if at == table]
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def _slug(title: str) -> str:
    return re.sub(r"[^\w\- ]", "", title.lower()).strip().replace(" ", "-")


def _anchors(sections: list[Section]) -> dict[int, str]:
    """GitHub's anchor of each heading, in reading order: a repeated one gets -1, -2 …"""
    seen: dict[str, int] = {}
    out: dict[int, str] = {}

    def give(title: str, key: int) -> None:
        slug = _slug(title)
        out[key] = f"{slug}-{seen[slug]}" if seen.get(slug) else slug
        seen[slug] = seen.get(slug, 0) + 1

    def walk(section: Section) -> None:
        give(section.title, id(section))
        for pair in section.keys:
            give(pair[0], id(pair))
        for sub in section.subs:
            walk(sub)

    for section in sections:
        walk(section)
    return out


def _render_section(section: Section, level: int, anchors: dict[int, str]) -> list[str]:
    out = [f"{'#' * level} {section.title}", ""]
    if section.text:
        out += [section.text, ""]
    if len(section.keys) > 1:
        out += [" · ".join(f"[`{name}`](#{anchors[id(pair)]})" for pair in section.keys for name in [pair[0]]), ""]
    for pair in section.keys:
        out += [f"{'#' * (level + 1)} `{pair[0]}`", "", pair[1], ""]
    for sub in section.subs:
        out += _render_section(sub, level + 1, anchors)
    return out


def _head(ident: str, summary: str, code: str) -> list[str]:
    return ["---", f"id: {ident}", f"summary: {summary}", f"code: {code}", "generated: true", "---", ""]


def settings_page(name: str) -> str:
    ident, summary, note, build = SETTINGS[name]
    sections = build()
    anchors = _anchors(sections)
    out = _head(ident, summary, SOURCES[name])
    said = "" if name == "stats-look" else " `heimdall utils explain <key>` says the same."
    out += [f"Generated from the code; change it there.{said}{' ' + note if note else ''}", ""]
    for section in sections:
        out += _render_section(section, 1, anchors)
    return "\n".join(out).rstrip() + "\n"


def _command_order(sub) -> list[str]:
    """The commands as the help lists them (V487): the top level's, then each group's in its order; no hidden alias."""
    top = [a.dest for a in sub._choices_actions if a.dest not in groups.GROUPS]
    return top + [name for names in groups.GROUPS.values() for name in names]


def commands_page() -> str:
    top = cli_parse.parser()
    sub = next(a for a in top._actions if isinstance(a, argparse._SubParsersAction))
    out = _head("commands", "every heimdall command and its arguments", "framework/core/cli/parse.py")
    out += ["# Commands", "", "Generated from the CLI's help; change it there. The groups: "
            + ", ".join(f"`heimdall {g}` ({about})" for g, about in groups.ABOUT.items()) + ".", ""]
    for name in _command_order(sub):
        parser = sub.choices[name]
        out += [f"## `{groups.spelled(name)}`", "", knowledge.plain(sub.helps.get(name) or ""), ""]
        rows = [f"| `{_cell(_option(a))}` | {_cell(knowledge.plain(a.help or ''))} |" for a in parser._actions
                if not isinstance(a, argparse._HelpAction) and a.help != argparse.SUPPRESS]
        if rows:
            out += ["| Argument | Meaning |", "|---|---|", *rows, ""]
    return "\n".join(out).rstrip() + "\n"


def keys_page() -> str:
    """One line a key, for grep: where it lives, its type and default."""
    out = _head("keys", "every setting in one line each, for grep: key, type, default", "framework/schemas, framework/schemas/style/base.toml, recipes/config/settings.toml")
    out += ["# Every key", "", "`key | type | default`. Generated. What each does: `heimdall utils explain <key>`, or its settings page.", "", "```"]
    for prefix, entries in knowledge.key_lines():
        out += [f"{prefix}.{name} | {kind} | {default}" if prefix else f"{name} | {kind} | {default}" for name, kind, default in entries]
    return "\n".join([*out, "```"]) + "\n"


def colormaps_page() -> str:
    """Every colour map a map key takes (design plan 21), by its source, from runner.colormaps's files."""
    shipped = colormaps.shipped()
    out = _head("colormaps", "every colour map heat.map, curves.colormap, [stats] landscape_map and [report] take, by source",
                "framework/schemas/style/colormaps.toml, framework/schemas/style/colormaps_matplotlib.toml, framework/core/primitives/colormaps.py")
    out += ["# Colour maps", "", "Generated from the colour maps' files; change them there (`make colormaps` for "
            "matplotlib's). Every name also takes `_r`, its reverse: `batlow_r`. A key takes a name, or the stops of a "
            'map of its own: `map = ["#ffffff", {"0.3" = "#fdd49e"}, "#7f0000"]` (a plain colour evenly between its '
            "positioned neighbours, the ends at 0 and 1 unless positioned). A style layer names its own under "
            "`[colormaps]` (a config's `[plot.colormaps]`): `ember = [\"#ffffff\", \"#ef6548\", \"#7f0000\"]`.", ""]
    about = {"matplotlib": "matplotlib's own, as the installed matplotlib has them.",
             "crameri": "Fabio Crameri's Scientific colour maps 8.0 (MIT), each its published 256 colours: perceptually "
                        "even and readable with colour-vision deficiency.",
             "heimdall": "Heimdall's own: the summary tables' shades, palettes.toml's [report] scale and ratio."}
    for source, maps in shipped.items():
        out += [f"## {source}", "", about[source], "", ", ".join(f"`{name}`" for name in maps), ""]
    return "\n".join(out).rstrip() + "\n"


def views_page() -> str:
    """Stats' views (round 44 P4, V560), from framework/schemas/views.toml: a row a view."""
    from stats.views import PLACES, catalogue
    out = _head("stats-views", "every stats view: the question it answers, what it reads and draws, when and where it is drawn",
                "framework/schemas/views.toml, framework/stats/views.py, framework/painter/figures/views.py")
    out += ["# Stats' views", "", "Generated from `framework/schemas/views.toml`; change it there. A stat set's "
            "`views = [...]` replaces the defaults (the views on by default), `[\"+id\", \"-id\"]` edits them, and "
            "`\"+metric:<metric>:<quantity>\"` declares a `metric` view. A default that cannot run is left out with why. "
            "Where: " + ", ".join(f"{p} {w}" for p, w in zip(PLACES, ("the summary", "the web page alone", "the report",
                                                                   "the explorer", "reachable from plot sets"))) + ".", "",
            "| View | Question | Reads | Drawn as | On | Where | A file a | What it shows |", "|---|---|---|---|---|---|---|---|"]
    for v in catalogue().values():
        c = v.composition
        forms = [f["form"] for f in c.get("forms", ())] or [c[k]["form"] for k in ("main", "top", "right", "form") if k in c]
        on = {True: "yes", False: "when named"}.get(v.on, v.on) if isinstance(v.on, bool) else v.on
        out.append(f"| `{v.id}` | {_cell(v.title)} | {', '.join(v.reads)} | {c['composition']}: {', '.join(forms)} | {on} "
                   f"| {' '.join(v.where)} | {v.split} | {_cell(v.doc)} |")
    return "\n".join(out).rstrip() + "\n"


def documents_page() -> str:
    """The documents' keys (round 43 P1.3, V597), from framework/schemas/documents.toml: a table a kind of TOML."""
    spec = tomllib.loads((heimdall_root() / "framework" / "schemas" / "documents.toml").read_text(encoding="utf-8"))
    out = _head("documents-keys", "every key of a document preset, a section preset, a block, a recipe and [layout]",
                "framework/schemas/documents.toml, framework/documents/build.py")
    out += ["# Documents' keys", "", "Generated from `framework/schemas/documents.toml`; change it there. A summary's recipe "
            "is an errand's `[stats.summary]`; the presets and sections are under `framework/documents/`.", ""]
    titles = {"document": "A document preset", "part": "A part (`[[part]]`, `[[appendix]]`)",
              "section": "A section preset", "block": "A block (`[[block]]`)", "recipe": "A recipe (`[stats.summary]`)",
              "layout": "`[layout]`", "web": "`[web]`"}
    for kind, title in titles.items():
        out += [f"## {title}", "", "| Key | Type | Default | Choices | What it is |", "|---|---|---|---|---|"]
        for key, entry in spec[kind].items():
            kind_of = entry["type"] + (f" of {entry['items']}" if "items" in entry else "")
            default = f"`{_value(entry['default'])}`" if "default" in entry else ("required" if entry.get("required") else "")
            choices = ", ".join(f"`{c}`" for c in entry.get("choices", ()) if c != "")
            out.append(f"| `{key}` | {kind_of} | {default} | {choices} | {_cell(entry['doc'])} |")
        out.append("")
    out += ["## Densities", "", "| Level | " + " | ".join(next(iter(spec["density"].values()))) + " |",
            "|---|" + "---|" * len(next(iter(spec["density"].values())))]
    out += [f"| `{level}` | " + " | ".join(f"{v:g}" for v in values.values()) + " |" for level, values in spec["density"].items()]
    return "\n".join(out).rstrip() + "\n"


def context_page() -> str:
    """docs/client/CONTEXT.md: what an AI in a work dir needs first. The model's page and the first errand file are the
    guide's own, so this cannot contradict them; the rest is the CLI's words and where to look."""
    pages = {p.id: p for p in knowledge.pages()}
    model = re.sub(r"\]\([^)]*\)", "]", pages["model"].body).replace("More: [glossary].", "").replace("Details: [outputs].", "").strip()
    errand = re.search(r"```toml\n.*?```", pages["errand-file"].body, re.S).group(0)
    wanted = re.sub(r"\]\([^)]*\)", "]", pages["everyday"].body.split("## What to write", 1)[1].split("\n\nA whole file", 1)[0]).strip()
    wanted = re.sub(r" \| \[[^\]]*\] \|$", " |", wanted.replace("| To | Write | See |", "| To | Write |").replace("|---|---|---|", "|---|---|"), flags=re.M)
    top = cli_parse.parser()
    sub = next(a for a in top._actions if isinstance(a, argparse._SubParsersAction))
    rows = [f"- `{groups.spelled(name)}`: {_cell(knowledge.plain(sub.helps.get(name) or ''))}" for name in _command_order(sub)]
    out = _head("context", "what an AI working in a work dir needs first; heimdall utils context prints it", "framework/core/cli/docs.py")
    out += ["# Heimdall, for an agent in a work dir", "",
            "Generated: printed by `heimdall utils context`, and matching the Heimdall this shell uses.", "",
            "## How to work here", "",
            "- `configs/` and `modules/` are the user's: change them only when asked, and show the diff.",
            "- `results/`, `records/`, `.cache/`, `build/` and `reports/` are made by runs. Never write into them by hand.",
            "- Before running, `heimdall utils check <A>/<E>`, then `heimdall run <A>/<E> [cfg] --plan`. Say what a run will cost before starting a long one.",
            "- Look a key up rather than guessing: `heimdall utils explain <key>` gives its type, default, accepted values and effect, for errand keys, `plot.*`, `style.*`, `stack.*` and tool options; `heimdall utils explain plot` lists a table.",
            "- A rebuilt program or changed card reruns the points that used it, by design. A plot change reruns nothing.",
            "- Commit by path, never `git commit -a`.", "",
            model, "", "## A complete errand file", "", errand, "",
            "A configuration with `plot_points = [\"energies\"]` gets a page per value of it, the other varied quantities being the curves. "
            "Left out, every point is on one page.", "",
            "## What to write", "", wanted, "",
            "Refused at plan time, each with a hint: an unknown key; a quantity no tool consumes; a FIFO across groups or into Delphes; an undeclared Rivet option; an uninstalled PDF set; a label in TLatex rather than LaTeX.", "",
            "## Commands", "", *rows, "",
            "## Where to read more", "",
            "`heimdall u-env where --heimdall` is Heimdall's folder. Under it, `docs/MAP.md` lists every page in a line. For a work dir:", "",
            "| To | Read |", "|---|---|",
            "| see a whole scenario, start to end (a sweep, scale, Slurm, an image, any YODA files, looks, ranking) | `docs/stable/examples/` |",
            "| vary things, target native keys | `docs/stable/guide/sweeps.md` |",
            "| wire tools together, other generators | `docs/stable/guide/chains.md`, `docs/stable/tools/` |",
            "| your own programs | `docs/stable/guide/programs.md` |",
            "| pages, sets, figures, statistics | `docs/stable/guide/plots.md` and its neighbours |",
            "| a failure | `docs/stable/guide/failures.md` |",
            "| every key, in full | `docs/reference/settings/`, `docs/reference/keys.md` for grep, `docs/reference/files.md` for heimdall.toml and machine.toml |"]
    return "\n".join(out).rstrip() + "\n"


def generated() -> dict[str, str]:
    """Whole pages under docs/, by path. The map comes last: it lists what the others are on disk."""
    out = {f"reference/settings/{name}.md": settings_page(name) for name in SETTINGS}
    return out | {"reference/commands.md": commands_page(), "reference/keys.md": keys_page(), "reference/files.md": files_page(),
                  "reference/colormaps.md": colormaps_page(), "reference/views.md": views_page(),
                  "reference/documents.md": documents_page(), "client/CONTEXT.md": context_page()}


# ── The browser: docs/docs.html reads docs/html/pages.js ──────────────────────────────────────────

#: The browser's sections, in reading order: (title, folder or page). A page goes to the longest folder holding it.
SHELVES = (("Home", "README.md"), ("Start", "stable/start"), ("Examples", "stable/examples"), ("Guide", "stable/guide"),
           ("Tools", "stable/tools"), ("Setup", "stable/setup"), ("Reference", "reference"),
           ("Settings reference", "reference/settings"), ("Internals", "stable/internals"), ("Design", "stable/design"),
           ("Decisions", "stable/design/decisions"), ("Rules", "rules"), ("For an AI in a work dir", "client"), ("Map", "MAP.md"))


def _shelf(rel: str) -> int:
    fits = [(len(where), i) for i, (_, where) in enumerate(SHELVES) if rel == where or rel.startswith(where + "/")]
    return max(fits)[1] if fits else len(SHELVES)


def _untitled(rel: str) -> str:
    """A page whose headings are its tables (a settings page) is named by its file: `Errand settings`."""
    stem = rel.rsplit("/", 1)[-1].removesuffix(".md").replace("-", " ")
    return f"{stem.capitalize()} settings" if rel.startswith("reference/settings/") else stem.capitalize()


def browser_pages() -> str:
    """docs/html/pages.js: every page on disk but live/'s, in the browser's order. A shelf's pages go in the order
    docs/README.md first links them, then by name. Each body is one string a line, so its diff is the page's."""
    root = knowledge.docs_root()
    index = (root / "README.md").read_text(encoding="utf-8")
    first = {}
    for link in re.findall(r"\]\(([^)#\s]+\.md)", index):
        first.setdefault(link, len(first))
    rels = [str(p.relative_to(root)) for p in root.rglob("*.md") if not str(p.relative_to(root)).startswith("live/")]
    rels.sort(key=lambda rel: (_shelf(rel), first.get(rel, len(first)), rel))
    js = lambda value: json.dumps(value, ensure_ascii=False).replace("</", "<\\/")
    out = ["// Generated by `heimdall utils build --framework docs` from docs/ (live/ left out); never edited by hand.",
           f"window.HEIMDALL_DOCS = {{shelves: {js([title for title, _ in SHELVES])}, pages: []}};"]
    for rel in rels:
        meta, body = knowledge.frontmatter((root / rel).read_text(encoding="utf-8"))
        opening = body.lstrip("\n").split("\n", 1)[0]
        title = opening[2:].strip() if opening.startswith("# ") else _untitled(rel)
        head = {"rel": rel, "shelf": _shelf(rel), "title": title, "id": meta.get("id", ""), "summary": meta.get("summary", ""),
                "code": [c for c in re.split(r"[,\s]+", meta.get("code", "")) if c]}
        out.append(f"HEIMDALL_DOCS.pages.push({{...{js(head)}, body: [")
        out += [js(line) + "," for line in body.strip("\n").split("\n")]
        out.append("]});")
    return "\n".join(out) + "\n"


def _write(rel: str, text: str) -> bool:
    path = knowledge.docs_root() / rel
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return True


def write_generated() -> list[str]:
    """The generated pages, then the map (it lists them on disk), then the browser's copy (it holds the map)."""
    written = [rel for rel, text in generated().items() if _write(rel, text)]
    written += ["MAP.md"] if _write("MAP.md", knowledge.map_text()) else []
    return written + (["html/pages.js"] if _write("html/pages.js", browser_pages()) else [])


def stale() -> list[str]:
    """The generated pages that differ from what the code says now."""
    root = knowledge.docs_root()
    whole = {**generated(), "MAP.md": knowledge.map_text(), "html/pages.js": browser_pages()}
    return [f"docs/{rel}" for rel, text in whole.items()
            if not (root / rel).is_file() or (root / rel).read_text(encoding="utf-8") != text]


if __name__ == "__main__":                                  # heimdall utils build --framework docs
    for rel in write_generated():
        print(f"docs/{rel}")
