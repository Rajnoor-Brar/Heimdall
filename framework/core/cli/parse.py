"""The command line read (rank 5): `parser`, every command's arguments and their help, as one tree; `parse`, with
the shell verbs passed on and what the inventory refuses refused; and the [heimdall] table's flags (`heimdall_flags`,
`config_flags`). It binds no handler: `core.cli.__main__.HANDLERS` holds them.

Round 65 P10d3: today's `cli_parse`, its tree whole but for the commands the new staff and readers took (rounds 62–64),
whose own parsers are adopted into it (`adopt`): `run`, `runs`, `status`, `show`, `log`, `u-rec`'s and `u-lib`'s, `unify`.
What today's took and the new tree does not is in `INVENTORY.toml`, each refused with its reason (`refuse_inventoried`)."""

from __future__ import annotations

import argparse
import functools
import tomllib
from pathlib import Path

from core.primitives import formats
from core.cli import groups
from core.cli import lib as lib_cli
from core.cli import log as log_cli
from core.cli import rec as rec_cli
from core.cli import run as run_cli
from core.cli import runs as runs_cli
from core.cli import show as show_cli
from core.cli import status as status_cli
from core.cli import unify as unify_cli
from core.primitives import paths
from core.errand import config as configmod
from core.primitives.errors import HeimdallError, did_you_mean


#: The adopted commands' lines in the listing, as today's said them.
HELPS = {
    "run": "plan and run a configuration",
    "status": "each configuration's points: complete, stale, running, failed or stopped (when, and why), incomplete or "
              "to run; its events, seeds and tools",
    "reproduce": "run a finished point again, from its provenance, beside it",
    "clean": "remove what the runner made and no plan uses: .partial leftovers and .cache/ entries (a point's records "
             "with --records); a Run's logs/ stay",
    "runs": "the Runs: the latest found, or one Run's state; watch, stop, pause or resume one, or read a task's logs",
    "mark": "a Run's mark and labels: show them, set them (word, or key=value; key= removes), or --clear them",
    "log": "a record's own account, a point's attempts and logs, or a tool's log",
    "show": "what a Run, a point or a tool did, read from its record: identity, seed, tools, cross section, products, "
            "attempts",
    "archive": "an assignment packed into archives/<A>-<date>.tar.gz (records with its library, results, reports, a "
               "copy of its configs and modules), read back, then cleared but its configs and modules",
    "reinstate": "an archive unpacked into a work dir whose assignment holds nothing (this one, or --into): each member "
                 "checked before a byte is written",
    "diff": "what two Runs of one Errand did differently: the config each ran with, and each point's identity parts, "
            "tool by tool",
    "unify": "a fetched Run copied into this work dir's records, under its next number",
}


def adopt(commands: argparse._SubParsersAction, name: str, built: argparse.ArgumentParser, about: str) -> None:
    """A new-tree command's own parser (`built`, or its sub-command `name` when it has them) as the tree's `name`: its
    actions shared, so the listing, `help`, completion and the inventory read one tree; its module parses its argv."""
    own = next((a.choices[name] for a in built._actions if isinstance(a, argparse._SubParsersAction)), built)
    sub = commands.add_parser(name, help=about, add_help=True)            # described by `about`, as today's (grouped)
    for action in own._actions:
        if not isinstance(action, argparse._HelpAction):
            sub._add_action(action)


#: The words of a target (G3), said once: AER one Run, AE an errand's Runs, AE|AER either.
AER_HELP = "a Run, <A>/<E>/<R> (its folder NN_<label>)"


AE_HELP = "<A>/<E>, each of an errand's Runs, or <A>/<E>/across, the errand's own"


TARGETS_HELP = f"{AER_HELP}; or {AE_HELP}"


POINTS_HELP = "only these points: tags, indices, names, globs or quantity=tag, comma-separated"


#: `--stages` of plot and stats: a plot document's own stages, the command's one by default.
DOCUMENT_STAGES_HELP = ("these of a plot document's stages, in their order, in place of {own} alone: stats, plot, report "
                        "(comma-separated)")


#: The words each command's --keep takes: style is plot's own.
KEEPS = {"run": tuple(paths.KEEP_WORDS), "plot": ("cache", "style"), "stats": ("cache",)}


KEEP_HELP = ("also keep (comma-separated): " + "; ".join(f"{', '.join(words)} on {command}" for command, words in KEEPS.items())
             + " (style: --with's style written into each document; a mistyped word is told what each means). "
               "Also heimdall.toml's and machine.toml's [run] keep")


def add_keep(parser) -> None:
    """--keep WHAT, the one keep, on run, plot and stats (KEEPS says the words each takes)."""
    parser.add_argument("--keep", action="append", default=[], metavar="WHAT", help=KEEP_HELP)


OVERRIDES_HELP = "override one value for this command (repeatable), in the file's own names: -D errand.events=100"


