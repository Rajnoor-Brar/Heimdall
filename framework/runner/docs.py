"""The docs' generated pages (rank 5; doc:docs-system): what the code states, the docs do not restate by hand.

`heimdall utils build --framework docs` writes docs/reference/, docs/client/CONTEXT.md and docs/MAP.md from the schema, base.toml,
settings.toml, the tool folders and the CLI's parser; tests/runner/test_docs.py fails while one differs.
"""

from __future__ import annotations

import argparse
import re
import tomllib
from dataclasses import dataclass, field

from . import cli_parse, colormaps, groups, knowledge, schema
from .paths import heimdall_root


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
    for path in sorted((heimdall_root() / "framework" / "tools").glob("*/tool.toml")):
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
              "From `framework/plot/style/base.toml`, which every page starts from: `output.dpi` is `[plot.output] dpi`, a "
              "style file's `[output] dpi`. A layer names only what it changes; the runner's keys of the same tables are "
              "the plot settings'.",
              lambda: _nested(schema.style_entries())),
    "report": ("settings-report", "every key of a report's recipe: [report] and [[report.section]]",
               "", lambda: [_table("`[report]`", schema.keys("report"), subs=[_table("`[[report.section]]`", schema.keys("section"))])]),
    "cluster": ("settings-cluster", "every key of [slurm] (once [cluster]), for running a job on Slurm",
                "", lambda: [_table("`[slurm]`", schema.keys("slurm"))]),
    "stack": ("settings-stack", "every setting of the stack's build: what is built, with what, how many cores, nested as the file nests them",
              "From `recipes/settings.toml`. Set one on the command line (`cores=8`), in a `--config` file, or in Himinbjorg's `machine.toml`.",
              lambda: _nested(schema.stack_entries(), "`[settings]`")),
}
#: Where each settings page's facts live, for the drift report.
SOURCES = {"errand": "framework/schema/run.toml", "tools": "framework/schema/run.toml, framework/tools",
           "plot": "framework/schema/run.toml", "style": "framework/plot/style/base.toml", "report": "framework/schema/report.toml",
           "cluster": "framework/schema/run.toml", "stack": "recipes/settings.toml"}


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
    out += [f"Generated from the code; change it there. `heimdall utils explain <key>` says the same.{' ' + note if note else ''}", ""]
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
    out = _head("commands", "every heimdall command and its arguments", "framework/runner/cli.py")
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
    out = _head("keys", "every setting in one line each, for grep: key, type, default", "framework/schema, framework/plot/style/base.toml, recipes/settings.toml")
    out += ["# Every key", "", "`key | type | default`. Generated. What each does: `heimdall utils explain <key>`, or its settings page.", "", "```"]
    for prefix, entries in knowledge.key_lines():
        out += [f"{prefix}.{name} | {kind} | {default}" if prefix else f"{name} | {kind} | {default}" for name, kind, default in entries]
    return "\n".join([*out, "```"]) + "\n"


def colormaps_page() -> str:
    """Every colour map a map key takes (design plan 21), by its source, from runner.colormaps's files."""
    shipped = colormaps.shipped()
    out = _head("colormaps", "every colour map heat.map, curves.colormap, [stats] landscape_map and [report] take, by source",
                "framework/plot/colormaps.toml, framework/plot/colormaps_matplotlib.toml, framework/runner/colormaps.py")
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
    """Stats' views (round 44 P4, V560), from framework/schema/views.toml: a row a view."""
    from stats.views import PLACES, catalogue
    out = _head("stats-views", "every stats view: the question it answers, what it reads and draws, when and where it is drawn",
                "framework/schema/views.toml, framework/stats/views.py, framework/plot/figures/views.py")
    out += ["# Stats' views", "", "Generated from `framework/schema/views.toml`; change it there. A stat set's "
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
    """The documents' keys (round 43 P1.3, V597), from framework/schema/documents.toml: a table a kind of TOML."""
    spec = tomllib.loads((heimdall_root() / "framework" / "schema" / "documents.toml").read_text(encoding="utf-8"))
    out = _head("documents-keys", "every key of a document preset, a section preset, a block, a recipe and [layout]",
                "framework/schema/documents.toml, framework/documents/build.py")
    out += ["# Documents' keys", "", "Generated from `framework/schema/documents.toml`; change it there. A summary's recipe "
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
    out = _head("context", "what an AI working in a work dir needs first; heimdall utils context prints it", "framework/runner/docs.py")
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
            "| vary things, target native keys | `docs/stable/guide/sweeps.md` |",
            "| wire tools together, other generators | `docs/stable/guide/chains.md`, `docs/stable/tools/` |",
            "| your own programs | `docs/stable/guide/programs.md` |",
            "| pages, sets, figures, statistics | `docs/stable/guide/plots.md` and its neighbours |",
            "| a failure | `docs/stable/guide/failures.md` |",
            "| every key, in full | `docs/reference/settings/`, `docs/reference/keys.md` for grep |"]
    return "\n".join(out).rstrip() + "\n"


def generated() -> dict[str, str]:
    """Whole pages under docs/, by path. The map comes last: it lists what the others are on disk."""
    out = {f"reference/settings/{name}.md": settings_page(name) for name in SETTINGS}
    return out | {"reference/commands.md": commands_page(), "reference/keys.md": keys_page(),
                  "reference/colormaps.md": colormaps_page(), "reference/views.md": views_page(),
                  "reference/documents.md": documents_page(), "client/CONTEXT.md": context_page()}


def write_generated() -> list[str]:
    root, written = knowledge.docs_root(), []
    for rel, text in generated().items():
        path = root / rel
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            written.append(rel)
    path = root / "MAP.md"
    text = knowledge.map_text()
    if not path.is_file() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")
        written.append("MAP.md")
    return written


def stale() -> list[str]:
    """The generated pages that differ from what the code says now."""
    root = knowledge.docs_root()
    whole = {**generated(), "MAP.md": knowledge.map_text()}
    return [f"docs/{rel}" for rel, text in whole.items()
            if not (root / rel).is_file() or (root / rel).read_text(encoding="utf-8") != text]


if __name__ == "__main__":                                  # heimdall utils build --framework docs
    for rel in write_generated():
        print(f"docs/{rel}")