def add_overrides(parser) -> None:
    """-D/--define KEY=VALUE, the one override, on every command that reads an errand file."""
    parser.add_argument("-D", "--define", metavar="KEY=VALUE", action="append", default=[], dest="overrides",
                        help=OVERRIDES_HELP)


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="heimdall", description="Heimdall: plan, run, draw and record studies (docs/README.md). "
                                                       "`heimdall help <command>` for one command.")
    top.add_argument("--plain", action="store_true", help="plain lines: no live view, no colour, no links (any command, anywhere)")
    commands = top.add_subparsers(dest="command", required=True, metavar="<command>")

    adopt(commands, "run", run_cli.parser(), HELPS["run"])

    draw = commands.add_parser("plot", help="draw Runs' pages from their plot documents")
    draw.add_argument("targets", nargs="+", metavar="AE|AER",
                      help="a Run <A>/<E>/<R>, <A>/<E> (each of its Runs), <A>/<E>/across (the errand's own), or a "
                           "folder holding a plot.toml")
    draw.add_argument("--with", metavar="FILE", dest="with_file",
                      help="this file's style for the drawing: an errand file's [plot], [stats] and [ranking] as a run of "
                           "the document's configuration writes them, or a plot file's [plot] (configs/<A>/<E>, ./… or /…)")
    draw.add_argument("--sets", metavar="NAMES", dest="draw_sets",
                      help="draw these sets only (comma-separated; default: the document's [plot].draw, else totality "
                           "(or every set for across)); "
                           "points=SEL, last, is a set of those points, in SEL's order, in the folder points/")
    draw.add_argument("--points", metavar="SEL", help=POINTS_HELP)
    draw.add_argument("-o", "--out", metavar="DIR", help="draw the one target's document into DIR, not beside it (a one-off)")
    draw.add_argument("--plan", action="store_true",
                      help="say each set's batches and their curves, from the complete points; draw nothing; "
                           "with --keep style: what would change, written nowhere")
    draw.add_argument("--stages", metavar="LIST", help=DOCUMENT_STAGES_HELP.format(own="plot"))
    draw.add_argument("--restat", action="store_true", dest="restat",
                      help="measure every set again, even one whose inputs are unchanged since it was last measured")
    draw.add_argument("--redraw", action="store_true", help="draws every stats drawing again; measures nothing whose inputs are unchanged")
    draw.add_argument("--working", action="store_true",
                      help="also draw each page's working file, <page>.working.<fmt>: what the engine did, marked "
                           "(the page itself unchanged)")
    draw.add_argument("--head-to-head", metavar="PAGE|all", dest="head_to_head",
                      help="the summary plays this page's curves pairwise (\"<stratum>/<object>\", an observable, or all), over [ranking].head_to_head")
    add_keep(draw)

    measuring = commands.add_parser("stats", help="measure Runs' statistics from their plot documents, drawing no page")
    measuring.add_argument("targets", nargs="+", metavar="AE|AER",
                           help="a Run <A>/<E>/<R>, <A>/<E> (each of its Runs), <A>/<E>/across (the errand's own), or a "
                                "folder holding a plot.toml")
    measuring.add_argument("--sets", metavar="NAMES", dest="draw_sets",
                           help="measure these sets only (comma-separated; default: [stats].sets, else [plot].draw, else every set)")
    measuring.add_argument("--stages", metavar="LIST", help=DOCUMENT_STAGES_HELP.format(own="stats"))
    measuring.add_argument("--restat", action="store_true",
                           help="measure every set again, even one whose inputs are unchanged since it was last measured")
    measuring.add_argument("--redraw", action="store_true", help="draws every stats drawing again; measures nothing whose inputs are unchanged")
    measuring.add_argument("--plan", action="store_true", help="say each set, and whether it is kept or measured; read nothing")
    measuring.add_argument("--head-to-head", metavar="PAGE|all", dest="head_to_head",
                           help="the summary plays this page's curves pairwise (\"<stratum>/<object>\", an observable, or all), over [ranking].head_to_head")
    add_keep(measuring)

    ranks = commands.add_parser("rank", allow_abbrev=False,   # --set is no --sets
                                 help="a Run's leaderboard, marginals and baseline from its statistics.csv, drawing nothing")
    ranks.add_argument("target", metavar="AE|AER", help=f"{TARGETS_HELP}: for <A>/<E>, a row for each of its Runs (their "
                                                        "loss over the pages they share)")
    ranks.add_argument("--sets", metavar="NAMES", dest="draw_sets", help="these sets' statistics only (comma-separated; "
                       "default: every set found)")
    ranks.add_argument("--by", metavar="QUANTITIES", help="marginals by these quantities (comma-separated), over the table's own [ranking].by")
    ranks.add_argument("--baseline", metavar="q=tag",
                       help="deltas against a baseline: quantity=tag[,quantity=tag…], or a point's name, over the table's own")
    ranks.add_argument("--trim", metavar="ALPHA", type=float, help="the marginals' trim α (0 to under 0.5), over the table's own [ranking].trim")
    ranks.add_argument("--head-to-head", metavar="PAGE|all", dest="head_to_head",
                       help="play this page's curves pairwise (\"<stratum>/<object>\", an observable, or all), over [ranking].head_to_head")
    ranks.add_argument("--detail", action="store_true", help="each point's metric values too ([ranking].detail)")
    ranks.add_argument("--method", action="store_true", help="each table's whole record of how its numbers were made, and no table")
    ranks.add_argument("--by-value", action="store_true", dest="by_value",
                       help="each varied quantity's values, each with its [stats] best_n best points by loss (best_by_value.csv), and no leaderboard")
    ranks.add_argument("--by-observable", metavar="OBS", dest="by_observable",
                       help="one observable's leaderboard (its points by their loss on it) and its marginals (its whole name, or its last part), and no other table")
    ranks.add_argument("--within", metavar="Q=V", nargs="+",
                       help="the set's leaderboard of the points with these values (quantity=value, each), their places as ranked, and no other table")
    ranks.add_argument("--analysis", metavar="ID",
                       help="one analysis' tables as the set holds them (marginals, ensemble, head_to_head, …), and no other table")
    ranks.add_argument("--json", action="store_true", help="the same numbers as JSON")

    overlay = commands.add_parser("overlay", help="overlay any YODA/ROOT files, with no errand file")
    overlay.add_argument("files", nargs="+", metavar="FILE", help=f"YODA or other files plot reads ({formats.said()})")
    overlay.add_argument("-o", "--output", help="where the pages go (default results/plots/<first file>)")
    overlay.add_argument("--labels", help="legend labels, comma-separated, one per file")
    overlay.add_argument("--objects", nargs="+", default=[], metavar="GLOB", help="only these YODA paths")
    overlay.add_argument("--formats", default="pdf,png", help="pdf, png, svg, eps (default pdf,png)")
    overlay.add_argument("--ratio", action="store_true", help="a ratio panel against the first curve")
    overlay.add_argument("--style", metavar="FILE", help="a style file over framework/schemas/style/base.toml")
    overlay.add_argument("--ref", metavar="ANALYSIS[:GLOB]",
                         help="draw Rivet's reference data for the analysis as data (its /REF objects matching the pages' "
                              "objects; GLOB: only these), found as Rivet finds it")
    overlay.add_argument("--data", metavar="FILE", help="draw this YODA's objects as data (/REF/… or the same path)")

    reported = commands.add_parser("report", help="a quick report of Runs' pages and numbers, built only when asked into "
                                                  "reports/, where results/ has its sources (a folder's: its report.toml)")
    reported.add_argument("names", nargs="*", metavar="RECIPE.toml|SOURCE",
                          help="sources alone: one folder's report.toml (else the default report), or the default over several: "
                               "<A>/<E>/<R>, <A>/<E>, a path or a glob; or a recipe first, always named .toml (<A>/<E>.toml "
                               "under configs/, ./… or /…: a recipe of its own, an errand file's [report], a report.toml), "
                               "then its sources, which replace its [report].from")
    reported.add_argument("--plan", action="store_true",
                          help="say what it would do: its sources, sections and figures, each copied or drawn for the report; nothing written")
    reported.add_argument("--init", metavar="SOURCE", help="write the recipe RECIPE.toml (<A>/<E>.toml) once: SOURCE's sets and "
                                                           "pages, listed")
    reported.add_argument("--stages", metavar="LIST", help=DOCUMENT_STAGES_HELP.format(own="report"))
    reported.add_argument("-o", "--output", metavar="DIR", help="build into DIR (default: its recipe's [report].output, "
                                                                "else reports/<A>/<E>/<R>/ as results/ has its sources)")
    reported.add_argument("--head-to-head", metavar="PAGE|all", dest="head_to_head",
                          help="its statistics play this page's curves pairwise (\"<stratum>/<object>\", an observable, or all)")

    listing = commands.add_parser("ls", help="every config and its configurations")
    listing.add_argument("assignment", nargs="?", help="only this assignment's errand files")
    listing.add_argument("--json", action="store_true", help="the rows as JSON: one object per row, keyed by the columns")

    explain = commands.add_parser("explain", help="a key of an errand file: its type, default and meaning (the schema's)")
    explain.add_argument("key", help="e.g. plot.axes.y.gutter, errand.events, cfgs.pdf.threads, quantities.<q>.points, rivet.analyses")

    commands.add_parser("context", help="what an AI working in a work dir needs first: the model, a whole errand file, commands, where to read more")

    documents = commands.add_parser("docs", help="the docs as one searchable page: settings, pages by reader, their graph")
    documents.add_argument("--drift", action="store_true", help="instead: pages whose code changed since the docs were last "
                                                                "crystallised, with no live doc naming them")
    documents.add_argument("--no-open", action="store_true", help="build it and print where, without opening a browser")

    adopt(commands, "status", status_cli.parser(), HELPS["status"])
    for name in ("reproduce", "clean"):
        adopt(commands, name, rec_cli.parser(), HELPS[name])

    check = commands.add_parser("check", help="check errand files: every configuration loaded, validated and planned")
    check.add_argument("configs", nargs="*", metavar="CONFIG",
                       help="configs to check (default: every configs/<folder>/*.toml with an [errand])")
    add_overrides(check)

    adopt(commands, "runs", runs_cli.parser(), HELPS["runs"])
    adopt(commands, "mark", rec_cli.parser(), HELPS["mark"])
    adopt(commands, "log", log_cli.parser(), HELPS["log"])
    adopt(commands, "show", show_cli.parser(), HELPS["show"])
    for action, about in groups.LIBRARY:                                  # u-lib's (V487): once `heimdall u-lib ACTION`
        adopt(commands, action, lib_cli.parser(), about)
    for name in ("archive", "reinstate"):
        adopt(commands, name, lib_cli.parser(), HELPS[name])
    adopt(commands, "diff", rec_cli.parser(), HELPS["diff"])

    make = commands.add_parser("setup", help="make a work dir: the key folders, heimdall.toml and the template's files (never overwrites)")
    make.add_argument("dir", help="the work dir's folder: new, empty, or a work dir to complete")
    make.add_argument("--assignment", metavar="A", help="also configs/<A>/ with a starter errand file and card, and modules/<A>/")
    make.add_argument("--git", nargs="?", const="yes", choices=["yes", "new"],
                      help="commit what was added (only that), in the git repository the folder is in, or a new one "
                           "when it is in none; --git=new: a repository of its own even inside another")
    make.add_argument("--adopt", action="store_true", help="make a work dir of a folder that has files but no heimdall.toml")
    make.add_argument("--name", help="the work dir's name in heimdall.toml (default: the folder's)")
    make.add_argument("--example", metavar="NAME", help="also a working example assignment to run first: jets "
                                                        "(the guide's Demo assignment: Pythia → Rivet → pages against ZEUS data)")
    make.add_argument("--refresh", action="store_true",
                      help="bring the framework's own files (Makefile, README/HEIMDALL.md, CLAUDE.md, .vscode, the "
                           ".gitignore block) up to today's template, as a diff; never the user's files")
    make.add_argument("--yes", action="store_true", help="with --refresh: write without asking")
    hepdata = commands.add_parser("hepdata", help="a HEPData record's YAML archive (size said first) into datasets/hepdata/, "
                                  "in datasets.toml, pinned with its sha256: \"hepdata:ins<N>v<V>/d01-x01-y01\" its table")
    hepdata.add_argument("record", help="ins<N> (its latest version) or ins<N>v<V>")
    hepdata.add_argument("--list", action="store_true", help="the saved record's objects, read from datasets/hepdata/, no network")

    folders_ = commands.add_parser("tools", help="every tool folder: the work dir's tools/, Himinbjorg's, Heimdall's",
                                   description="Each tool folder by name, nearest first: a work dir's tools/<name>/, the "
                                               "Himinbjorg's tools/<name>/, Heimdall's standard/tools/<name>/. A nearer "
                                               "folder replaces a farther one, or, with extends = \"<name>\" in its "
                                               "tool.toml, is laid over it. `heimdall utils tools <name>`: one folder in full; "
                                               "`heimdall utils tools new <name> --from <tool>`: a folder in this work dir's tools/.")
    folders_.add_argument("what", nargs="*", metavar="NAME | new NAME", help="a folder to show, or new and a folder to make")
    folders_.add_argument("--json", action="store_true", help="the rows as JSON: one object per row, keyed by the columns")
    folders_.add_argument("--package", action="append", default=[], metavar="RECIPE",
                          help="heimdall utils tools new: a recipe the tool runs ([tool] packages; again for more)")
    folders_.add_argument("--runs", default="", metavar="COMMAND", help="heimdall utils tools new: its program ([tool] executable)")
    folders_.add_argument("--from", dest="source", help="heimdall utils tools new: the folder it starts from (exec, module: a copy; "
                                                        "any other: extends it)")

    twin = commands.add_parser("site", help="this work dir's twin on a site: init it, send to it, do a command there (-- runs -w)")
    fetch = commands.add_parser("retrieve", help="a site's Runs fetched into sites/<site>/ (its pushed ones from the inbox "
                                                 "first), read in place as <site>:A/E/R")
    reach = commands.add_parser("sites", help="each ssh profile of a site tried: which answer, how fast, which is in use")
    twin.add_argument("action", choices=("init", "send", "do"))
    for each in (twin, fetch, reach):
        each.add_argument("site", nargs="?" if each is reach else None, help="a site of machine.toml's [sites]")
        each.add_argument("--via", metavar="PROFILE", dest="profile", help="reach the site by this ssh profile alone")
    twin.add_argument("--overwrite", action="store_true", help="send though a file changed on the twin")
    reach.add_argument("--probe", action="store_true", help="on a Slurm login node, or SITE's twin over ssh: one short job "
                       "comparing what a node sees with the login node (paths, file systems, locks, the tools' hashes, the network)")
    reach.add_argument("--probe-wait", type=float, metavar="MIN",
                       help="with --probe: minutes its job may stay pending before it is cancelled (default 15)")
    twin.add_argument("rest", nargs="*", help="with do: the command, after --")
    fetch.add_argument("target", nargs="?", default="", metavar="A[/E[/R]]", help="what to fetch (default everything)")
    for flag, said in (("--library", "the library too, links kept as links"), ("--logs", "the Runs' logs/ too"),
                       ("--plan", "say the size; fetch nothing"), ("--yes", "fetch beyond [sites] retrieve_warn unasked")):
        fetch.add_argument(flag, action="store_true", help=said)
    adopt(commands, "unify", unify_cli.parser(), HELPS["unify"])
    build = commands.add_parser("build", help="compile the work dir's module programs and Rivet plugins (make all)")
    build.add_argument("targets", nargs="*", help="make goals: all (the default), docs, or one source, <path>/<X>.exe or <path>/<x>.so")
    build.add_argument("--framework", action="store_true", help="Heimdall's apps instead (Himinbjorg's apps/)")
    build.add_argument("--tests", action="store_true", help="with --framework: the C++ tests too")
    build.add_argument("--clean", action="store_true", help="empty the build first")
    build.add_argument("--configure", action="store_true", help="probe the toolchain again (rewrite flags.mk)")
    build.add_argument("-j", "--jobs", type=int, metavar="N", help="parallel jobs (default: every core)")
    build.add_argument("--plan", action="store_true", help="say what it would do: what make would do (make -n); build nothing")

    commands.add_parser("stack", help="this machine's stack: heimdall u-env stack build|list|status|doctor [options]", add_help=False)

    helping = commands.add_parser("help", help="a command's help: heimdall help <command>, or <group> [command]")
    helping.add_argument("topic", nargs="*", metavar="command")

    for verb, what in (("refresh", "reload this shell's environment"), ("quit", "leave this shell's environment"),
                       ("cd", "cd to a work dir's folder: heimdall cd ASSIGNMENT [configs|modules|results|records|logs]")):
        commands.add_parser(verb, help=f"{what} (gjallarhorn.sh's shell function)", add_help=False)

    known = commands.add_parser("recognise", help="record work dirs by title, in Himinbjorg's workdirs.toml "
                                                  "(gjallarhorn <title> goes to one)",
                                description="A work dir (or a folder inside one) is recorded under its title, its "
                                            "heimdall.toml's [work] name or else its folder's name; any other folder is "
                                            "searched for work dirs, 4 folders deep, and each is recorded.")
    known.add_argument("path", nargs="?", help="a work dir, or a folder to search below (default: here)")
    known.add_argument("--as", dest="title", metavar="TITLE", help="record the work dir under this title instead")
    asked = known.add_mutually_exclusive_group()
    asked.add_argument("--list", action="store_true", help="every title, its path, and whether it is still a work dir")
    asked.add_argument("--forget", metavar="TITLE", help="take a title out of the record")
    asked.add_argument("--path", dest="path_of", metavar="TITLE", help="print the work dir of TITLE (gjallarhorn asks this)")

    bridge = commands.add_parser("bifrost", help="the environment's packages (conda-forge; -python: PyPI), added, "
                                                 "dropped or shown; --shell: gjallarhorn's block in ~/.bashrc and ~/.zshrc",
                                 description="Added packages are recorded in Himinbjorg's machine.toml "
                                             "([settings] base_packages, base_pypi) and the base is made again (pixi). "
                                             "Also the program `bifrost`.")
    bridge.add_argument("packages", nargs="*", metavar="PACKAGE",
                        help='conda-forge packages ("gsl=2.8", "gsl 2.8.*"), or PyPI ones with -python')
    bridge.add_argument("-python", "--python", action="store_true", help="PyPI packages, by their pip names")
    bridge.add_argument("--drop", action="store_true", help="take the packages out")
    bridge.add_argument("--shell", choices=("install", "remove"),
                        help="write (or take out) gjallarhorn and bifrost in ~/.bashrc and ~/.zshrc")
    bridge.add_argument("--conda", action="store_true",
                        help="-c, -conda: the tools (recipes) ready-made from conda-forge, what they need too")
    bridge.add_argument("--build", action="store_true",
                        help="-b, -build: the tools built here from their recipes; -b@<toolkit>: with its changes")
    bridge.add_argument("--toolkit", metavar="KIT", help=argparse.SUPPRESS)
    bridge.add_argument("--yes", action="store_true", help="switch without asking (it reruns points and rebuilds)")
    bridge.add_argument("--here", action="store_true",
                        help="with -b or -c on a Slurm login node: build on this node, not as a Slurm job")

    images = commands.add_parser("image", help="Apptainer images of Heimdall and a Himinbjorg: list them, or build one",
                                 description="An image (Himinbjorg's images/) holds a clean Heimdall and a Himinbjorg "
                                             "built in it, run by apptainer or singularity. build: ./install.sh's mode i. "
                                             "gjallarhorn --image <name> runs a shell in one; [slurm] image, run's jobs.")
    images.add_argument("action", nargs="?", choices=("list", "build"), default="list")
    images.add_argument("settings", nargs="*", metavar="KEY=VALUE",
                        help="build: packages=@kit (default @primary), cores=N, root_cores=N")
    images.add_argument("--name", default="", help="build: the image's name (default: the toolkit's)")
    images.add_argument("--dirty", action="store_true", help="build: take uncommitted changes as they are")
    images.add_argument("--here", action="store_true", help="build on a Slurm login node: here, not as a Slurm job")

    where = commands.add_parser("where", help="which Heimdall and which work dir this shell sees")
    which = where.add_mutually_exclusive_group()
    which.add_argument("--heimdall", action="store_const", const="heimdall", dest="which", help="only Heimdall's folder")
    which.add_argument("--work", action="store_const", const="work", dest="which", help="only the work dir (exit 2 outside one)")
    return groups.grouped(top, commands)


#: Commands whose arguments go on as they are: to the stack's builder, to the shell function.
PASSED_ON = ("stack", "refresh", "quit", "cd")


def _described(top: argparse.ArgumentParser) -> argparse._SubParsersAction:
    """The commands' subparsers action: each command's description its help said in full (filled by `parser`)."""
    return next(a for a in top._actions if isinstance(a, argparse._SubParsersAction))


def parse(argv: list[str]) -> argparse.Namespace:
    """The command line, with options and positionals in any order (`heimdall run jets --plain pdf`, V54):
    argparse's intermixed parsing does not take subcommands, so the subcommand's own parser reads the rest.
    `--plain` may come anywhere, for any command; an unknown command gets the nearest."""
    top = parser()
    commands = _described(top)
    typed = list(argv)                                             # as typed: a worker's own (V181)
    plain = "--plain" in argv
    argv = [a for a in argv if a != "--plain"]
    if not argv or argv[0] in ("-h", "--help"):
        top.print_help()
        raise SystemExit(0)
    argv, group = groups.ungrouped(argv, commands.helps)
    if argv[0] in PASSED_ON:
        return argparse.Namespace(command=argv[0], rest=argv[1:], plain=plain, group=group)
    if argv[0] not in commands.choices:
        if argv[0].startswith("-"):
            return top.parse_args(argv)
        raise HeimdallError(f"no command '{argv[0]}'", hint=did_you_mean(argv[0], commands.choices)
                            or "heimdall help lists them")
    if argv[0] == "bifrost":                                       # -c, -b, -b@<toolkit> (runner/bifrost.py)
        from core.cli.bifrost import flags
        argv = [argv[0], *flags(argv[1:])]
    groups.refuse_retired(argv[0], argv[1:])
    refuse_inventoried(argv[0], argv[1:])
    args = commands.choices[argv[0]].parse_intermixed_args(argv[1:])
    args.command = argv[0]
    args.group = group
    args.plain = plain                                             # taken out of argv above: no subparser sees it
    args.argv = typed                                              # stored and replayed as typed: always in the group form (V487)
    return args


@functools.cache
def inventory() -> dict:
    """Today's commands and flags, each carried, renamed or refused (`INVENTORY.toml`, round 65 P10d3)."""
    return tomllib.loads(Path(__file__).with_name("INVENTORY.toml").read_text(encoding="utf-8"))


def refuse_inventoried(command: str, rest: list[str]) -> None:
    """A flag of today's `command` that the new tree renamed or refused (INVENTORY.toml), in its argv `rest`, refused
    with its own line, before argparse would say only "unrecognized arguments" (Q4 a)."""
    flags = inventory().get(command, {}).get("flags", {})
    for token in rest[:rest.index("--") if "--" in rest else None]:
        flag = token.split("=", 1)[0]
        said = flags.get(flag, "carried")
        if said.startswith("renamed: "):
            raise HeimdallError(f"{groups.spelled(command)} {flag} is {said.removeprefix('renamed: ')} now",
                                hint=f"heimdall help {command}")
        if said.startswith("refused: "):
            raise HeimdallError(f"{groups.spelled(command)} {flag}: {said.removeprefix('refused: ')}",
                                hint=f"heimdall help {command}")


#: The commands whose flags an errand file's [heimdall] gives (V188): those that read one config.
FLAGGED = ("run", "plot", "status")


#: Options a file never sets: what it would name of itself, or change of itself (its own text does that).
UNFLAGGED = {"overrides", "worker", "configured", "as_configured", "serial_seen", "sweep_member", "help"}


#: What [heimdall] may set (the user, 2026-10-25): switches that say how you like a command to run, and keep.
#: Round 65 (V697): `log_intensity` and `log_packaging` (`intensity`, `packaging` too), how a Run logs, take the place of today's `journal` and `logs`;
#: `queued_to` and `priority` are the local queue's (INVENTORY.toml).
PREFERENCES = ("rerun", "wait", "detach", "plain", "keep", "log_intensity", "log_packaging")


#: Every other option, by its dest, and why a file never sets it: a mode or a target is one command's job, a
#: selection one run's choice, and the study's own settings are [errand]'s keys.
NOT_PREFERENCES = {
    **dict.fromkeys(("plan", "why", "show_config", "cancel", "probe", "probe_wait", "force", "here",
                     "no_wait", "hold", "restat", "redraw", "json", "working", "sync"), ("a mode: what this one command does", "type it on the command line")),
    **dict.fromkeys(("card", "file", "with_file", "targets", "index", "resume", "forget", "dispatch", "on", "out"),
                    ("a target: what this one command acts on", "type it on the command line")),
    **dict.fromkeys(("points", "draw_sets", "stages"),
                    ("a selection: a part of the run, chosen when it is run",
                     "type it on the command line; a run's sets are [errand] draw = [...] or a configuration's draw")),
    "mark": ("the study's own setting", "a configuration's mark key, or [errand] mark = \"...\""),
    "head_to_head": ("the study's own setting", "[ranking] head_to_head = \"<stratum>/<object>\" or \"all\""),
    "via": ("this machine's or work dir's setting: where a run's points run", "[run] with = \"slurm\" in heimdall.toml or machine.toml"),
    "scheduler": ("this machine's or work dir's setting: where a run's points run", "[run] with = \"slurm\" in heimdall.toml or machine.toml"),
    "rerun_since": ("heimdall runs --resume's own", "heimdall runs --resume N gives it"),
    "grand": ("a queue for this one run: the grand queue's slots are shared by every job", "type --queue on the command line"),
    "profile": ("a connection: how this one command reaches the site", "type --via with --on; via's old meaning is [run] with = \"slurm\""),
    **dict.fromkeys(("overwrite", "new_serial", "overwrite_twin"), ("an answer: one run's, to the question its Run asks", "type it on the command line, or answer the question")),
}


@functools.cache
def _options() -> dict[str, dict[str, argparse.Action]]:
    """Each FLAGGED command's options by their names (dest), --plain beside them (every command has it). Built once a
    process, as the parser does not change in one; its callers only read it."""
    commands = _described(parser())
    plain = argparse.Namespace(dest="plain", option_strings=["--plain"], default=False, nargs=0, type=None,
                               const=True, help="plain lines")
    out = {}
    for command in FLAGGED:
        actions = {}
        for a in commands.choices[command]._actions:
            if a.option_strings and a.dest not in UNFLAGGED and a.help != argparse.SUPPRESS:
                for typed in a.option_strings:              # by the option as typed (sets, no-plot), its dest too
                    if typed.startswith("--"):
                        actions[typed[2:].replace("-", "_")] = a
                actions.setdefault(a.dest, a)
        out[command] = {**actions, "plain": actions.get("plain", plain)}
    return out


def _flag_value(action, value, where: str):
    """A [heimdall] value as its option takes it: true/false for a switch, a list for one given many times or
    taking several, else a string (an int for a number)."""
    switch = action.nargs == 0
    many = isinstance(action, argparse._AppendAction) or action.nargs in ("*", "+")
    name = action.option_strings[-1]
    if action.dest == "queued_to" and value is False:      # not queued: a relaunch's, or a -D for this once
        return False
    if switch:
        if not isinstance(value, bool):
            raise HeimdallError(f"{where}: {name} is a switch: true or false", where=where)
        return value if action.const is not False else not value
    if many:
        items = value if isinstance(value, list) else [value]
        if not all(isinstance(v, (str, int, float)) and not isinstance(v, bool) for v in items):
            raise HeimdallError(f"{where}: {name} takes values: a list of them", where=where)
        return [str(v) for v in items]
    if action.type is int:
        if not isinstance(value, int) or isinstance(value, bool):
            raise HeimdallError(f"{where}: {name} takes a whole number", where=where)
        return value
    if isinstance(value, (bool, dict, list)):
        raise HeimdallError(f"{where}: {name} takes one value", where=where)
    return str(value)


def heimdall_flags(table: dict, where: str, command: str | None = None) -> dict[str, tuple]:
    """[heimdall] checked (V188, V190): a key there is an option of a command that reads a config, for every such
    command that has it; [heimdall.<command>] keys that command's own, over those. Only PREFERENCES are taken;
    any other option is refused with why (NOT_PREFERENCES). For `command`: its option name → (value, the option
    as typed). `heimdall utils check` checks every command's."""
    options = _options()
    def dest_of(key: str, known, at: str) -> str:
        """A key is its option's name in snake_case (`queued_to`, `rerun_since`): a dashed one is refused, naming that."""
        if "-" in key and key.replace("-", "_") in known:
            raise HeimdallError(f"{at} {key}: a [heimdall] key is written in snake_case", where=where,
                                hint=f"did you mean '{key.replace('-', '_')}'?")
        return key

    def refused(key: str, dest: str, at: str) -> None:
        """A known option that is not a preference: said, with why (V190)."""
        if dest not in PREFERENCES:
            what, hint = NOT_PREFERENCES.get(dest, ("not a preference", "type it on the command line"))
            raise HeimdallError(f"{at} {key}: {what}, which a file does not set", where=where,
                           hint=f"{hint}; [heimdall] takes {', '.join(PREFERENCES)}")
    def inventoried(key: str, commands: tuple[str, ...], at: str) -> None:
        """A key whose option the new tree renamed or refused (INVENTORY.toml): refused with its line (V697)."""
        flag = "--" + key.replace("_", "-")
        for command in commands:
            said = inventory().get(command, {}).get("flags", {}).get(flag, "carried")
            if said.startswith(("renamed: ", "refused: ")) and key.replace("-", "_") not in options.get(command, {}):
                what = said.removeprefix("refused: ") if said.startswith("refused: ") \
                    else f"it is {said.removeprefix('renamed: ')} now"
                raise HeimdallError(f"{at} {key}: heimdall {command} {flag}: {what}", where=where,
                                    hint=f"[heimdall] takes {', '.join(PREFERENCES)}")
    every = {d for o in options.values() for d in o}
    mine: dict[str, tuple] = {}
    for key, value in table.items():
        if isinstance(value, dict):
            if key not in FLAGGED:
                raise HeimdallError(f"[heimdall.{key}]: no such command reads a config", where=where,
                               hint=did_you_mean(key, FLAGGED) or f"the commands: {', '.join(FLAGGED)}")
            continue
        dest = dest_of(key, every, "[heimdall]")
        if dest not in every:                                   # taken by whichever command has it, else said why not
            inventoried(key, FLAGGED, "[heimdall]")
            raise HeimdallError(f"[heimdall] {key}: no command that reads a config has that option", where=where,
                           hint=did_you_mean(dest, sorted(every)) or "a command's options: heimdall help <command>")
        refused(key, next(o[dest].dest for o in options.values() if dest in o), "[heimdall]")
        for name, actions in options.items():
            if dest in actions:
                value_ = _flag_value(actions[dest], value, f"{where}.{key}")
                if name == command:
                    mine[actions[dest].dest] = (value_, actions[dest].option_strings[-1])
    for name, sub in ((k, v) for k, v in table.items() if isinstance(v, dict)):
        for key, value in sub.items():
            dest = dest_of(key, options[name], f"[heimdall.{name}]")
            inventoried(key, (name,), f"[heimdall.{name}]")
            if dest not in options[name]:
                raise HeimdallError(f"[heimdall.{name}] {key}: heimdall {name} has no such option", where=where,
                               hint=did_you_mean(dest, list(options[name])) or f"heimdall help {name}")
            refused(key, options[name][dest].dest, f"[heimdall.{name}]")
            value_ = _flag_value(options[name][dest], value, f"{where}.{name}.{key}")
            if name == command:
                mine[options[name][dest].dest] = (value_, options[name][dest].option_strings[-1])
    return mine


def config_flags(args) -> list[str]:
    """An errand file's [heimdall] (V188) for the command reading it: each option the command line left unset takes
    the file's value (the command line always wins). The options it set, as they would be typed."""
    values = vars(args)                  # one function for each FLAGGED command: their parsers' options differ
    name = values.get("config")
    targets = args.command in ("plot", "stats") and values.get("targets")
    if targets:                                                                  # an AE's, or a file named as one
        first = targets[0].rstrip("/")
        name = first if first.endswith(".toml") else "/".join(first.split("/")[:2])
    if args.command not in FLAGGED or not isinstance(name, str) or not name:
        return []
    try:
        path = paths.config_file(name)
    except HeimdallError:
        return []
    if path.suffix != ".toml" or not path.is_file():
        return []
    table = configmod.heimdall_table(name, sets=values.get("overrides") or [])
    if not table:
        return []
    options = {a.dest: a for a in _options()[args.command].values()}
    given = []
    for dest, (value, typed) in heimdall_flags(table, f"{path}: [heimdall]", args.command).items():
        action = options[dest]
        if dest == "queued_to" and values.get("worker"):      # read once, by the command typed: a worker
            continue                                                    # waits for the id its argv names, or none
        if values.get(dest, action.default) not in (action.default, None, []):   # the command line said
            continue
        if values.get(dest) == value:
            continue
        setattr(args, dest, value)
        args.from_file = {*values.get("from_file", ()), dest}
        given.append(typed if value is True else f"{typed} {' '.join(map(str, value))}" if isinstance(value, list)
                     else "" if value is False else f"{typed} {value}")
    return [g for g in given if g]
