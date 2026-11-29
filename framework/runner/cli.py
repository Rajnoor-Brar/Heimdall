"""`heimdall run`, `heimdall plot`, `heimdall overlay`, `heimdall watch`, `heimdall check` and the housekeeping commands (`ls`,
`explain`, `status`, `clean`: house.py) (rank 5): argument parsing and the order of events.

doc:everyday. `heimdall build` is handled by the shell dispatcher
(framework/bin/heimdall), which runs make.

Exit codes: 0 every point done (or skipped), 1 a point failed, 2 a config error before anything ran,
6 stopped or paused by the user. Under [errand].sweep_runs (V38), several runs one after another: 6 if one was
stopped or paused, else 1 if any failed (or could not be planned at its turn), else 0.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import shutil
import signal
import subprocess
import time
import tomllib
import sys
from dataclasses import replace
from pathlib import Path

from . import (
    cluster as clustermod, config as configmod, configure as configuremod, doctor as doctormod, execute, house,
    jobqueue, library, measure, overlay, paths, plot, plot_checks, plot_data, plot_figures, plotdoc, progress, record,
    runs, serials, setup as setupmod, stages as stagesmod, statstable, tools)
from . import (
    house_clean, house_explain, house_render, house_status, record_snapshot, runs_recorder, tools_packages,
    tools_point)
from .errors import HeimdallError, did_you_mean
from .request import RunRequest
from . import session, session_jobs, session_plan, session_queue
from .paths import cache_root, find_work, records_root, results_root
from .events import Bus, Hub, connect
from .watch import PlainView, follow_events, follow_file, view
from .stages import drawing, on_document, shown_target, write_documents


def record_options(parser: argparse.ArgumentParser, target_help: str, own=None) -> None:
    """What `log` and `show` take alike: a record's `target`, then (`own` adds them) the command's own options, then `--full`
    and `--attempt`."""
    parser.add_argument("target", metavar="AER[/POINT[/TOOL]]", help=target_help)
    if own is not None:
        own(parser)
    parser.add_argument("--full", action="store_true", help="the whole logs (a job with --logs) instead of the digests")
    parser.add_argument("--attempt", type=int, metavar="N", help="an earlier attempt's logs, from the point's history/")


JOB_HELP = f"a job: {session_jobs.JOB_FORMS}, as heimdall runs lists them"
#: The words of a target (G3), said once: AER one Run, AE an errand's Runs, AE|AER either.
AER_HELP = "a Run, <A>/<E>/<R> (its folder NN_<label>)"
AE_HELP = "<A>/<E>, each of an errand's Runs, or <A>/<E>/across, the errand's own"
TARGETS_HELP = f"{AER_HELP}; or {AE_HELP}"
POINTS_HELP = "only these points: tags, indices, names, globs or quantity=tag, comma-separated"
WATCH_FILE_HELP = "follow a Run's run.jsonl, or a --journal job's status.jsonl, instead"
STOP_HOLD_HELP = "hold the jobs behind it (until heimdall runs --dispatch), instead of letting the next start"
STOP_NO_WAIT_HELP = "ask it to stop and return, without waiting for it to end"


def job_ref(text: str) -> str:
    """The argparse type of every option naming a job (JOB): its form checked, else refused with the forms."""
    text = text.strip()
    if not session_plan.job_form(text):
        raise argparse.ArgumentTypeError(f"'{text}' names no job: {session_jobs.RUN_FORMS}")
    return text


#: `--stages` of plot and stats: a plot document's own stages, the command's one by default.
DOCUMENT_STAGES_HELP = ("these of a plot document's stages, in their order, in place of {own} alone: plot, stats, report "
                        "(comma-separated)")


#: The words each command's --keep takes (paths.KEEP_WORDS are a run's; style is plot's own).
KEEPS = {"run": ("logs", "journal", "work", "cache"), "cluster": ("logs", "journal", "work", "cache"),
         "plot": ("cache", "style"), "stats": ("cache",)}
KEEP_HELP = ("also keep (comma-separated): logs, journal, work (a finished point's whole working folder) on run and "
             "cluster; cache (card checks, the plot stage's working files) on run, cluster, plot and stats; style "
             "(--with's style written into each document) on plot. Also heimdall.toml's and machine.toml's [run] keep")


def add_keep(parser) -> None:
    """--keep WHAT, the one keep, on run, plot, stats and cluster (KEEPS says the words each takes)."""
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

    run = commands.add_parser("run", help="plan and run a configuration")
    run.add_argument("config", help="configs/<A>/<E>[.toml], ./path from the work dir, or a record "
                                    "<A>/<E>/<R> (what it ran with: its snapshot)")
    run.add_argument("configuration", nargs="?", help="overrides [errand].configuration; under [errand].sweep_runs, runs only it")
    run.add_argument("--plan", action="store_true", help="say what it would do: the plan; run nothing")
    run.add_argument("--why", action="store_true",
                     help="for each point that would run, what changed since it last completed; run nothing")
    run.add_argument("--show-config", action="store_true",
                     help="print each configuration's resolved values and where each came from; run nothing")
    run.add_argument("--card", metavar="TOOL", help="with --plan: that tool's card for the first point, each line with "
                                                   "where its value comes from")
    run.add_argument("--points", metavar="SEL", help=POINTS_HELP)
    run.add_argument("--detach", action="store_true",
                     help="start the job in the background and return: heimdall watch follows it, heimdall stop stops it "
                          "(on a terminal, a job started without it leaves on d too)")
    run.add_argument("--worker", metavar="ID", help=argparse.SUPPRESS)       # a detached run's own process (V183)
    run.add_argument("--queued-to", metavar="JOB", type=job_ref,
                     help=f"queue the run in another's queue ({JOB_HELP}), in its last place: it starts, detached, when "
                          "the job it is behind ends (done, failed, stopped or lost; heimdall stop --hold holds it until "
                          "heimdall runs --dispatch)")
    run.add_argument("--priority", action="store_true",
                     help="with --queued-to: in that queue's first place, behind its head (the job that was there "
                          "is then behind this one)")
    run.add_argument("--configured", metavar="ID", help=argparse.SUPPRESS)    # its entry begun at acceptance
    run.add_argument("--overwrite", action="store_true",
                     help="answers the question a Run with other points asks: overwrite it (its points the config has "
                          "not removed, the config's new ones appended)")
    run.add_argument("--new-serial", action="store_true",
                     help="answers the question a Run with other points asks: a new serial, that Run untouched")
    run.add_argument("--serial-seen", metavar="SHA", help=argparse.SUPPRESS)  # the points its Run held, as configured
    run.add_argument("--as-configured", action="store_true", help=argparse.SUPPRESS)   # a record: into it, as configured
    run.add_argument("--sweep-member", metavar="KEY", help=argparse.SUPPRESS)  # one configuration of a sweep's chain
    add_overrides(run)
    run.add_argument("--mark", metavar="NAME",
                     help="mark each Run this job makes or resumes (over the one it has and its "
                          "configuration's mark): a letter or digit, then letters, digits, . _ + -, at most 40")
    run.add_argument("--rerun", action="store_true", help="ignore skip-unchanged; under a serial the file sets, "
                                                          "overwrite points made from other inputs")
    run.add_argument("--rerun-since", type=float, metavar="TIME", dest="rerun_since",
                     help=argparse.SUPPRESS)     # a resumed --rerun job: what completed before TIME runs again
    run.add_argument("--stages", metavar="LIST",
                     help=f"these stages, in their order, in place of the configuration's [errand] stages: {stagesmod.NAMED} "
                          "(comma-separated; skip-unchanged, --rerun to run one again)")
    run.add_argument("--restat", action="store_true",
                     help="the stats stage measures every set again, even one whose inputs are unchanged")
    run.add_argument("--wait", action="store_true",
                     help="a point another session is running: wait for it (default: skip it, naming who runs it)")
    run.add_argument("--journal", action="store_true",
                     help="also write every status event to records/…/status.jsonl (for heimdall watch --file and replay)")
    run.add_argument("--logs", action="store_true",
                     help="keep every tool's whole output in records/…/logs/<point>/<tool>.full.log (its digest, <tool>.log, is always kept)")
    add_keep(run)

    draw = commands.add_parser("plot", help="draw Runs' pages from their plot documents")
    draw.add_argument("targets", nargs="+", metavar="AE|AER",
                      help="a Run <A>/<E>/<R>, <A>/<E> (each of its Runs), <A>/<E>/across (the errand's own), or a "
                           "folder holding a plot.toml")
    draw.add_argument("--with", metavar="FILE", dest="with_file",
                      help="this file's style for the drawing: an errand file's [plot], [stats] and [ranking] as a run of "
                           "the document's configuration writes them, or a plot file's [plot] (configs/<A>/<E>, ./… or /…)")
    draw.add_argument("--sets", metavar="NAMES", dest="draw_sets",
                      help="draw these sets only (comma-separated; default: the document's [plot].draw, else every set); "
                           "points=SEL, last, is a set of those points, in SEL's order, in the folder points/")
    draw.add_argument("--points", metavar="SEL", help=POINTS_HELP)
    draw.add_argument("--plan", action="store_true",
                      help="say each set's page cells and their curves, from the complete points; draw nothing; "
                           "with --keep style: what would change, written nowhere")
    draw.add_argument("--stages", metavar="LIST", help=DOCUMENT_STAGES_HELP.format(own="plot"))
    draw.add_argument("--restat", action="store_true", dest="restat",
                      help="measure every set again, even one whose inputs are unchanged since it was last measured")
    draw.add_argument("--head-to-head", metavar="PAGE|all", dest="head_to_head",
                      help="the summary plays this page's curves pairwise (\"<cell>/<object>\", a page's name, or all), over [ranking].head_to_head")
    add_keep(draw)
    draw.add_argument("--detach", action="store_true",
                      help="draw in the background: configured here, then a job of its own (heimdall runs lists it, "
                           "heimdall watch follows it); on a terminal a drawing is such a job anyway, followed here")
    draw.add_argument("--worker", metavar="ID", help=argparse.SUPPRESS)      # a plot job's own process

    measuring = commands.add_parser("stats", help="measure Runs' statistics from their plot documents, drawing no page")
    measuring.add_argument("targets", nargs="+", metavar="AE|AER",
                           help="a Run <A>/<E>/<R>, <A>/<E> (each of its Runs), <A>/<E>/across (the errand's own), or a "
                                "folder holding a plot.toml")
    measuring.add_argument("--sets", metavar="NAMES", dest="draw_sets",
                           help="measure these sets only (comma-separated; default: [stats].sets, else [plot].draw, else every set)")
    measuring.add_argument("--stages", metavar="LIST", help=DOCUMENT_STAGES_HELP.format(own="stats"))
    measuring.add_argument("--restat", action="store_true",
                           help="measure every set again, even one whose inputs are unchanged since it was last measured")
    measuring.add_argument("--plan", action="store_true", help="say each set, and whether it is kept or measured; read nothing")
    measuring.add_argument("--head-to-head", metavar="PAGE|all", dest="head_to_head",
                           help="the summary plays this page's curves pairwise (\"<cell>/<object>\", a page's name, or all), over [ranking].head_to_head")
    measuring.add_argument("--detach", action="store_true",
                           help="measure in the background: a job of its own (heimdall runs lists it, heimdall watch follows it)")
    add_keep(measuring)
    measuring.add_argument("--worker", metavar="ID", help=argparse.SUPPRESS)      # a stats job's own process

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
                       help="play this page's curves pairwise (\"<cell>/<object>\", a page's name, or all), over [ranking].head_to_head")
    ranks.add_argument("--detail", action="store_true", help="each point's metric values too ([ranking].detail)")
    ranks.add_argument("--method", action="store_true", help="each table's whole record of how its numbers were made, and no table")
    ranks.add_argument("--json", action="store_true", help="the same numbers as JSON")

    overlay = commands.add_parser("overlay", help="overlay any YODA/ROOT files through Paint, with no errand file")
    overlay.add_argument("files", nargs="+", metavar="FILE", help="YODA (.yoda, .yoda.gz) or ROOT files")
    overlay.add_argument("-o", "--output", help="where the pages go (default results/plots/<first file>)")
    overlay.add_argument("--labels", help="legend labels, comma-separated, one per file")
    overlay.add_argument("--objects", nargs="+", default=[], metavar="GLOB", help="only these YODA paths")
    overlay.add_argument("--formats", default="pdf,png", help="pdf, png, svg, eps (default pdf,png)")
    overlay.add_argument("--ratio", action="store_true", help="a ratio panel against the first curve")
    overlay.add_argument("--style", metavar="FILE", help="a style file over src/Apps/Paint/base.toml")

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
                          help="its statistics play this page's curves pairwise (\"<cell>/<object>\", a page's name, or all)")

    listing = commands.add_parser("ls", help="every config and its configurations")
    listing.add_argument("assignment", nargs="?", help="only this assignment's errand files")
    listing.add_argument("--json", action="store_true", help="the rows as JSON: one object per row, keyed by the columns")

    explain = commands.add_parser("explain", help="a key of an errand file: its type, default and meaning (the schema's)")
    explain.add_argument("key", help="e.g. plot.y_gutter, errand.events, cfgs.pdf.threads, quantities.<q>.points, rivet.analyses")

    commands.add_parser("context", help="what an AI working in a work dir needs first: the model, a whole errand file, commands, where to read more")

    documents = commands.add_parser("docs", help="the docs as one searchable page: settings, pages by reader, their graph")
    documents.add_argument("--drift", action="store_true", help="instead: pages whose code changed since the docs were last "
                                                                "crystallised, with no live doc naming them")
    documents.add_argument("--no-open", action="store_true", help="build it and print where, without opening a browser")

    state = commands.add_parser("status", help="each configuration's points: complete, stale, running, failed or stopped "
                                                "(when, and why), incomplete or to run; its events, seeds and tools")
    state.add_argument("config", nargs="?", metavar="CONFIG|AER", help=f"one errand file, or {AER_HELP} (default: every errand file)")
    state.add_argument("configuration", nargs="?", help="one configuration of it")
    add_overrides(state)
    state.add_argument("--json", action="store_true", help="the rows as JSON: one object per row, keyed by the columns")

    again = commands.add_parser("reproduce", help="run a finished point again, from its provenance, beside it")
    again.add_argument("provenance", help="records/…/<point>/provenance.json")
    again.add_argument("--anyway", action="store_true", help="run it even though the setup changed since")

    clean = commands.add_parser("clean", help="remove what the runner made and no plan uses: working folders (records/…/logs/) and .cache/ (a point's records with --records)")
    clean.add_argument("config", nargs="?", help="one config (default: every config, and the unused caches)")
    clean.add_argument("--plan", action="store_true", help="say what it would do: what it would remove; remove nothing")
    add_overrides(clean)
    clean.add_argument("--yes", action="store_true", help="delete without asking")
    clean.add_argument("--records", action="store_true",
                       help="also the records no plan has (provenance, identities, completion): asked for even with --yes")

    check = commands.add_parser("check", help="check errand files: every configuration loaded, validated and planned")
    check.add_argument("configs", nargs="*", metavar="CONFIG",
                       help="configs to check (default: every configs/<A>/*.toml with an [errand])")
    add_overrides(check)

    watch = commands.add_parser("watch", help="heimdall runs -w [JOB]: attach the live view to a running job")
    watch.add_argument("job", nargs="?", type=job_ref, metavar="JOB",
                       help=f"the running job to watch ({JOB_HELP}; default: the latest job)")
    watch.add_argument("--file", metavar="EVENTS.JSONL", help=WATCH_FILE_HELP)

    listed = commands.add_parser("runs", allow_abbrev=False,       # --1 is no --10
                                 help="the current list: the live, queued, held and paused jobs, each with its index [N]; with --5, --10, --20 or --50 "
                                      "the latest jobs, with --week or --month jobs of the last 7 or 28 days")
    run_limits = listed.add_mutually_exclusive_group()
    for limit in (5, 10, 20, 50):
        run_limits.add_argument(f"--{limit}", dest="limit", action="store_const", const=limit,
                                help=f"show the latest {limit} jobs, including ended ones")
    run_limits.add_argument("--week", dest="days", action="store_const", const=7,
                            help="show all jobs from the last 7 days")
    run_limits.add_argument("--month", dest="days", action="store_const", const=28,
                            help="show all jobs from the last 28 days")
    run_limits.add_argument("-w", "--watch", nargs="?", const=True, type=job_ref, metavar="JOB",   # True: none named
                            help="attach the live view to a running job (default: the latest job); with --file, a file's "
                                 "events instead")
    run_limits.add_argument("-s", "--stop", nargs="?", const=True, type=job_ref, metavar="JOB",
                            help="stop a running job as s in its view does (default: your only running job in this work dir): its "
                                 "points end cleanly, a rerun resumes; a second stop kills its tools at once")
    run_limits.add_argument("--resume", metavar="JOB", type=job_ref,
                            help="resume a paused job: its own command again, detached, in its work dir and "
                                 "checkout (its complete points skipped)")
    run_limits.add_argument("--forget", metavar="JOB", type=job_ref,
                            help="drop a paused job from the current list (its entry is kept)")
    run_limits.add_argument("--cancel", metavar="JOB", type=job_ref,
                            help="end a queued or held job unrun: it leaves its queue, and the job behind it is "
                                 "then behind the one it was behind")
    run_limits.add_argument("--dispatch", metavar="JOB", type=job_ref,
                            help="start a queued or held job now, before its turn: it heads a queue of its own, the jobs "
                                 "behind it following it")
    run_limits.add_argument("--prioritise", metavar="JOB", type=job_ref,
                            help="move a queued or held job to its queue's first place, behind its "
                                 "head: the jobs it passes are then behind it")
    run_limits.add_argument("--again", metavar="JOB", type=job_ref,
                            help="run a failed, stopped or lost run's own command again, detached, from its records' "
                                 "config snapshot (its complete points skipped); not a running or paused one")
    run_limits.add_argument("--resume-queue", metavar="JOB", type=job_ref,
                            help="relaunch the lost jobs of this job's queue, in their places, each behind the "
                                 "one before it, each from its Run's config/: what was configured")
    run_limits.add_argument("-i", "--index", metavar="JOB", type=job_ref,
                            help="a job's block, and on a terminal a prompt of what "
                                 "to do with it: watch, stop, resume, run again, forget (the word typed to confirm)")
    run_limits.add_argument("--jobs", nargs=2, metavar=("JOB", "M"),
                            help="change a running job's points at once to M, while it runs (never stops a running "
                                 "point; lowering waits for them to end)")
    listed.add_argument("--file", metavar="EVENTS.JSONL", help="with -w: " + WATCH_FILE_HELP)
    listed.add_argument("--hold", action="store_true", help="with -s: " + STOP_HOLD_HELP)
    listed.add_argument("--no-wait", action="store_true", help="with -s: " + STOP_NO_WAIT_HELP)
    listed.add_argument("--state", metavar="S[,S]", help="only the runs at these stages or in these states (live: every stage): "
                        + ", ".join(runs.STAGES + runs.STATES))
    listed.add_argument("--plots", action="store_true",
                        help="with --5 … --month: the finished heimdall plot jobs too (a live one is always in the current list)")
    listed.add_argument("--json", action="store_true", help="the listed runs as JSON: one object per run, keyed by the columns")

    marked = commands.add_parser("mark", help="a Run's mark and labels: show them, set them (word, or key=value; key= removes), or --clear them")
    marked.add_argument("target", metavar="AER", help=f"{AER_HELP}, or a path under records/ or results/")
    marked.add_argument("words", nargs="*", metavar="WORD", help="a mark to give it (a letter or digit, then letters, digits, . _ + -, at most 40), "
                                                                 "or key=value: a label an across page can draw as @key (key= removes it)")
    marked.add_argument("--clear", action="store_true", help="remove its mark and labels")

    logged = commands.add_parser("log", help="a record's own account, a point's attempts and logs, or a tool's log")
    record_options(logged, "a record, <A>/<E>/<R>, then a point and a tool, or a path under records/", own=lambda p: (
        p.add_argument("--run", type=int, metavar="N", help="the Nth run before the last (1: the one before), from the "
                                                            "record's log/, which keeps [run] log.runs of them")))

    shown = commands.add_parser("show", help="what a Run, a point or a tool did, read from its record: identity, seed, tools, "
                                              "cross section, products, attempts")
    record_options(shown, "a Run, <A>/<E>/<R>, then a point and a tool, or a path under records/", own=lambda p: (
        p.add_argument("--parts", action="store_true", help="a point's identity parts too (what its identity hashes)"),
        p.add_argument("--json", action="store_true", help="the view as JSON"),
        p.add_argument("--log", action="store_true", help="the logs, as heimdall log prints them (--full and --attempt imply it)")))

    pool = commands.add_parser("library", help="the points library: list its points, verify them, prune the unlinked, adopt a Run's points")
    pool.add_argument("action", choices=["list", "verify", "prune", "adopt"],
                      help="list: its points and who links them; verify: complete for their keys, links resolve (reports only); "
                           "prune: the unlinked points (a dry run unless --yes); adopt: a Run's complete points into it (a dry run unless --yes)")
    pool.add_argument("scope", nargs="?", default="", metavar="A|AER",
                      help="an Assignment (list, verify, prune: default every one), or for adopt the Run <A>/<E>/<R>")
    pool.add_argument("--yes", action="store_true", help="prune and adopt: do it (without it they only say what they would do)")
    pool.add_argument("--plan", action="store_true", help="prune and adopt: say what they would do (the default); do nothing")
    pool.add_argument("--duplicates", action="store_true", help="prune: also the <name>.adopted-duplicate folders adopt kept")
    pool.add_argument("--json", action="store_true", help="list: the entries as JSON, one object per entry")

    compared = commands.add_parser("diff", help="what two Runs of one Errand did differently: the config each ran with, and each "
                                                 "point's identity parts, tool by tool")
    compared.add_argument("first", metavar="AER", help=AER_HELP)
    compared.add_argument("second", metavar="AER", help="the other Run of it: <A>/<E>/<R2>, or its folder <R2> alone")
    compared.add_argument("--points", metavar="SEL", help="these points only (names or globs, comma-separated)")
    compared.add_argument("--full", action="store_true", help="every line of a file's or a point's difference")
    compared.add_argument("--json", action="store_true", help="the same as JSON")

    stop = commands.add_parser("stop", help="heimdall runs -s [JOB]: stop a running job as s in its view does: its points end "
                                            "cleanly, a rerun resumes (a second stop kills its tools at once)")
    stop.add_argument("job", nargs="?", type=job_ref, metavar="JOB",
                      help=f"the running job to stop ({JOB_HELP}; default: your only running job in this work dir)")
    stop.add_argument("--no-wait", action="store_true", help=STOP_NO_WAIT_HELP)
    stop.add_argument("--hold", action="store_true", help=STOP_HOLD_HELP)

    batch = commands.add_parser("cluster", help="run a configuration as Slurm jobs (sbatch): a pre job, a point per array task, a finish job")
    batch.add_argument("config", help="the errand file, as heimdall run names it")
    batch.add_argument("configuration", nargs="?", help="overrides [errand].configuration; under [errand].sweep_runs, submits only it")
    batch.add_argument("--points", metavar="SEL", help=POINTS_HELP)
    add_overrides(batch)
    add_keep(batch)
    batch.add_argument("--rerun", action="store_true", help="submit complete points too, and rerun them")
    what = batch.add_mutually_exclusive_group()
    what.add_argument("--plan", action="store_true", help="say what it would do: write the job scripts and print the sbatch lines; submit nothing")
    what.add_argument("--status", action="store_true", help="the latest submission: each point's state (sacct, squeue)")
    what.add_argument("--cancel", action="store_true", help="scancel the latest submission's jobs")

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


    folders_ = commands.add_parser("tools", help="every tool folder: the work dir's tools/, Himinbjorg's, Heimdall's",
                                   description="Each tool folder by name, nearest first: a work dir's tools/<name>/, the "
                                               "Himinbjorg's tools/<name>/, Heimdall's framework/tools/<name>/. A nearer "
                                               "folder replaces a farther one, or, with extends = \"<name>\" in its "
                                               "tool.toml, is laid over it. `heimdall tools <name>`: one folder in full; "
                                               "`heimdall tools new <name> --from <tool>`: a folder in this work dir's tools/.")
    folders_.add_argument("what", nargs="*", metavar="NAME | new NAME", help="a folder to show, or new and a folder to make")
    folders_.add_argument("--json", action="store_true", help="the rows as JSON: one object per row, keyed by the columns")
    folders_.add_argument("--package", action="append", default=[], metavar="RECIPE",
                          help="heimdall tools new: a recipe the tool runs ([tool] packages; again for more)")
    folders_.add_argument("--runs", default="", metavar="COMMAND", help="heimdall tools new: its program ([tool] executable)")
    folders_.add_argument("--from", dest="source", help="heimdall tools new: the folder it starts from (exec, module: a copy; "
                                                        "any other: extends it)")

    build = commands.add_parser("build", help="compile the work dir's module programs and Rivet plugins (make all)")
    build.add_argument("targets", nargs="*", help="make goals: all (the default), docs, or one source, <path>/<X>.exe or <path>/<x>.so")
    build.add_argument("--framework", action="store_true", help="Heimdall's apps instead (framework/Apps/)")
    build.add_argument("--tests", action="store_true", help="with --framework: the C++ tests too")
    build.add_argument("--clean", action="store_true", help="empty the build first")
    build.add_argument("--configure", action="store_true", help="probe the toolchain again (rewrite flags.mk)")
    build.add_argument("-j", "--jobs", type=int, metavar="N", help="parallel jobs (default: every core)")
    build.add_argument("--plan", action="store_true", help="say what it would do: what make would do (make -n); build nothing")

    commands.add_parser("stack", help="this machine's stack: heimdall stack build|list|status|doctor [options]", add_help=False)

    helping = commands.add_parser("help", help="a command's help: heimdall help <command>")
    helping.add_argument("topic", nargs="?", metavar="command")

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

    images = commands.add_parser("image", help="Apptainer images of Heimdall and a Himinbjorg: list them, or build one",
                                 description="An image holds a clean copy of this Heimdall and a Himinbjorg built "
                                             "inside it; it lives in Himinbjorg's images/. The runtime is the "
                                             "system's (apptainer, or singularity). gjallarhorn --image <name> [title] "
                                             "runs a shell in one; [cluster] image runs heimdall cluster's jobs in one.")
    images.add_argument("action", nargs="?", choices=("list", "build"), default="list")
    images.add_argument("settings", nargs="*", metavar="KEY=VALUE",
                        help="build: packages=@kit (default @primary), cores=N, root_cores=N")
    images.add_argument("--name", default="", help="build: the image's name (default: the toolkit's)")
    images.add_argument("--dirty", action="store_true", help="build: take uncommitted changes as they are")

    where = commands.add_parser("where", help="which Heimdall and which work dir this shell sees")
    which = where.add_mutually_exclusive_group()
    which.add_argument("--heimdall", action="store_const", const="heimdall", dest="which", help="only Heimdall's folder")
    which.add_argument("--work", action="store_const", const="work", dest="which", help="only the work dir (exit 2 outside one)")
    for name, each in commands.choices.items():
        each.set_defaults(handler=HANDLERS[name])
    return top


def narrowed_by(args) -> str | None:
    """What narrowed a drawing to less than its document: the first of --sets, --points given."""
    for dest, flag in (("draw_sets", "--sets"), ("points", "--points")):
        if getattr(args, dest, None):                 # plot's and stats' parsers: stats has no --points
            return flag
    return None


def _ask_keep(args) -> None:
    """The command's keep words (--keep, --logs, --journal), for this process (paths.keep; V149). A word its command
    does not take is refused, naming the commands that do; style is plot's alone, never a run's keep."""
    owned = KEEPS.get(args.command, ())                # a command that keeps nothing asks for nothing
    words = sorted(kept_words(args)) if owned else []
    if words:
        for word in words:
            if word not in KEEPS[args.command] and word in {w for ws in KEEPS.values() for w in ws}:
                owners = [c for c, ws in KEEPS.items() if word in ws]
                raise HeimdallError(f"--keep {word} is {' and '.join(owners)}'s", hint=f"--keep takes, on {args.command}: "
                                    + ", ".join(KEEPS[args.command]))
    run = args.command == "run"                        # --logs and --journal: run's shorthands
    paths.ask_keep([w for w in words if w != "style"] + ["logs"] * bool(run and args.logs) + ["journal"] * bool(run and args.journal))


def opened(args, *, as_configured: bool = False) -> Path | None:
    """A record named where a config goes (V158): `heimdall run|plot|status <A>/<E>/<R>`, or a path into
    records/ or results/. Its snapshot is read: its config, its configuration, its -D overrides (yours after
    them), with configs/ at records/<A>/<E>/<R>/config/ for the command, so its imports and cards are the ones it
    ran with; `--as-configured` (a cluster job's) plans into that Run as a worker does (`args.into`, build_plans).
    Returns the record, or None for a config."""
    found = record_snapshot.record_of(args.config)
    if found is None:
        if as_configured:
            raise HeimdallError("--as-configured runs a Run as configuration recorded it: name the Run, <A>/<E>/<R>")
        return None
    snap = record_snapshot.read_snapshot(found)
    if as_configured:                             # a cluster job: into this Run, each point as its point.toml says
        args.into = found
    rel = found.relative_to(records_root())
    if args.configuration and args.configuration != snap["configuration"]:
        raise HeimdallError(f"the record {rel} is configuration '{snap['configuration']}', not '{args.configuration}'",
                       hint=f"leave the configuration out: heimdall {args.command} {rel}")
    os.environ[paths.CONFIGS_VAR] = str(found / "config")
    args.config, args.configuration = snap["config"], snap["configuration"]
    args.overrides = [*snap.get("sets", []), *args.overrides]
    args.record = found
    print(f"record {rel}: {snap['config']} · {snap['configuration']} as it ran ({found / 'config'})", file=sys.stderr)
    return found


def cmd_run(args) -> int:
    """One run; or, under [errand].sweep_runs, every swept configuration as a run of its own, one after
    another (V38). Each is exactly `heimdall run CONFIG <cfg>`, after a `run NN - <title> -` line. All are
    planned before the first starts, so a config error anywhere exits 2 with nothing run; one is
    planned again at its turn only if the TOML was edited meanwhile, so edits still count. A failed run leaves the next to
    start; a stop or a pause starts no more. On a terminal, and with --detach, the run is a worker of its own, which
    this process follows (or leaves) (V183)."""
    _ask_keep(args)
    request = RunRequest.of(args)
    resumes = os.environ.pop(runs.RESUMES_VAR, "") if request.worker else ""
    try:
        return session.run_command(request)
    except HeimdallError:                    # it never ran: the pause it resumed stays live
        if resumes:
            runs.update(resumes, resumed_by=None, resumed=None)
        raise


def stop_named(job: str | None, hold: bool = False, wait: bool = True) -> int:
    """`heimdall runs -s [JOB]`, `heimdall stop [JOB]` (V183): a running job of yours asked to stop, as s in its view does (its
    points end cleanly, partial outputs kept, a rerun resumes), then waited for (Ctrl-C leaves the waiting). Without
    a JOB: your only running job in this work dir."""
    if job:
        return stop_job(*job_at(job, "stopped"), hold, wait)
    work = find_work()
    if work is None:
        raise HeimdallError("stop which job? outside a work dir, name it", hint="heimdall stop JOB (heimdall runs lists them)")
    here = house_status.runs_here(work)
    found = [(n, h) for n, h in house_status.live_runs() if h in here]
    if not found:
        cluster = next((e for e in runs.entries() if e.cluster and runs.state_of(e).word == "submitted"), None)
        raise HeimdallError("no running job to stop in this work dir",
                            hint=(f"its cluster jobs: heimdall cluster {cluster.config} {cluster.configuration or ''} --cancel"
                                  if cluster else "heimdall runs lists what runs"))
    if len(found) > 1:
        raise HeimdallError(f"{len(found)} jobs run in this work dir: " + "; ".join(
            f"pid:{h.get('pid')} {Path(h.get('config', '')).stem} · {', '.join(h.get('configurations', []))}" for _, h in found),
            hint="name one: heimdall stop pid:N")
    hello = found[0][1]
    return stop_job(runs.entry(hello["id"]) if hello.get("id") else None, found[0], hold, wait)


def stop_job(stopped: runs.RunEntry | None, found: tuple, hold: bool, wait: bool) -> int:
    """A resolved running job, its entry (None: a socket without one) and its watch socket (house_status.live_runs' (name,
    hello)), asked to stop (SIGINT); `hold`: the jobs queued after it held first; `wait`: waited for until it ends
    (Ctrl-C leaves the waiting). The watch sockets are not asked again."""
    _, hello = found
    session_jobs.refuse_unreachable(stopped, stopped.id if stopped is not None else f"pid {hello.get('pid')}", hello)
    if stopped is not None and runs.state_of(stopped).word in ("queued", "held"):
        raise HeimdallError(f"{stopped.id} is {runs.state_of(stopped).word}: a queued job is cancelled, not stopped",
                            hint=f"heimdall runs --cancel {stopped.id}")
    pid = hello["pid"]
    held = jobqueue.followers_of(stopped.id) if stopped is not None and hold else []
    for follower in held:                                   # asked before the signal: none takes its turn meanwhile
        jobqueue.ask_hold(follower)
    os.kill(pid, signal.SIGINT)
    what = f"{Path(hello.get('config', '')).stem} · {', '.join(hello.get('configurations', []))}"
    print(f"stopping pid {pid}: {what} (a first stop lets its points end cleanly, a second kills its tools at once; "
          f"heimdall watch pid:{pid} shows it)")
    if held:
        print("held until heimdall runs --dispatch: " + ", ".join(f.id for f in held))
    if not wait:
        return 0
    try:
        while not runs.ended(pid):
            time.sleep(0.25)
    except KeyboardInterrupt:
        print(f"no longer waiting; it is still stopping (heimdall runs)")
        return 0
    entry = runs.entry(hello["id"]) if hello.get("id") else None
    print(f"stopped: {runs.state(entry)}" if entry else "it has ended")
    return 0


CLUSTER_LIBRARY = ("library: points are pooled under a file lock (flock); on a cluster file system that does not share locks "
                   "between nodes, two tasks may fill one entry (see the guide's housekeeping page)")


def cmd_cluster(args) -> int:
    """`heimdall cluster` (V114): each configuration (every swept one under [errand].sweep_runs) configured as heimdall
    run configures it (every refusal first), then accepted (its config/ and its entry, configure.commit) and submitted,
    its jobs executing the Run as configured; or its latest submission's state shown, or cancelled (runner/cluster.py)."""
    errand = configmod.load(args.config, sets=args.overrides)
    keys = errand.runs(args.configuration)
    submits = not (args.status or args.cancel)
    whole = replace(RunRequest.of(args), stages=None)     # planned as configured: every stage

    def plan(given, key: str, alone: bool):
        planned = session_plan.build_plans(whole, key, ask=submits and not args.plan)
        if submits:                                     # every refusal before anything is written or submitted
            session_plan.refuse_overwrites(planned, whole)
            clustermod.refusals(planned, args)
        return planned

    try:
        configured = configuremod.configure(whole, errand, keys, plan=plan, say=submits)
    except serials.Cancelled as cancelled:              # q to its question: nothing is submitted
        print(cancelled.message)
        return 0
    planned = {each.key: each.planned for each in configured}
    code = 0
    if submits and any(planned[key].configuration.library for key in keys):
        print(CLUSTER_LIBRARY)
    for number, each in enumerate(configured, 1):
        key = each.key
        if number > 1:
            print()
        if args.status:
            code = max(code, clustermod.status(planned[key]))
        elif args.cancel:
            code = max(code, clustermod.cancel(planned[key]))
        else:
            for note in session_plan.notes_of(planned[key].plans):
                print(f"note: {note}")
            for warning in tools_packages.meta_notes(errand):
                print(f"warning: {warning}")
            if not args.plan:       # accepted: its config/ and its entry, before its jobs run
                configuremod.commit([each], [clustermod.entry_fields(planned[key])])
            try:
                code = max(code, clustermod.submit(planned[key], args, entry=each.id))
            except HeimdallError as error:
                if each.id:
                    runs.finish(each.id, 2, f"not submitted: {error.message}")
                raise
    return code


def cmd_overlay(args) -> int:
    """`heimdall overlay FILE…` (V74, was `heimdall plot FILE…`): any YODA/ROOT files overlaid through Paint."""
    bad = [f for f in args.files if not overlay.is_plot_file(f)]
    if bad:
        raise HeimdallError(f"{bad[0]} is not a YODA or ROOT file", hint="heimdall overlay takes files ending .yoda, .yoda.gz "
                                                                   "or .root; a configuration's pages: heimdall plot CONFIG")
    formats = [f.strip() for f in args.formats.split(",") if f.strip()]
    wrong = [f for f in formats if f not in plot_figures.FORMATS]
    if wrong:
        raise HeimdallError(f"format '{wrong[0]}' is not one of {', '.join(plot_figures.FORMATS)}")
    labels = [x.strip() for x in args.labels.split(",")] if args.labels else None
    return 1 if overlay.files(args.files, Path(args.output) if args.output else None, labels=labels,
                           objects=args.objects, formats=formats, ratio=args.ratio, style=args.style) else 0


def cmd_report(args) -> int:
    """`heimdall report [RECIPE.toml] [SOURCE…]` (V207, V209): a recipe and its sources, or sources alone (one
    folder's report.toml, else the default), resolved into sections of figures and statistics and built where
    results/ has them; --list says them, --init writes a recipe once."""
    from . import report_plan, report_sources
    from . import report as reportmod
    from .paths import configs_root
    if args.init:
        name = args.names[0] if len(args.names) == 1 else ""
        if not name.endswith(".toml") or name.count("/") != 1 or name.startswith(("./", "/")):
            raise HeimdallError("--init writes a recipe under configs/: name it, <A>/<E>.toml",
                           hint=f"heimdall report eic/weekly.toml --init {args.init}")
        target = configs_root() / name
        if target.exists():
            raise HeimdallError(f"{target} is there already", hint="--init writes a recipe once: edit it, or name another")
        (source, *_) = report_sources.sources([args.init], "--init")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(report_plan.starter(name, source), encoding="utf-8")
        print(f"report: wrote {target}")
        return 0
    first, rest = (args.names[0], args.names[1:]) if args.names else (None, [])
    names = document_stages(args) if args.stages else frozenset({"report"})
    if names - {"report"}:                                  # --stages: the sources' own stages first, in order
        if args.plan:
            raise HeimdallError("--plan builds nothing, and --stages runs stages", hint="leave one out")
        failed = 0
        for target in plot_documents([n for n in args.names if not n.endswith(".toml")]):
            doc, configuration, members = plotdoc.load(target)
            failed += on_document(doc, target, configuration, members, progress.Reporter(print), names - {"report"})
        if failed or "report" not in names:
            return 1 if failed else 0
    plan = report_plan.planned(first, rest, Path(args.output).resolve() if args.output else None)
    if args.plan:
        for line in report_plan.listing(plan):
            print(line)
        return 0
    reportmod.build(plan)
    return 0


def cmd_plot(args) -> int:
    """`heimdall plot AE|AER… [--with FILE] [--keep style] [--stages S]` (doc:plots): the plot stage of each plot
    document the targets name (plot_documents), from records alone (no tool planned, no stack beyond Paint).
    `--with FILE`: FILE's style for this drawing (plotdoc.restyled), written into the documents with `--keep style`;
    `--points`: the members every set draws; `--plan`: the sets' cells (with --keep style: what would change), nothing drawn. On a
    terminal, or with --detach, a job of its own."""
    keeping = "style" in kept_words(args)
    if keeping and not args.with_file:
        raise HeimdallError("--keep style keeps a --with file's style", hint="heimdall plot <A>/<E> --with <A>/<E> --keep style")
    worker = args.worker
    if args.detach and not worker and args.plan:
        raise HeimdallError("--detach starts a drawing in the background, and --plan draws nothing", hint="leave --detach out")
    if worker:
        return plot_worker(args, worker)
    if keeping and keep_styles(args):
        return 1
    if not args.plan and (args.detach or session_queue.live(args)):
        targets = plot_configured(args)                    # configuration: every refusal here, before a worker
        return plot_job(args, targets, attach=not args.detach)
    if document_stages(args) == {"stats"}:
        return stats_here(args, print, lambda target: progress.Reporter(print, stage="measuring"))
    return plot_here(args, print, lambda target: progress.Reporter(print))


def kept_words(args) -> set[str]:
    """`--keep`'s words, comma-separated or given again."""
    return {w.strip() for given in args.keep or [] for w in given.split(",") if w.strip()}


def keep_styles(args) -> int:
    """`--keep style`: each target's document given --with's style (plotdoc.keep_style), what each Run knows left as
    it is; a document FILE cannot style is left, and said. With --plan, what would change, written nowhere. The
    documents left (then nothing is drawn)."""
    left = 0
    for target in plot_documents(args.targets):
        new = plotdoc.restyled(target, args.with_file)
        shown = shown_target(target)
        if new.left:
            print(f"left    {shown}: {new.left}")
            left += 1
        elif not new.changed:
            print(f"same    {shown}")
        else:
            print(f"{'would keep' if args.plan else 'kept   '} {shown}: {', '.join(new.changed)}")
            if not args.plan:
                plotdoc.keep_style(target, new)
    if left:
        print(f"{left} left: nothing drawn")
    return left


def plot_targets(args) -> list[Path]:
    """The plot documents a `heimdall plot` draws, or a `heimdall stats` measures: those its targets name."""
    return plot_documents(args.targets)


def plot_configured(args) -> list[Path]:
    """A plot job's configuration (doc:run-flow), in the command typed: each document loaded and checked as its drawing
    checks it (its [plot], its figures, its texts) and its lock tried and let go, so a refusal comes before any worker
    starts. The documents."""
    targets = plot_targets(args)
    picked = [s.strip() for s in args.draw_sets.split(",") if s.strip()] if args.draw_sets else None
    for target in targets:
        doc, configuration, members = plotdoc.load(target)
        if document_stages(args) == {"stats"}:
            if doc.plot:
                plot_checks.validate(doc)
                plot_checks.check_figures(measure.measured(doc, picked), configuration)
        else:
            doc = _narrowed(args, doc, target)
            if not doc.plot:
                raise HeimdallError(f"{target} has no [plot] table", hint=NO_PLOT)
            plot_checks.validate(doc)
            plot_checks.check_figures(doc, configuration)
            plot_checks.check_texts(doc, members)
        with drawing(target):                               # being drawn now: refused here, not in the worker
            pass
    return targets


#: A document with no [plot]: the way on.
NO_PLOT = "its config had none when it ran: add [plot] there and take it with --with <config> --keep style, or edit [plot] here"


def _narrowed(args, doc, target: Path):
    """A document as this drawing draws it: --with's style (unless --keep style wrote it), --sets' sets (`points=SEL`,
    last, a set of those points in SEL's order, V159)."""
    if getattr(args, "with_file", None) and "style" not in kept_words(args):    # plot's --with; stats has none
        new = plotdoc.restyled(target, args.with_file)
        if new.left:
            raise HeimdallError(f"--with {args.with_file}: {new.left}", where=str(target))
        doc.plot, doc.stats = dict(new.plot), dict(new.stats)
        if new.ranking is not None:
            doc.ranking = dict(new.ranking)
    if args.draw_sets and doc.plot:            # V167: these sets of the document's
        named, _, selection = args.draw_sets.partition("points=")
        drawn = [s.strip() for s in named.split(",") if s.strip()]
        if _ or selection:                                       # V159: a set of these points, from the command line
            picked = [int(x) if x.strip().isdigit() else x.strip() for x in selection.split(",") if x.strip()]
            if not picked:
                raise HeimdallError("--sets points=SEL names no point", hint="--sets points=3,1")
            doc.plot = {**doc.plot, "sets": {**(doc.plot.get("sets") or {}), "points": {"points": picked}}}
            drawn.append("points")
        doc.plot = {**doc.plot, "draw": drawn}
    return doc


def picked_members(args, doc, members: list) -> list:
    """`plot --points SEL`: the members every set draws, those SEL names (sweep_sets.chosen_points, in point order); all
    without it. A selector that names none is refused."""
    if not getattr(args, "points", None):             # plot's --points; stats has none
        return members
    from .sweep_sets import chosen_points
    picked: list = []
    for selector in (x.strip() for x in args.points.split(",") if x.strip()):
        for m in chosen_points(doc, members, int(selector) if selector.isdigit() else selector, "--points"):
            if m not in picked:
                picked.append(m)
    return [m for m in members if m in picked]


def plot_fields(args, targets: list[Path], *, log: str | None) -> dict:
    """A plot or stats job's entry (runs.begin): `kind` its command, at `stage` "plotting" or "measuring", named by what
    it draws."""
    shown = [shown_target(t) for t in targets]
    named = shown[0] if len(shown) == 1 else os.path.commonpath(shown) or ", ".join(shown)
    work = paths.find_work()
    measuring = document_stages(args) == {"stats"}
    return {"kind": args.command, "stage": "measuring" if measuring else "plotting", "config": named, "run": Path(named).name, "configurations": [],
            "argv": args.argv, "work": str(work) if work else None,
            "checkout": str(paths.heimdall_root()), "detached": True, "log": log}


def plot_job(args, targets: list[Path], *, attach: bool) -> int:
    """`heimdall plot` on a terminal, or with --detach: configured here, then a worker of its own (this command again
    with --worker <id>), its entry begun here, its output in the registry's <id>.log. `attach`: followed here as heimdall
    watch does (`d` or Ctrl-C leaves it drawing, `s` stops it); else left once its worker has taken its entry over."""
    given = os.environ.pop(runs.ID_VAR, "")                 # heimdall runs --again's new run
    run_id = given if runs.ID.fullmatch(given) and runs.entry(given) is None else runs.new_id()
    log = runs.log_file(run_id)
    fields = plot_fields(args, targets, log=str(log))
    runs.begin(run_id, fields)
    proc = runs.spawn(list(args.argv), run_id, log)
    what = f"plot {fields['config']}"
    if not attach:
        failed = session_queue.begun(proc, run_id, log, lambda e: e is not None and e.pid == proc.pid, queued=False)
        if failed is not None:
            return failed
        print(f"drawing in the background: {fields['config']} (pid {proc.pid}, {run_id})")
        session_queue.say_left(proc, log, what)
        return 0
    outcome, code = session_queue.follow_worker(proc, run_id, log, what, args.plain, drawing_only=True)
    if outcome == "ended":
        session_queue.never_began(run_id, proc, code)
    return code


def plot_worker(args, worker: str) -> int:
    """A plot job's own process: its entry taken over, its drawing on a bus a watcher and the run log hear (a stage a
    section, its steps rows), its end in its entry. Stopped (Ctrl-C, heimdall stop, SIGTERM), it ends after the batch it
    is in and names the sets it cleared and did not finish, and the command that draws them."""
    session_queue.worker_signals()
    targets = plot_targets(args)
    opened = runs.log_of(worker)
    fields = plot_fields(args, targets, log=str(opened) if opened else None)
    entry = runs.take_over(worker, fields)
    bus = Bus()
    hub = Hub({"config": fields["config"], "run": fields["run"], "configurations": [], "id": entry, "log": fields["log"],
               "work": fields["work"], "detached": True, "kind": "plot"})
    recorder = runs_recorder.Recorder(entry)
    shown = view(True, every=paths.log_settings()["worker_every"])      # its log: plain, one block a stage
    bus.subscribe(shown)
    bus.subscribe(hub)
    bus.subscribe(recorder)
    voices: dict[Path, progress.Reporter] = {}

    def voice(target: Path) -> progress.Reporter:
        voices[target] = progress.Reporter(bus=bus, of=shown_target(target))
        return voices[target]

    code, crashed = 2, None
    try:
        try:
            code = stats_here(args, bus.say, voice) if document_stages(args) == {"stats"} else plot_here(args, bus.say, voice)
        except HeimdallError as error:
            bus.say(error.render())
            raise
        except KeyboardInterrupt:
            code = 6
            half = sorted({f"{shown_target(t)}{'/' + s if s else ''}" for t, v in voices.items() for s in v.cleared})
            again = f"heimdall {args.command} {fields['config']}" + (f" --stages {args.stages}" if args.stages else "")
            bus.say("stopped: " + (f"half drawn, their folders cleared: {', '.join(half)}; " if half else "")
                    + f"{again} draws them again")
            raise
        except Exception as error:
            crashed = f"the runner failed: {type(error).__name__}: {error}"
            bus.say(crashed + (f" (its log: {fields['log']})" if fields["log"] else ""))
            raise
        return code
    finally:
        bus.unsubscribe(shown)
        shown.end()
        recorder.close()
        runs.finish(entry, code, crashed, stage=None, step=None)
        hub.close()


def plot_here(args, say, voice) -> int:
    """The drawing itself, of each document named, then the compare figures of them all, each once: `say` its lines,
    `voice(target)` a document's stages (a Reporter)."""
    failed = False
    drawn: list = []
    targets = plot_targets(args)
    for number, target in enumerate(targets, 1):
        doc, configuration, members = plotdoc.load(target)
        for shadowed, by in list(doc.source.get("shadowed", {}).items())[:1]:   # V169: a point two Runs have
            say(f"plot: {len(doc.source['shadowed'])} point(s) two Runs have are drawn from the later "
                f"({shadowed} as {by}, …): [from].prefer = \"all\" keeps both")
        if len(targets) > 1:
            say(("\n" if number > 1 else "") + f"run {number:02d} - {configuration.title or configuration.folder} -")
        doc = _narrowed(args, doc, target)
        members = picked_members(args, doc, members)
        if not doc.plot:
            raise HeimdallError(f"{target} has no [plot] table", hint=NO_PLOT)
        plot_checks.validate(doc)
        plot_checks.check_figures(doc, configuration)
        if args.plan:                    # V163: the sets' cells, nothing drawn
            say("\n".join(plot.plan_lines(doc, configuration, members)))
            continue
        plot_checks.check_texts(doc, members)
        names = document_stages(args)
        failed = on_document(doc, target, configuration, members, voice(target), names,
                             narrowed=narrowed_by(args), force=args.restat) or failed
        if "plot" in names:
            drawn.append((doc, target, configuration, members))
        if "stats" not in names:
            stats_age(target.parent, say)
    if drawn and stagesmod.draw_compares(drawn, voice(drawn[-1][1])):
        failed = True
    return 1 if failed else 0


def document_stages(args) -> frozenset[str]:
    """The stages of a plot document a `heimdall plot` or `stats` runs: `--stages`'s, else the command's own one. A
    stage a plot document has not, or --restat with no stats among them, is refused."""
    given = args.stages
    names = session_plan.stage_list(given) if given is not None else frozenset([args.command])
    for stage in sorted(names - set(stagesmod.DOCUMENT_STAGES)):
        raise HeimdallError(f"--stages: {stage} is not a stage of a plot document: plot, stats and report are",
                            hint=f"heimdall run <A>/<E> --stages {stage} runs it")
    if getattr(args, "restat", False) and "stats" not in names:     # plot's and stats' --restat; report has none
        raise HeimdallError("--restat measures again, and this job's stages have no stats",
                            hint=f"heimdall {args.command} … --stages {','.join(s for s in stagesmod.STAGES if s in names | {'stats'})} --restat")
    return names


def stats_age(run: Path, say) -> None:
    """After a drawing without the stats stage: how old each set's numbers are, from its statistics.csv (one set: no
    name)."""
    tables = sorted((run / "statistics").glob("*/statistics.csv"))
    if not tables:
        say("stats: none measured yet")
    for table in tables:
        when = time.strftime("%Y-%m-%d %H:%M", time.localtime(table.stat().st_mtime))
        say(f"stats: {table.parent.name + ': ' if len(tables) > 1 else ''}kept as measured {when} (heimdall stats measures again)")


def cmd_stats(args) -> int:
    """`heimdall stats AE|AER… [--sets S] [--restat] [--plan] [--detach]` (doc:plots-statistics): the stats stage of
    each plot document named (plot_documents), drawing no page. On a terminal, or with --detach, a job of its own."""
    worker = args.worker
    if args.detach and not worker and args.plan:
        raise HeimdallError("--detach starts a measuring in the background, and --plan measures nothing", hint="leave --detach out")
    if worker:
        return plot_worker(args, worker)
    if not args.plan and (args.detach or session_queue.live(args)):
        return plot_job(args, plot_configured(args), attach=not args.detach)
    return stats_here(args, print, lambda target: progress.Reporter(print, stage="measuring"))


def stats_here(args, say, voice, force: bool | None = None) -> int:
    """The measuring itself, of each document named: `say` its lines, `voice(target)` a document's stages (a Reporter).
    `force`: every set measured, unchanged or not (--restat by default)."""
    targets = plot_targets(args)
    picked = [s.strip() for s in args.draw_sets.split(",") if s.strip()] if args.draw_sets else None
    force = args.restat if force is None else force
    failed = 0
    for target in targets:
        doc, configuration, members = plotdoc.load(target)
        if len(targets) > 1:
            say(f"{shown_target(target)}:")
        if not doc.plot:
            say(f"stats: {target} has no [plot]: no pages to measure")
            continue
        plot_checks.validate(doc)
        plot_checks.check_figures(measure.measured(doc, picked), configuration)
        if args.plan:
            say("\n".join(measure.plan_lines(doc, configuration, members, picked, force, document=target)))
            continue
        failed += on_document(doc, target, configuration, members, voice(target), {"stats"}, picked=picked, force=force)
    return 1 if failed else 0


def cmd_diff(args) -> int:
    """`heimdall diff RUN RUN [--points SEL] [--full] [--json]`: see diffcmd."""
    from . import diffcmd
    return diffcmd.run(args)


def cmd_rank(args) -> int:
    """`heimdall rank AE|AER [--sets S] [--by QUANTITIES] [--baseline q=tag] [--trim ALPHA] [--head-to-head PAGE|all]
    [--detail] [--method] [--json]`: the leaderboard, marginals and baselines read from the statistics already measured; see
    rankcmd."""
    from . import rankcmd
    return rankcmd.run(args)


#: What `plot`, `stats` and `report` take (G3): a Run, an errand's Runs, the errand's own document, or a folder.
TARGETS = "<A>/<E>/<R>, <A>/<E> or <A>/<E>/across"


def plot_documents(targets: list[str]) -> list[Path]:
    """The plot documents the targets name, in order, each once. A target is an AER `<A>/<E>/<R>` (that Run's
    results/<A>/<E>/<R>/plot.toml, written from its snapshot when it has none), an AE `<A>/<E>` (each of its Runs', in
    serial order), `<A>/<E>/across` (the errand's own, results/<A>/<E>/plot.toml, written from its [plot.across] when
    there is none), or a folder holding a plot.toml (`./…`, `/…`), a path into records/ or results/ too."""
    out: list[Path] = []
    for given in targets:
        out += [d for d in _documents_named(given) if d not in out]
    return out


def _documents_named(given: str) -> list[Path]:
    name = given.rstrip("/")
    if name.endswith((".yoda", ".yoda.gz", ".root")):
        raise HeimdallError(f"{given} is not a Run: it takes {TARGETS}",
                            hint=f"heimdall overlay {given} … draws files together")
    if name.startswith((".", "/", "~")) or Path(name).expanduser().is_absolute():
        found = plotdoc.find(name)
        if found is not None:
            return [found]
        record_ = record_snapshot.record_of(name)
        if record_ is None:
            raise HeimdallError(f"{given} is not a Run: it takes {TARGETS}, or a folder holding a {plotdoc.FILE}")
        name = str(record_.relative_to(records_root()))
    parts = name.split("/")
    if len(parts) == 3 and parts[2] == plotdoc.ACROSS:
        return [_across_document("/".join(parts[:2]))]
    if len(parts) == 3 and all(parts):
        return [_run_document(name)]
    if len(parts) == 2 and all(parts):
        runs_ = sorted({p.parent.name for p in (results_root() / name).glob(f"*/{plotdoc.FILE}")}
                       | {p.parent.parent.name for p in (records_root() / name).glob(f"*/config/{record_snapshot.SNAPSHOT}")})
        if not runs_:
            raise HeimdallError(f"{name} has no Runs under results/", hint=f"heimdall run {name} makes one")
        return [_run_document(f"{name}/{r}") for r in runs_]
    raise HeimdallError(f"{given} is not a Run: it takes {TARGETS}")


def _run_document(aer: str) -> Path:
    """An AER's plot document, written from the Run's snapshot when it has none."""
    target = results_root() / aer / plotdoc.FILE
    if target.is_file():
        return target
    folder = records_root() / aer
    if not folder.is_dir() and not target.parent.is_dir():
        raise HeimdallError(f"{aer} is not a Run: there is no records/{aer}/", hint=f"heimdall ls {aer.rsplit('/', 1)[0]}")
    record_snapshot.record_of(aer)                                   # a Run with no snapshot is refused, with the way on
    errand, configuration = _record_config(folder)
    target, _ = write_documents(errand, configuration, plot_data.recorded(errand, configuration))
    print(f"plot: wrote {target}, from its snapshot and its points.json", file=sys.stderr)
    return target


def _across_document(ae: str) -> Path:
    """An errand's own document, results/<A>/<E>/plot.toml (V169), written from its errand file's [plot.across] when it
    has none."""
    target = plotdoc.across_path(*ae.split("/"))
    if target.is_file():
        return target
    errand = configmod.load(ae)
    target, written = plotdoc.write_across(errand)
    if target is None:
        raise HeimdallError(f"{errand.path} has no [plot.across] sets: nothing to draw its Runs together",
                            hint="[plot.across.<set>] pages = { … }, curves = { \"@events\" = \"all\", … }: docs/stable/guide/plots-across.md")
    if written:
        print(f"plot: wrote {target}, from {ae}'s [plot.across]", file=sys.stderr)
    return target


def cmd_check(args) -> int:
    """`heimdall check [CONFIG…]` (V57): each config loaded, its [plot] validated and every configuration's
    points planned (the C-rules, paths, consumers, connections, cards), nothing run or written. 0 when
    all are well, 2 when any is not: for a pre-commit hook, or before a long sweep."""
    from .paths import configs_root
    names = list(args.configs) or house.config_names()     # a file with [run] too: it fails, saying what rewrites it
    importers = house.importers()                              # a shared file: checked through them
    failed = 0
    for name in names:
        try:
            sets = list(args.overrides)
            errand = configmod.load(name, sets=sets)
            heimdall_flags(configmod.heimdall_table(name, sets=sets), f"{errand.path}: [heimdall]")   # V188
            points = 0
            for key in errand.configurations:
                planned = session_plan.build_plans(RunRequest(config=name, overrides=tuple(sets)), key)
                points += len(planned.every)
            print(f"ok    {name}: {len(errand.configurations)} configuration(s), {points} point(s)")
            for warning in [*tools_packages.meta_notes(errand), *house.unused_tools(errand)]:   # said, never failed
                print(f"      warning: {warning}")
        except HeimdallError as error:
            if importers.get(name) and not args.configs and not _has_configurations(name):
                print(f"ok    {name}: shared, imported by {', '.join(importers[name])} (checked through them)")
                continue
            failed += 1
            print(f"FAIL  {name}")
            print("      " + error.render().replace("\n", "\n      "))
    from . import report_sources
    for name in (report_sources.recipes() if not args.configs else ()) or ():   # V207: a report's recipe, its keys
        try:
            recipe = report_sources.load_recipe(configs_root() / name)
            print(f"ok    {name}: a report, {len(recipe.get('section', []))} section(s)")
        except HeimdallError as error:
            failed += 1
            print(f"FAIL  {name}")
            print("      " + error.render().replace("\n", "\n      "))
    return 2 if failed else 0


def _has_configurations(name: str) -> bool:
    """An errand file with configurations of its own is a study, checked on its own even when imported; one
    without (a shared file of tools and quantities) is checked through the files that import it."""
    try:
        data = tomllib.loads(configmod.config_file(name).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, HeimdallError):
        return True
    return bool(data.get("cfgs") or (data.get("errand") or data.get("run") or {}).get("cfgs"))   # an old file: its refusal said


def cmd_runs(args) -> int:
    """`heimdall runs [--5|--10|--20|--50|--week|--month]`: the current list (live, queued, held and paused jobs, indexed) or
    recent runs; else the one action its flag names on a JOB (`-w`, `-s`, `--cancel`, `--resume`, …, `-i`, `--jobs JOB M`)."""
    for given, needs, a, b in (("file", "watch", args.file, args.watch), ("hold", "stop", args.hold, args.stop),
                               ("no_wait", "stop", args.no_wait, args.stop)):
        if a and b is None:
            flag = "--" + given.replace("_", "-")
            raise HeimdallError(f"{flag} goes with -{needs[0]}", hint=f"heimdall runs -{needs[0]} {flag}"
                                + (" EVENTS.JSONL" if given == "file" else " JOB"))
    if args.watch is not None:
        return watch_named(None if args.watch is True else args.watch, args.file, args.plain, session_queue.live(args))
    if args.stop is not None:
        return stop_named(None if args.stop is True else args.stop, args.hold, not args.no_wait)
    if args.resume is not None:
        return resume_run(args.resume)
    if args.forget is not None:
        return session_jobs.forget_run(args.forget)
    if args.cancel is not None:
        return session_jobs.cancel_run(args.cancel)
    if args.dispatch is not None:
        return session_jobs.dispatch_run(args.dispatch)
    if args.prioritise is not None:
        return session_jobs.prioritise_run(args.prioritise)
    if args.again is not None:
        return again_run(args.again)
    if args.resume_queue is not None:
        return resume_queue(args.resume_queue)
    from . import workdirs
    try:
        titles = {entry["path"]: title for title, entry in workdirs.load().items()}
    except HeimdallError:
        titles = {}
    if args.jobs is not None:
        job, count = args.jobs
        if not count.strip().isdigit():
            raise HeimdallError(f"--jobs {job} {count}: M is a number of points at once", hint=f"heimdall runs --jobs {job} 4")
        return set_jobs(job, int(count))
    if args.index is not None:
        return act_on(args.index, titles, plain=args.plain)
    states = house_status.check_states(args.state) if args.state else None
    color = house_status.wants_colour(sys.stdout, args.plain)
    width = shutil.get_terminal_size((80, 24)).columns if sys.stdout.isatty() else None
    if args.json:
        print(house_render.render(house_status.runs_rows(runs.entries(), house_status.live_runs(), titles, limit=args.limit, days=args.days,
                                           states=states, plots=args.plots), house_status.RUNS_COLUMNS, as_json=True))
        return 0
    for line in house_status.runs_listing(runs.entries(), house_status.live_runs(), titles, limit=args.limit, days=args.days,
                                   states=states, color=color, width=width, plots=args.plots):
        print(line)
    return 0


def job_at(ref: str | int, verb: str) -> tuple[runs.RunEntry, tuple]:
    """A running job named by a JOB (run_ref), to be watched or stopped: its entry and its watch socket, (name, hello),
    from one answer of the watch sockets. A paused job, a cluster submission, a queued one and one no longer running
    are refused, each saying what to do."""
    live = house_status.live_runs()
    entry, state, number = session_jobs.run_ref(ref, live)
    shown = f"[{number}] {entry.id}" if number else entry.id
    if verb == "stopped":
        session_jobs.refuse_newer(entry)
    if runs.paused(entry):
        raise HeimdallError(f"{shown} is paused: heimdall runs --resume {number or 'id:' + entry.id}",
                            hint=f"a paused job has nothing to be {verb} until it is resumed")
    session_jobs.refuse_unreachable(entry, shown, act=verb == "stopped", signal_it=verb == "stopped")
    if state.word in ("queued", "held"):
        if verb == "stopped":
            raise HeimdallError(f"{shown} is {state.word}: a queued job is cancelled, not stopped",
                                hint=f"heimdall runs --cancel {number or 'id:' + entry.id}")
        raise HeimdallError(f"{shown} is {state}: nothing is {verb} until its turn",
                            hint=f"its log: {entry.log or runs.log_of(entry.id)}; heimdall runs --dispatch {number or 'id:' + entry.id} starts it now")
    if state.word != "live" or number is None:
        raise HeimdallError(f"{shown} is {state}: it cannot be {verb} from here")
    found = next(((name, hello) for name, hello in live if hello.get("pid") == entry.pid), None)
    if found is None:
        raise HeimdallError(f"{shown} (pid {entry.pid}) has no watch socket: nothing to be {verb}",
                            hint="heimdall runs lists what runs")
    return entry, found


def unparsed(command: list[str], named: str) -> None:
    """A job's recorded command line read by today's parser: one that no longer parses (an older Heimdall's flags) is
    refused, never translated."""
    import contextlib
    import io
    said = io.StringIO()
    try:
        with contextlib.redirect_stderr(said):
            parse(command)
    except SystemExit as exiting:
        if exiting.code:
            why = next((line.split("error: ", 1)[1] for line in said.getvalue().splitlines() if "error: " in line),
                       said.getvalue().strip() or "argparse refused it")
            raise HeimdallError(f"job {named} was started by an older Heimdall: its command line no longer parses ({why})",
                                hint=f"run it anew: heimdall {' '.join(command[:2])}") from None


def relaunch_entry(entry: runs.RunEntry, ref: int | str, resuming: bool, after: str | None = None,
                   from_snapshot: bool = True, new: str | None = None, quiet: bool = False) -> int:
    """A run's own command again (runs.again: its argv without --worker, detached), by its checkout's bin/heimdall,
    from its work dir ($HEIMDALL_WORK and $HEIMDALL said so), with the latest attempted Run's recorded config snapshot
    in place of live `configs/`, so it continues from its records, its complete points skipped. Its new run's id is
    chosen here ($HEIMDALL_RUN_ID). `resuming` (a pause, by its [N] in the current list): the paused entry points at it
    (`resumed_by`), leaving the current list; else (a finished run, by its id) the entry is left as it is.
    A lost run of a queue is resumed the same way (`heimdall runs --resume-queue`). `after`: the run it is queued to (`--queued-to`). `from_snapshot` False: a run that never began has no record, so it runs
    its own argv against today's `configs/`. `new`: the id it is given. `quiet`: the caller says what was done."""
    label = f"[{ref}]" if isinstance(ref, int) else ref
    named = f"{label} {entry.id}" if isinstance(ref, int) else entry.id
    command = runs.again(entry)
    if not command or len(command) < 2:
        raise HeimdallError(f"{named} holds no heimdall run or plot command to run again",
                            hint="run it again by hand; heimdall runs --forget drops it from the list" if resuming
                            else "run it again by hand")
    unparsed(command, named)
    checkout = Path(entry.checkout or "")
    program = checkout / "framework" / "bin" / "heimdall"
    work = entry.work or ""
    if not entry.checkout or not program.is_file():
        raise HeimdallError(f"{named}'s Heimdall is not there: {program}",
                            hint=f"run it again by hand: heimdall {' '.join(command)}")
    if not work or not Path(work).is_dir():
        raise HeimdallError(f"{named}'s work dir is not there" + (f": {work}" if work else ""),
                            hint=f"run it again by hand from its work dir: heimdall {' '.join(command)}")
    new = new or runs.new_id()
    env = {**os.environ, runs.ID_VAR: new, paths.WORK_VAR: work}
    if from_snapshot:
        config_root, config_name = resume_snapshot(entry, ref)
        command[1] = config_name
        env[paths.CONFIGS_VAR] = str(config_root)
    else:
        config_root = Path(work) / "configs"
        env.pop(paths.CONFIGS_VAR, None)
    if command[0] == "run" and _file_queues(command[1], config_root):             # a relaunch never waits for its file's queued-to; only
        command += ["-D", "heimdall.run.queued_to=false"]  # then, so an older checkout is never handed the key
    if after:
        command += ["--queued-to", after]
    if paths.HEIMDALL_VAR in env:                            # the checkout it ran with, not this shell's
        env[paths.HEIMDALL_VAR] = str(checkout)
    if not quiet:
        print(f"{'resuming' if resuming else 'running again'} {named}: heimdall {' '.join(command)}\n  in {work}, by {program}")
    if "--rerun-since" in command:
        print("  note: its --rerun runs again what was complete before it began, not what it completed itself",
              file=sys.stderr)
    if resuming:
        env[runs.RESUMES_VAR] = entry.id  # its worker clears resumed_by again if it never runs (exit 2)
        runs.update(entry.id, resumed_by=new, resumed=round(time.time(), 3))
    code = runs.relaunch([str(program), *command], work, env).returncode
    if code:
        if resuming:
            runs.update(entry.id, resumed_by=None, resumed=None)
            print(f"not resumed: its command exited {code}; {label} stays {'paused' if runs.paused(entry) else 'lost'}",
                  file=sys.stderr)
        else:
            print(f"not run again: its command exited {code}", file=sys.stderr)
        return code
    if not quiet:
        print(f"{named} {'resumed' if resuming else 'run again'} as {new}: heimdall runs says whether it runs "
              "(a config error " + ("leaves it paused)" if resuming else "ends it at once)"))
    return 0


def _file_queues(name: str, configs: Path) -> bool:
    """Whether an errand file (`<A>/<E>` under `configs`, or a path) sets [heimdall] or [heimdall.run] queued_to
    itself; its imports are not read. False when it cannot be read: the relaunch then says nothing of it."""
    path = Path(name) if name.endswith(".toml") else configs / f"{name}.toml"
    try:
        table = tomllib.loads(path.read_text(encoding="utf-8")).get("heimdall", {})
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
        return False
    tables = [table, table.get("run", {})] if isinstance(table, dict) else []
    return any(isinstance(t, dict) and "queued_to" in t for t in tables)


def resume_run(ref: str | int) -> int:
    """`heimdall runs --resume RUN`: a paused job resumed (relaunch_entry); a paused job is live, so any form names it."""
    entry, state, number = session_jobs.run_ref(ref)
    session_jobs.refuse_newer(entry)
    if entry.drawing:
        raise HeimdallError(session_queue.NOTHING_TO_RESUME.format(entry.id), hint="its pages are drawn again from the records, whole")
    if not runs.paused(entry) or number is None:
        shown = f"[{number}]" if number else entry.id
        raise HeimdallError(f"{shown} is {state}, not paused: only a paused job is resumed",
                            hint=f"heimdall watch {number} follows it" if state.word == "live" and number else
                            "heimdall runs shows the current list")
    return relaunch_entry(entry, number, True)


def again_run(ref: str | int) -> int:
    """`heimdall runs --again ID|N`: a failed, stopped or lost run's own command again (relaunch_entry); refused, with
    its state, for a run that goes or is paused (heimdall runs --resume), and a cluster submission's."""
    entry, state, number = session_jobs.run_ref(ref)
    session_jobs.refuse_newer(entry)
    shown = f"[{number}]" if number else entry.id
    if entry.cluster:
        raise HeimdallError(f"{shown} is a cluster submission: heimdall cluster submits it again",
                            hint="heimdall runs names its heimdall cluster … --status")
    if runs.paused(entry):
        raise HeimdallError(f"{shown} is paused, not finished: heimdall runs --resume {number or ''}".rstrip(),
                            hint="a pause continues from its records; --again is for a run that ended")
    if house_status._going(entry, state) or entry.finished is None and state.word != "lost":
        raise HeimdallError(f"{shown} is {state}, not finished: only a run that ended is run again",
                            hint=f"heimdall watch {number} follows it" if number else "heimdall runs shows the current list")
    return relaunch_entry(entry, entry.id if not number else number, False, from_snapshot=not entry.drawing)


def resume_queue(ref: str | int) -> int:
    """`heimdall runs --resume-queue ID|N`: the lost runs of the queue a run belongs to, each relaunched detached, in the
    queue's order, each from its Run's recorded config/ (as --again does), what was configured, whether it had begun to
    execute or not; only one accepted before config/ was recorded at acceptance (none named, or no snapshot there) from
    its own argv against today's `configs/`. Each is queued to the nearest earlier run that is live after this (a relaunched one, or an original
    still running, queued or held), or starts at once. Done, failed, stopped, paused and forgotten runs are left alone."""
    entry, _, _ = session_jobs.run_ref(ref)
    session_jobs.refuse_newer(entry)
    queue = entry.queue_id or entry.id
    members = runs.queue_of(runs.entries(), queue)
    by_pid = {hello.get("pid"): hello for _, hello in house_status.live_runs()}
    states = house_status._states(members, by_pid)
    lost = [e for e, state in states if state.word == "lost" and not state.resumed]
    if not lost:
        raise HeimdallError("nothing in this queue was lost", hint="heimdall runs --state lost lists what a reboot left")
    for e in lost:
        session_jobs.refuse_newer(e)
        if e.cluster:
            raise HeimdallError(f"{e.id} is a cluster submission: heimdall cluster submits it again",
                                hint="heimdall runs names its heimdall cluster … --status")
    left = [f"…{e.id[-4:]} {state}" for e, state in states if e not in lost and state.word not in ("live", "queued", "held")]
    if left:
        print("left alone: " + ", ".join(left))
    tail = None
    for e, state in states:
        if state.word in ("live", "queued", "held"):
            tail = e.id
        elif state.word == "lost" and state.resumed:           # an earlier call relaunched it: the run waits for that
            again = runs.entry(e.resumed_by)
            if again is not None and house_status._states([again], by_pid)[0][1].word in ("live", "queued", "held"):
                tail = again.id
        elif e in lost:
            recorded = _snapshotted(e)
            new = runs.new_id()
            code = relaunch_entry(e, e.id, True, after=tail, from_snapshot=recorded, new=new, quiet=True)
            if code:
                return code
            print(f"requeued …{e.id[-4:]} → {new}, after {tail or 'at once'}"
                  + ("" if recorded else " (no config/ recorded: from its own argv, against today's configs/)"))
            tail = new
    return 0


def _snapshotted(entry: runs.RunEntry) -> bool:
    """Whether a run's latest Run has its config/ recorded (snapshot.toml): what `--resume-queue` relaunches from."""
    named = [r for r in (entry.records or []) if isinstance(r, str)]
    return bool(named) and (Path(named[-1]).expanduser() / "config" / record_snapshot.SNAPSHOT).is_file()


def _found(entry: runs.RunEntry, number: int | None, verb: str) -> tuple[runs.RunEntry, tuple]:
    """The live job the prompt's run names (job_at), for its watch and stop."""
    return job_at(number or "id:" + entry.id, verb)


def _jobs_typed(entry: runs.RunEntry, number: int | None, plain: bool, line_reader) -> int:
    text = (line_reader or input)("points at once now: ").strip()
    if not text.isdigit():
        print(f"cancelled: '{text}' is no number of points")
        return 0
    return set_jobs(number or entry.id, int(text))


#: What `heimdall runs -i` does to a run, by its state (`prompt_state`): each key, its verb, the word typed to confirm it
#: (None: none asked) and its handler, called as handler(entry, number, plain, line_reader). The keys offered, their
#: words and what each does are this table's alone.
VERBS = {
    "running": (("w", "watch", None, lambda e, n, plain, _: watch_job(_found(e, n, "watched")[1], plain, not plain and session_queue.live(None))),
                ("s", "stop", "stop", lambda e, n, plain, _: stop_job(*_found(e, n, "stopped"), False, True)),
                ("j", "set jobs", None, _jobs_typed)),
    "drawing": (("w", "watch", None, lambda e, n, plain, _: watch_job(_found(e, n, "watched")[1], plain, not plain and session_queue.live(None))),
                ("s", "stop", "stop", lambda e, n, plain, _: stop_job(*_found(e, n, "stopped"), False, True))),
    "queued": (("c", "cancel", "cancel", lambda e, n, plain, _: session_jobs.cancel_run(n or e.id)),
               ("d", "dispatch", "dispatch", lambda e, n, plain, _: session_jobs.dispatch_run(e.id)),
               ("p", "prioritise", "prioritise", lambda e, n, plain, _: session_jobs.prioritise_run(e.id))),
    "paused": (("r", "resume", "resume", lambda e, n, plain, _: resume_run(n or e.id)),
               ("f", "forget", "forget", lambda e, n, plain, _: session_jobs.forget_run(n or e.id))),
    "ended": (("a", "run again", "again", lambda e, n, plain, _: again_run(e.id)),),
    "none": (),
}
#: The key that leaves the prompt, offered with every state's.
LEAVE = ("q", "leave")


def prompt_state(entry: runs.RunEntry, state: runs.RunState, number: int | None) -> str:
    """The row of VERBS a run is in: a running live one (a drawing has no points to set), a queued or held one, a pause
    in the current list, a failed, stopped or lost one (run again), and the rest (nothing but leave)."""
    if entry.cluster:
        return "none"
    if number and state.word == "live":
        return "drawing" if entry.drawing else "running"
    if state.word in ("queued", "held"):
        return "queued"
    if number and runs.paused(entry):
        return "paused"
    if not house_status._going(entry, state) and (entry.finished is not None or state.word == "lost") \
            and state.word in ("failed", "stopped", "lost"):
        return "ended"
    return "none"


def offered(entry: runs.RunEntry, state: runs.RunState, number: int | None) -> list[str]:
    """The keys that fit a run, VERBS' row for it (prompt_state), then q."""
    return [key for key, *_ in VERBS[prompt_state(entry, state, number)]] + [LEAVE[0]]


def read_key() -> str:
    """One key from the terminal, unechoed (watch.Keys); "" for the end of input."""
    from .watch import Keys
    with Keys(sys.stdin):
        return os.read(sys.stdin.fileno(), 1).decode("utf-8", "replace")


def act_on(ref: str, titles: dict, plain: bool = False, key_reader=None, line_reader=None) -> int:
    """`heimdall runs -i N|ID`: the run's block; on a terminal (or with readers given) the keys that fit it (VERBS), one
    read; one that changes something asks for its word typed, and anything else cancels."""
    entry, state, number = session_jobs.run_ref(ref)
    tty = sys.stdin.isatty() and sys.stdout.isatty()
    color = house_status.wants_colour(sys.stdout, plain)
    width = shutil.get_terminal_size((80, 24)).columns if sys.stdout.isatty() else None
    for line in house_status.runs_listing(runs.entries(), house_status.live_runs(), titles, color=color, width=width, only=entry):
        print(line)
    session_jobs.refuse_newer(entry)
    row = {key: (verb, word, handler) for key, verb, word, handler in VERBS[prompt_state(entry, state, number)]}
    if key_reader is None and not tty:
        return 0
    if not row:
        print(f"nothing to do with a run that is {state}")
        return 0
    print("  " + " · ".join(f"{k} {verb}" for k, (verb, *_) in row.items()) + f" · {LEAVE[0]} {LEAVE[1]}")
    key = (key_reader or read_key)().lower()
    if key not in row:
        print("left it" if key in (LEAVE[0], "", "\x03", "\x1b", "\n")
              else f"'{key}' is not one of: {' '.join([*row, LEAVE[0]])}")
        return 0
    verb, word, handler = row[key]
    if word is not None:
        typed = (line_reader or input)(f"type {word} to {verb} it (anything else cancels): ").strip()
        if typed != word:
            print(f"cancelled: {verb} not done")
            return 0
    return handler(entry, number, plain, line_reader)


def set_jobs(ref: str | int, count: int) -> int:
    """`heimdall runs --jobs JOB M`: the running job's points at once changed while it runs (the request written to
    `runs/<id>.control.json`, then SIGUSR2): raising starts more points, lowering starts none until fewer than M run and
    stops none; the identity is untouched. Refused for a cluster submission, a run that is not running here (a container's PID namespace, a
    pause, an ended run; the registry lists this user's runs alone, so another uid's is none) and a count below 1; a note when M of its costliest points want more cores than
    the machine has."""
    entry, state, number = session_jobs.run_ref(ref)
    shown = f"[{number}]" if number else entry.id
    session_jobs.refuse_unreachable(entry, shown)
    if count < 1 or count > execute.Stopper.CEILING:
        raise HeimdallError(f"--jobs {count}: points at once is a number from 1 to {execute.Stopper.CEILING}", hint=f"heimdall runs --jobs {ref} 4")
    if entry.drawing:
        raise HeimdallError(f"{shown} is a drawing: a drawing has no points", hint="its pages are drawn in batches by Paint")
    if state.word != "live":
        raise HeimdallError(f"{shown} is {state}, not running: there is nothing to change",
                            hint=f"heimdall runs --resume {number} continues a pause" if number and runs.paused(entry) else
                            "heimdall runs lists what runs")
    if not entry.pid:
        raise HeimdallError(f"{shown} records no pid to tell", hint="heimdall runs lists what runs")
    if not runs.write_control(entry.id, count):
        raise HeimdallError(f"the request could not be written to {runs.control_file(entry.id)}", hint="is Himinbjorg writable?")
    os.kill(int(entry.pid), signal.SIGUSR2)
    was = entry.parallelism
    print(f"{shown} {entry.id}: points at once " + (f"{was} → {count}" if was else f"→ {count}")
          + " (it reads the request now; heimdall runs -i shows it, and a watch says it when it does)")
    each = entry.point_cores or 1
    if count * each > (os.cpu_count() or 1):
        print(f"  note: {count} at once × ~{each} core(s) a point is more than the {os.cpu_count()} here: it will be oversubscribed",
              file=sys.stderr)
    return 0


def resume_snapshot(entry: runs.RunEntry, index: int | str) -> tuple[Path, str]:
    """The latest attempted Run's config snapshot for `heimdall runs --resume` and `--again`, never today's configs/."""
    named = f"[{index}] {entry.id}" if isinstance(index, int) else entry.id
    records = entry.records
    if not isinstance(records, list) or not records or not isinstance(records[-1], str):
        raise HeimdallError(f"{named} has no recorded config snapshot to resume",
                            hint="the paused job's record must contain config/snapshot.toml; run it again by hand")
    folder = Path(records[-1]).expanduser().resolve()
    try:
        snapshot = record_snapshot.read_snapshot(folder)
    except (OSError, ValueError, TypeError, AttributeError) as error:
        raise HeimdallError(f"{named}'s latest record has no readable config snapshot: {error}",
                            where=str(folder / "config" / record_snapshot.SNAPSHOT),
                            hint="resume needs the config snapshot written by the paused Run") from None
    snapshot_name = snapshot["config"]
    if not isinstance(snapshot_name, str) or not snapshot_name:
        raise HeimdallError(f"{named}'s snapshot has no valid config name",
                            where=str(folder / "config" / record_snapshot.SNAPSHOT))
    name = Path(snapshot_name)
    if name.is_absolute() or ".." in name.parts:
        raise HeimdallError(f"{named}'s snapshot has an invalid config name: {snapshot_name!r}",
                            where=str(folder / "config" / record_snapshot.SNAPSHOT))
    config_root = folder / "config"
    filename = name if name.suffix == ".toml" else Path(f"{name}.toml")
    config_file = (config_root / filename).resolve()
    if not config_file.is_relative_to(config_root.resolve()) or not config_file.is_file():
        raise HeimdallError(f"{named}'s latest record has no errand file for {snapshot_name!r}",
                            where=str(config_file), hint="resume needs the errand file in the record's config/ snapshot")
    return config_root, str(config_file.relative_to(config_root.resolve()).with_suffix(""))


def compact_line(event: dict) -> str:
    """A point's line in a compacted run log: its name, its verdict, how long it took, each tool's exit code."""
    from .watch_reducer import duration
    took = (f" after {duration(event['t'] - event['started'])}"
            if isinstance(event.get("t"), (int, float)) and isinstance(event.get("started"), (int, float)) else "")
    tools_ = " · ".join(f"{t.get('tool')} {t.get('code')}" for t in event.get("tools") or [])
    verdict = "complete, skipped" if event.get("state") == "skipped" else event.get("state", "?")
    return f"   {event.get('point', '')}: {verdict}{took}" + (f" ({tools_})" if tools_ else "")


def cmd_log(args) -> int:
    """`heimdall log RECORD[/POINT[/TOOL]] [--run N] [--full] [--attempt N]` (V202): a record's own account, its run.jsonl
    (its last run; --run N, the Nth before it, from log/), as the plain view prints it; a point's attempts and its tools' digests (--full: their whole
    logs; --attempt N: an earlier attempt's, from its history/); a tool's log."""
    record_dir, point, tag = house_status.log_target(args.target)
    if point is None:
        if args.full or args.attempt is not None:
            raise HeimdallError("--full and --attempt are a point's: name one", hint=f"heimdall log {args.target}/<point>")
        path = record_dir / "run.jsonl"
        if (back := getattr(args, "run", None)) is not None:       # log's --run; show has none
            from .events import kept_runs
            kept = kept_runs(path)
            if back < 1 or back > len(kept):
                raise HeimdallError(f"no run {back} before the last: {len(kept)} kept", where=str(record_dir / "log"),
                                    hint=f"[run] log.runs keeps {paths.log_settings()['runs']} runs, the last counted"
                                         + (f"; --run 1 to {len(kept)}" if kept else ""))
            path = kept[-back]
        if not path.is_file():
            raise HeimdallError("this record has no run.jsonl: it ran before Runs kept their own log", where=str(record_dir),
                           hint=f"heimdall log {args.target}/<point> shows a point's attempts and logs")
        events = []
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                continue
        shown = PlainView(stream=sys.stdout, every=float("inf"))
        compacted = any(e.get("k") == "point" and "tools" in e for e in events)    # a clean run's (RunLog)
        try:
            for event in events:
                if compacted and event.get("k") == "point":
                    shown.say(compact_line(event))
                elif compacted and event.get("k") == "run" and event.get("state") == "finished":
                    shown.say(f"{event.get('verdict', '')}")
                else:
                    shown.event(event)
            shown.screen.drain(timeout=60.0)
        finally:
            shown.end()
        return 0
    if getattr(args, "run", None) is not None:                     # log's --run; show has none
        raise HeimdallError("--run is a record's: a point's attempts are --attempt N", hint=f"heimdall log {args.target} --attempt N")
    full = args.full or args.target.endswith(".full.log")              # a whole log named by its path
    for line in house_status.point_log(record_dir, point, tag, full=full, attempt=args.attempt):
        print(line)
    return 0


def cmd_show(args) -> int:
    """`heimdall show RECORD[/POINT[/TOOL]]` (names P2): the views of house_status.show_data, read-only; `--log`, `--full` and
    `--attempt` are `heimdall log`'s output."""
    if args.log or args.full or args.attempt is not None:
        return cmd_log(args)
    record_dir, point, tag = house_status.log_target(args.target)
    data = house_status.show_data(record_dir, point, tag, parts=args.parts)
    if args.json:
        print(json.dumps(data, indent=1, sort_keys=True))
    else:
        for line in house_status.show_lines(data):
            print(line)
    return 0


def cmd_mark(args) -> int:
    """`heimdall mark RECORD [NAME] [--clear]` (V223): a configuration folder's mark shown, set or removed, in its
    record (the source of truth) and its plot document's [source].mark."""
    target, path = args.target, Path(args.target).expanduser().resolve()
    if path.is_relative_to(results_root()) and len(rel := path.relative_to(results_root()).parts) > 3:
        target = str(results_root().joinpath(*rel[:3]))       # into the folder (its plot.toml, plots/): the folder
    folder, point, _ = house_status.log_target(target)
    if point is not None:
        raise HeimdallError(f"'{args.target}' names a point: a mark is a configuration folder's",
                            hint=f"heimdall mark {folder.relative_to(records_root())} [NAME]")
    for line in house_status.mark_lines(folder, args.words, args.clear):
        print(line)
    return 0


def watch_named(job: str | None, file: str | None = None, plain: bool = False, keyed: bool = False) -> int:
    """`heimdall runs -w [JOB]`, `heimdall watch [JOB]` (V72): a running job followed from another terminal, the latest
    one without a JOB, refused for a paused one; with `file`, a Run's run.jsonl or a --journal job's status.jsonl instead."""
    if file:
        if job:
            raise HeimdallError("--file follows a file, not a job: no JOB with it", hint=f"heimdall watch --file {file}")
        path = Path(file)
        if not path.exists():
            raise HeimdallError("no such status file", where=str(path), hint="a run writes one with heimdall run … --journal")
        return follow_file(path, plain=plain)
    if job:
        return watch_job(job_at(job, "watched")[1], plain, keyed)
    found = house_status.live_runs()
    if not found:
        last = next((e for e in runs.entries() if e.kind == "run" and e.finished is not None), None)
        ended = (f"; the last ({last.id}) ended {runs.state(last)}" + (f", its log {last.log}" if last.log else "")
                 if last else "")
        raise HeimdallError("no running job to watch",
                            hint=f"heimdall runs lists them{ended}; a finished run's events: heimdall run … --journal, then "
                                 "heimdall watch --file records/<A>/<E>/<R>/status.jsonl")
    return watch_job(found[0], plain, keyed)


def watch_job(found: tuple, plain: bool, keyed: bool) -> int:
    """A found job (house_status.live_runs' (name, hello)) followed: its events, or (`keyed`, a live terminal) its view with
    its keys (d or Ctrl-C detaches, p pauses, s or q stops)."""
    name, hello = found
    where = hello.get("address") or name
    if not keyed:
        return follow_events(connect(where), plain=plain)
    from .events import open_stream
    from .watch import Keys, follow
    hint = "d or Ctrl-C: detach · p: pause the run · s: stop the run"
    stopping, pausing = [], []

    def on_key(key: str, shown) -> str | None:              # d leaves; s (or q) stops the run, once (V183); p pauses it
        if key in "dD":
            return "detached"
        if key not in "sSqQpP":
            return None
        pause = key in "pP"
        if session_jobs.other_namespace(hello.get("pidns")):
            shown.say(f"not {'paused' if pause else 'stopped'}: pid {hello['pid']} {session_jobs.OTHER_NAMESPACE}; "
                      f"{'pause' if pause else 'stop'} it from where it runs")
        elif pause and hello.get("kind") in runs.DRAWINGS:
            shown.say(session_queue.NOTHING_TO_RESUME.format(hello.get("id") or f"pid:{hello['pid']}"))
        elif pause:                                         # once a pause, twice a force pause
            if stopping:
                shown.say("already stopping: a stop is not made a pause")
            else:
                session_queue.pause_key(hello["pid"], shown, pausing, "s: stop the run · d or Ctrl-C: detach")
        elif stopping:                                      # a second s is no hard stop: that is asked for by name
            shown.say(f"already stopping; heimdall stop pid:{hello['pid']} asks again: a hard stop, its tools killed at once")
        else:
            stopping.append(True)
            os.kill(hello["pid"], signal.SIGINT)
            shown.keys("stopping: each point ends cleanly · d or Ctrl-C: detach")
        return None

    with Keys(sys.stdin) as keys_in:
        outcome = follow(open_stream(where), plain=plain, keys=keys_in.fd, on_key=on_key,
                         on_interrupt=lambda shown: "detached", hint=hint)
    if outcome == "dropped":
        print(f"this terminal fell behind the run: heimdall watch pid:{hello.get('pid')} follows it again", file=sys.stderr)
    return 0


def _planned_all(names: list[str], configuration: str | None = None, sets=()) -> tuple[list, list[str]]:
    """Every configuration of these configs, planned as for a run (with its --set's): the plans, and
    what did not plan."""
    planned, failed = [], []
    for name in names:
        try:
            errand = configmod.load(name, sets=list(sets))
            for key in ([configuration] if configuration else list(errand.configurations)):
                planned.append(session_plan.build_plans(RunRequest(config=name, overrides=tuple(sets)), key))
        except HeimdallError as error:
            failed.append(f"{name}: {error.message}")
    return planned, failed


def cmd_status(args) -> int:
    """`heimdall status [CONFIG [CONFIGURATION]]` (V74): each configuration's points and stages. The loaded stack's
    is `heimdall stack status` (V78, V123)."""
    names = [args.config] if args.config else house.config_names()
    planned, failed = _planned_all(names, args.configuration, args.overrides)
    if args.json:                                       # what failed to plan: on stderr, the JSON alone on stdout
        print(house_render.render(house_status.status_rows(planned, house_status.running_configs()), house_status.STATUS_COLUMNS, as_json=True))
    else:
        for line in house_status.status(planned, house_status.running_configs()):
            print(line)
    for line in failed:
        print(f"not planned: {line}", file=sys.stderr if args.json else sys.stdout)
    return 2 if failed else 0


def cmd_clean(args) -> int:
    """`heimdall clean [CONFIG] [--plan] [--yes]` (V74): the output folders no plan uses, `.partial`
    leftovers and (with no config) unused run folders and prepare caches. It lists them first, and asks
    on a terminal (or needs --yes); results/ is never cleaned but for `.partial` leftovers."""
    if (going := house_status.runs_here(paths.work_root())):        # V182: this work dir's, this user's
        raise HeimdallError(f"a job of this work dir is going (pid {going[0].get('pid')})",
                       hint="clean when it has ended (heimdall runs lists it, heimdall watch shows it)")
    names = [args.config] if args.config else house.config_names()
    planned, failed = _planned_all(names, sets=args.overrides)
    if failed and not args.config:
        for line in failed:
            print(f"not planned: {line}")
        raise HeimdallError("every config must plan before a whole clean: one that does not might own what would go",
                       hint="fix it, or clean one config: heimdall clean CONFIG")
    if failed:
        raise HeimdallError(failed[0])
    records = args.records
    targets, kept = house_clean.clean_targets(planned, everything=not args.config, records=records)
    for path in targets:
        print(f"remove  {path}")
    for path in kept:
        print(f"kept    {path}   (results are yours: remove by hand if you mean to)")
    if not args.config and (older := [f for f in house_clean.older_serials(planned) if (f / "logs").is_dir()]):
        print(f"kept    logs of {len(older)} older Run(s) of planned configurations")
    if not targets:
        print("nothing to clean")
        return 0
    if args.plan:
        print(f"{len(targets)} to remove (--plan)")
        return 0
    from .paths import records_root
    gone = [t for t in targets if t.is_relative_to(records_root()) and "points" in t.relative_to(records_root()).parts[3:4]]
    if gone:                                  # records are precious: always asked for, by name
        if not sys.stdin.isatty():
            raise HeimdallError(f"{len(gone)} record folders to remove: not deleted", hint="run it on a terminal, which asks")
        if input(f"remove {len(gone)} record folders (their points' provenance and completion)? type 'records': ").strip() != "records":
            print("nothing removed")
            return 0
    elif not args.yes:
        if not sys.stdin.isatty():
            raise HeimdallError(f"{len(targets)} to remove: not deleted", hint="--yes to delete, --plan to only list")
        if input(f"remove these {len(targets)}? [y/N] ").strip().lower() not in ("y", "yes"):
            print("nothing removed")
            return 0
    freed = house_clean.remove(targets)
    print(f"removed {len(targets)}, {freed / 1e6:.1f} MB freed")
    return 0


def cmd_library(args) -> int:
    """`heimdall library list | verify | prune | adopt` (points-library P5): `library.list_lines`, `verify`, `prune` and `adopt`. `prune`
    and `adopt` change nothing without `--yes`; `verify` and `list` read only. `adopt` and a real prune wait while a job of
    the work dir goes."""
    from .paths import work_root
    if args.yes and args.plan:
        raise HeimdallError("--yes and --plan: one or the other")
    if args.json and args.action != "list":
        raise HeimdallError("--json is list's", hint="heimdall library list --json")
    if args.action in ("list", "verify") and (args.yes or args.duplicates):
        raise HeimdallError(f"--yes and --duplicates are prune's and adopt's, not {args.action}'s")
    if args.action == "adopt":
        if not args.scope:
            raise HeimdallError("adopt names the Run: heimdall library adopt <A>/<E>/<R>", hint="heimdall runs lists them")
        if args.duplicates:
            raise HeimdallError("--duplicates is prune's")
    if args.action in ("prune", "adopt") and args.yes and (going := house_status.runs_here(work_root())):
        raise HeimdallError(f"a job of this work dir is going (pid {going[0].get('pid')})",
                            hint="change the library when it has ended (heimdall runs lists it)")
    if args.action == "list" and args.json:
        print(house_render.render(library.list_rows(args.scope), library.LIST_COLUMNS, as_json=True))
        return 0
    if args.action == "list":
        lines = library.list_lines(args.scope)
    elif args.action == "verify":
        lines, problems = library.verify(args.scope)
        for line in lines:
            print(line)
        return 1 if problems else 0
    elif args.action == "prune":
        lines = library.prune(args.scope, yes=args.yes, duplicates=args.duplicates)
    else:
        from .plotdoc import rekey
        lines = library.adopt(args.scope, apply=args.yes, documents=rekey)
    for line in lines:
        print(line)
    return 0


def _record_config(folder: Path):
    """A record's errand and configuration, from its snapshot (read as configs/ is); its serial the folder's own."""
    snap = record_snapshot.read_snapshot(folder)
    key = snap["configuration"]
    with paths.configs_at(folder / "config"):                          # V179: read for its configuration
        errand = configmod.load(snap["config"], sets=list(snap.get("sets", [])), configuration=key)
    configuration = errand.pick(key)
    head = folder.name.split("_", 1)[0]
    if head.isdigit():                                      # a serial is location only: the folder's own
        configuration.serial = int(head)
    if tools_point.run_folders(errand, configuration).record.resolve() != folder.resolve():
        raise HeimdallError(f"{folder} is not where its config runs '{key}' ({tools_point.run_folders(errand, configuration).record})",
                       hint="the record's config has moved or been renamed: write its plot.toml by hand, or rerun it")
    return errand, configuration


def cmd_reproduce(args) -> int:
    """`heimdall reproduce records/…/<point>/provenance.json` (V77): the point again, exactly as it ran,
    into .cache/<A>/reproduce/<identity>/ (its own records/ and results/), never over the original; then
    each product compared with the original's. The setup must still be the one that ran (the identity
    the provenance records), else it says what changed (--why) and stops, unless --anyway. A random
    seed is the recorded one; any other seed follows from the identity, as it did."""
    import hashlib
    path = Path(args.provenance)
    if path.is_dir():
        path = path / "provenance.json"
    try:
        record_ = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise HeimdallError(f"cannot read {path}: {error}", hint="give a finished point's provenance.json")
    record.check_format(record_, path)
    from .paths import unportable
    config_file, key, name = unportable(record_["config_file"]), record_["configuration"], record_["point"]
    for line in record.revision_changes(record_.get("git", {})):    # the code may differ, though the setup does not
        print(f"warning: {line}", file=sys.stderr)
    given = list(record_.get("sets", []))                     # the -D overrides it ran with
    planned = session_plan.build_plans(RunRequest(config=config_file, overrides=tuple(given)), key)
    plan = next((p for p in planned.every if p.point.name == name), None)
    if plan is None:
        raise HeimdallError(f"configuration '{key}' has no point '{name}' any more", where=config_file)
    if plan.identity != record_["identity"]:
        print(f"the setup of {name} changed since it ran ({record_['identity'][:12]} → {plan.identity[:12]}):")
        for line in record.why(plan):
            print(f"  {line}")
        if not args.anyway:
            raise HeimdallError("not reproduced: this would be a different point", hint="--anyway runs today's setup with its seed")
    where = cache_root() / record_["project"] / "reproduce" / record_["identity"][:12]
    sets = []
    if planned.configuration.seed == "random":                      # in the file's own names
        sets = ["-D", f"cfgs.{key}.seed={record_['seed']}"]
    argv = [sys.executable, str(Path(__file__).resolve().parents[1] / "bin" / "run"), "run", config_file, key,
            "--points", name, "--rerun", *[x for item in given for x in ("-D", item)], *sets,
            *(["--plain"] if args.plain else [])]
    env = dict(os.environ, HEIMDALL_RECORDS=str(where / "records"), HEIMDALL_RESULTS=str(where / "results"))
    print(f"reproducing {record_['run']} · {key} · {name} (seed {record_['seed']}) in {where}", flush=True)
    code = subprocess.run(argv, env=env).returncode
    if code != 0:
        return code
    original, again_ = plan.res, where / "results" / plan.res.relative_to(results_root())

    same = True
    for made in sorted(f for f in again_.rglob("*") if f.is_file() and not f.name.endswith(".json")):
        rel = made.relative_to(again_)
        before = original / rel
        verdict = same_contents(before, made) if before.is_file() else "missing in the original"
        same = same and verdict in ("identical", "the same values")
        print(f"  {rel}: {verdict}")
    return 0 if same else 1


def same_contents(a: Path, b: Path) -> str:
    """Two products compared by what they hold (V77): a YODA file object by object (values and errors),
    a ROOT file histogram by histogram (uproot), anything else byte for byte. Bytes alone differ for
    the same physics: a sharded Rivet's merge order and ROOT's write times are in the files."""
    import hashlib
    if hashlib.sha256(a.read_bytes()).digest() == hashlib.sha256(b.read_bytes()).digest():
        return "identical"
    try:
        if a.name.endswith((".yoda", ".yoda.gz")):
            import yoda

            def table(path):
                out = {}
                for key, obj in yoda.read(str(path)).items():
                    vals = [obj.vals()] if hasattr(obj, "vals") else []
                    errs = [obj.errs()] if hasattr(obj, "errs") else []
                    out[key] = (obj.type(), repr(vals), repr(errs))
                return out
            return "the same values" if table(a) == table(b) else "differs"
        if a.suffix == ".root":
            import numpy as np
            import uproot

            def histograms(path):
                with uproot.open(path) as file:
                    return {k: np.asarray(file[k].values()).tolist() for k in file.keys(cycle=False)
                            if hasattr(file[k], "values") and callable(getattr(file[k], "values"))}
            return "the same values" if histograms(a) == histograms(b) else "differs"
    except ImportError:
        return "differs in bytes (not read: no yoda/uproot)"
    return "differs"


#: Commands whose arguments go on as they are: to make, to the stack's builder, to the shell function.
MOVED = {"doctor": "heimdall stack doctor checks the stack", "make": "heimdall build makes any goal"}
PASSED_ON = ("stack", "refresh", "quit", "cd")


def _described(top: argparse.ArgumentParser) -> argparse._SubParsersAction:
    """Each command's description is its help, said in full (`heimdall run --help`, `heimdall help run`)."""
    commands = next(a for a in top._actions if isinstance(a, argparse._SubParsersAction))
    helps = {a.dest: a.help for a in commands._choices_actions}
    for name, sub_parser in commands.choices.items():
        if not sub_parser.description and helps.get(name):
            sub_parser.description = helps[name][:1].upper() + helps[name][1:] + "."
    return commands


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
    if argv[0] in PASSED_ON:
        return argparse.Namespace(command=argv[0], rest=argv[1:], plain=plain, handler=HANDLERS[argv[0]])
    if argv[0] not in commands.choices:
        if argv[0].startswith("-"):
            return top.parse_args(argv)
        raise HeimdallError(f"no command '{argv[0]}'", hint=MOVED.get(argv[0]) or did_you_mean(argv[0], commands.choices)
                            or "heimdall help lists them")
    if argv[0] == "bifrost":                                       # -c, -b, -b@<toolkit> (runner/bifrost.py)
        from .bifrost import flags
        argv = [argv[0], *flags(argv[1:])]
    args = commands.choices[argv[0]].parse_intermixed_args(argv[1:])
    args.command = argv[0]
    args.plain = plain                                             # taken out of argv above: no subparser sees it
    args.argv = typed
    return args


#: The commands whose flags an errand file's [heimdall] gives (V188): those that read one config.
FLAGGED = ("run", "plot", "cluster", "status", "watch", "stop")
#: Options a file never sets: what it would name of itself, or change of itself (its own text does that).
UNFLAGGED = {"overrides", "worker", "configured", "as_configured", "serial_seen", "sweep_member", "help"}
#: What [heimdall] may set (the user, 2026-10-25): switches that say how you like a command to run, and keep.
PREFERENCES = ("rerun", "wait", "detach", "plain", "journal", "logs", "keep", "queued_to", "priority")
#: Every other option, by its dest, and why a file never sets it: a mode or a target is one command's job, a
#: selection one run's choice, and the study's own settings are [errand]'s keys.
NOT_PREFERENCES = {
    **dict.fromkeys(("plan", "why", "show_config", "status", "cancel",
                     "no_wait", "hold", "restat", "json"), ("a mode: what this one command does", "type it on the command line")),
    **dict.fromkeys(("card", "file", "with_file", "targets", "index", "resume", "forget", "dispatch"),
                    ("a target: what this one command acts on", "type it on the command line")),
    **dict.fromkeys(("points", "draw_sets", "stages"),
                    ("a selection: a part of the run, chosen when it is run",
                     "type it on the command line; a run's sets are [errand] draw = [...] or a configuration's draw")),
    "mark": ("the study's own setting", "a configuration's mark key, or [errand] mark = \"...\""),
    "head_to_head": ("the study's own setting", "[ranking] head_to_head = \"<cell>/<object>\" or \"all\""),
    "rerun_since": ("heimdall runs --resume's own", "heimdall runs --resume N gives it"),
    **dict.fromkeys(("overwrite", "new_serial"), ("an answer: one run's, to the question its Run asks",
                                                  "type it on the command line, or answer the question")),
}


def _options() -> dict[str, dict[str, argparse.Action]]:
    """Each FLAGGED command's options by their names (dest), --plain beside them (every command has it)."""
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
    as typed). `heimdall check` checks every command's."""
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
    every = {d for o in options.values() for d in o}
    mine: dict[str, tuple] = {}
    for key, value in table.items():
        if isinstance(value, dict):
            if key not in FLAGGED:
                raise HeimdallError(f"[heimdall.{key}]: no such command reads a config", where=where,
                               hint=did_you_mean(key, FLAGGED) or f"the commands: {', '.join(FLAGGED)}")
            continue
        dest = dest_of(key, every, "[heimdall]")
        if dest not in every:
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


def cmd_help(args) -> int:
    """`heimdall help [command]`: that command's help, or every command's one line."""
    top = parser()
    commands = _described(top)
    if not args.topic:
        top.print_help()
        return 0
    if args.topic not in commands.choices:
        raise HeimdallError(f"no command '{args.topic}'", hint=did_you_mean(args.topic, commands.choices) or "heimdall help lists them")
    if args.topic in PASSED_ON:
        print(f"heimdall {args.topic}: {commands.choices[args.topic].description}")
        if args.topic == "stack":
            print("  heimdall stack build [packages=@kit] [key=value…] [--dry-run]   the stack's builder (recipes/build_stack.py),\n"
                  "                                                              on a conda base (base=system: apt, a venv)\n"
                  "  heimdall stack build --base | --update-base                     the base only; its packages to their newest\n"
                  "  heimdall stack build packages=@core-conda                       the core ready-made from conda-forge\n"
                  "  heimdall stack list [@kit]                                       its recipes and what is installed\n"
                  "  heimdall stack status                                            each package, its release and state\n"
                  "  heimdall stack doctor [--quick] [--record] [--matrix]            what the stack can do, checked")
        return 0
    commands.choices[args.topic].print_help()
    return 0


def cmd_image(args) -> int:
    """`heimdall image [list]` and `heimdall image build [packages=@kit cores=N root_cores=N]` (image.py, V150)."""
    from . import image
    if args.action == "list":
        if args.settings:
            raise HeimdallError("heimdall image lists; heimdall image build packages=@kit builds")
        for line in image.listing():
            print(line)
        return 0
    given = dict(item.split("=", 1) for item in args.settings if "=" in item)
    if unknown := sorted(set(given) - {"packages", "cores", "root_cores"}) or [s for s in args.settings if "=" not in s]:
        raise HeimdallError(f"heimdall image build takes packages=, cores=, root_cores=, not {', '.join(unknown)}")
    return image.build(given.get("packages", "@primary"), given.get("cores", "0"), given.get("root_cores", "0"),
                       name=args.name, allow_dirty=args.dirty)


def cmd_recognise(args) -> int:
    """`heimdall recognise`: the work dirs this machine knows, by title (workdirs.py, V143)."""
    from . import workdirs
    if args.path_of:
        print(workdirs.path_of(args.path_of))
        return 0
    if args.forget:
        print(f"forgot {args.forget!r}: {workdirs.forget(args.forget)}")
        return 0
    if args.list:
        entries = workdirs.load()
        if not entries:
            print(f"no work dir recorded yet ({workdirs.registry_file()}): heimdall recognise <work dir>")
            return 0
        width = max(len(title) for title in entries)
        for title in sorted(entries, key=str.casefold):
            state = workdirs.state(entries[title])
            print(f"{title:{width}}  {entries[title]['path']}" + ("" if state == "work dir" else f"  ({state})"))
        return 0
    start = Path(args.path or ".").expanduser().resolve()
    if not start.is_dir():
        raise HeimdallError(f"{start} is not a folder", hint="heimdall recognise <work dir or a folder holding some>")
    inside = workdirs.enclosing(start)
    found = [inside] if inside else workdirs.scan(start)
    if args.title and len(found) != 1:
        raise HeimdallError(f"--as titles one work dir, and {len(found)} were found below {start}",
                       hint="name the work dir itself: heimdall recognise <work dir> --as <title>")
    if not found:
        print(f"no work dir in or below {start} ({workdirs.DEPTH} folders deep): heimdall setup <dir> makes one")
        return 0
    refused = 0
    for where in found:
        try:
            title, happened = workdirs.record(where, args.title)
        except HeimdallError as error:
            refused += 1
            print(error.render(), file=sys.stderr)
            continue
        print(f"{title}: {where} ({happened})")
    return 2 if refused else 0


def cmd_build(args) -> int:
    """`heimdall build`: make, in the work dir (or, --framework, Heimdall): the module programs and
    Rivet plugins, or Heimdall's apps and (--tests) its C++ tests."""
    from .paths import heimdall_root, work_root
    if args.tests and not args.framework:
        raise HeimdallError("--tests builds Heimdall's C++ tests", hint="heimdall build --framework --tests")
    where = heimdall_root() if args.framework else work_root()
    make = ["make", "-C", str(where), "--no-print-directory"]
    if shutil.which("make") is None:
        raise HeimdallError("make is not on PATH", hint="install it (build-essential; on macOS, Xcode's command line tools)")
    for step in (["clean"] if args.clean else []) + (["configure"] if args.configure else []):
        if subprocess.run(make + [step]).returncode:
            return 1
    goals = list(args.targets) or ["all"]
    goals += ["tests"] if args.tests and "tests" not in goals else []
    os.execvp("make", make + ["-j", str(args.jobs or os.cpu_count() or 1), *(["-n"] if args.plan else []), *goals])


def cmd_docs(args) -> int:
    """`heimdall docs`: one self-contained page in the forge (nothing built in Heimdall); `--drift`: what may have gone stale."""
    from . import knowledge
    if args.drift:
        found = knowledge.drift()
        for page, files in found:
            print(f"{page}: {', '.join(files)}")
        if not found:
            print(f"no page's code changed since {knowledge.crystal_commit()[:10]} without a live doc")
        return 0
    target = knowledge.build_site()
    print(target)
    if not args.no_open:
        import webbrowser
        webbrowser.open(target.as_uri())
    return 0


def _system_python() -> str:
    """The first python3 on PATH that is not the machine's venv's or base's: the stack's builder makes them."""
    from .paths import himinbjorg
    venvs = {str((himinbjorg() / "venv" / "bin").resolve())}
    if os.environ.get("HEIMDALL_VENV"):
        venvs.add(str((Path(os.environ["HEIMDALL_VENV"]) / "bin").resolve()))
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        candidate = Path(folder) / "python3"
        if folder and str(Path(folder).resolve()) not in venvs and candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return sys.executable


def cmd_stack(args) -> int:
    """`heimdall stack build|list|status|doctor`: the stack's builder (recipes/build_stack.py; on macOS
    recipes/platforms/mac/build.sh), and the stack's status and checks, under one noun."""
    import platform
    from .paths import heimdall_root
    rest = list(args.rest)
    action = rest.pop(0) if rest else "help"
    if action in ("help", "-h", "--help"):
        return cmd_help(argparse.Namespace(topic="stack"))
    if action == "status":
        from .doctor import stack_status, stack_toml
        if "--toml" in rest:
            print(stack_toml(), end="")
            return 0
        if "--json" in rest:
            from .doctor import STACK_COLUMNS, stack_rows
            print(house_render.render(stack_rows(), STACK_COLUMNS, as_json=True))
            return 0
        for line in stack_status():
            print(line)
        return 0
    if action == "doctor":
        return doctormod.main(quick="--quick" in rest, record_it="--record" in rest, show_matrix="--matrix" in rest)
    if action not in ("build", "list"):
        raise HeimdallError(f"no 'heimdall stack {action}'", hint=did_you_mean(action, ("build", "list", "status", "doctor"))
                       or "heimdall stack build|list|status|doctor")
    root = heimdall_root()
    if platform.system() == "Darwin" and action == "build":
        argv = ["bash", str(root / "recipes" / "platforms" / "mac" / "build.sh"), *rest]
    else:
        argv = [_system_python(), str(root / "recipes" / "build_stack.py"), *(["--list"] if action == "list" else []), *rest]
    os.execvp(argv[0], argv)


def cmd_shell_verb(args) -> int:
    """`heimdall refresh | quit | cd`: they change the shell they are typed in, which only gjallarhorn.sh's shell
    function can (env/heimdall_env.sh)."""
    from .paths import heimdall_root
    raise HeimdallError(f"heimdall {args.command} changes the shell it is typed in, so it is gjallarhorn.sh's shell function, "
                   "and this shell does not have it (a script, or a shell started from one)",
                   hint=f"source {heimdall_root() / 'gjallarhorn.sh'}")


def main(argv: list[str]) -> int:
    return _main(argv)


def cmd_setup(args) -> int:
    """`heimdall setup DIR` makes a work dir; `--refresh` brings one up to date (setup.py)."""
    if args.refresh:
        setupmod.refresh(Path(args.dir), yes=args.yes, ask=input if sys.stdin.isatty() else None)
        return 0
    added = setupmod.setup(Path(args.dir), assignment=args.assignment, git=args.git, adopt=args.adopt, name=args.name,
                           example=args.example)
    for line in setupmod.next_steps(Path(args.dir).expanduser().resolve(), added, args.assignment, args.git,
                                    example=args.example):
        print(line)
    return 0


def cmd_where(args) -> int:
    return setupmod.where(args.which)


def cmd_bifrost(args) -> int:
    from . import bifrost
    return bifrost.main(args)


def cmd_tools(args) -> int:
    """`heimdall tools [<name>]`: the tool folders, or one; `tools new <name> --from <tool>` makes one."""
    from . import tools_folders
    if args.what[:1] == ["new"]:
        if len(args.what) != 2 or not args.source:
            raise HeimdallError("heimdall tools new <name> --from <tool>", hint="--from a template folder (copied) or any tool (extended): heimdall tools lists them")
        print(f"made {tools_folders.new_folder(args.what[1], args.source, args.package, args.runs)}/tool.toml")
        return 0
    if len(args.what) > 1:
        raise HeimdallError("heimdall tools [<name>] | new <name> --from <tool>")
    if args.what:
        if args.json:
            raise HeimdallError("--json lists every folder", hint="heimdall tools --json")
        for line in tools_folders.folder_lines(args.what[0]):
            print(line)
        return 0
    print(house_render.render(tools_folders.folder_rows(), tools_folders.FOLDER_COLUMNS, as_json=args.json,
                       plain=not house_status.wants_colour(sys.stdout, args.plain)))
    return 0


def cmd_ls(args) -> int:
    if args.json:
        print(house_render.render(house.ls_rows(args.assignment), house.LS_COLUMNS, as_json=True))
        return 0
    for line in house.ls(args.assignment):
        print(line)
    return 0


def cmd_explain(args) -> int:
    for line in house_explain.explain(args.key):
        print(line)
    return 0


def cmd_context(args) -> int:
    from . import knowledge
    print(knowledge.context_text(), end="")
    return 0


def cmd_stop(args) -> int:
    return stop_named(args.job, args.hold, not args.no_wait)


def cmd_watch(args) -> int:
    return watch_named(args.job, args.file, args.plain, session_queue.live(args))


#: Each command's handler: parser() gives it to its subparser (`args.handler`), and _main calls it.
HANDLERS = {
    "run": cmd_run, "plot": cmd_plot, "stats": cmd_stats, "report": cmd_report, "rank": cmd_rank, "overlay": cmd_overlay,
    "diff": cmd_diff, "runs": cmd_runs, "cluster": cmd_cluster, "status": cmd_status, "show": cmd_show, "log": cmd_log,
    "mark": cmd_mark, "library": cmd_library, "clean": cmd_clean, "check": cmd_check, "ls": cmd_ls, "explain": cmd_explain,
    "help": cmd_help, "context": cmd_context, "docs": cmd_docs, "where": cmd_where, "setup": cmd_setup, "tools": cmd_tools,
    "build": cmd_build, "stack": cmd_stack, "image": cmd_image, "bifrost": cmd_bifrost, "recognise": cmd_recognise,
    "reproduce": cmd_reproduce, "watch": cmd_watch, "stop": cmd_stop,
    "refresh": cmd_shell_verb, "quit": cmd_shell_verb, "cd": cmd_shell_verb,
}
#: The commands whose pages --head-to-head names, for the command's drawing (statstable.flagged); rank reads its own.
HEAD_TO_HEAD = ("plot", "stats", "report")


def _main(argv: list[str]) -> int:
    if argv[:1] == ["__complete"]:                              # TAB in a loaded shell (complete.py): before anything else
        from .complete import answer
        return answer(parser(), argv[1:])
    try:
        args = parse(argv)
    except HeimdallError as error:
        print(error.render(), file=sys.stderr)
        return 2
    try:
        _ask_keep(args)
        if args.command != "setup" and (work := find_work()) is not None:
            if warning := setupmod.expects_warning(work):          # once per command (doc:layout)
                print(warning, file=sys.stderr)
        if args.command in ("run", "status") and args.config:
            opened(args, as_configured=args.command == "run" and args.as_configured)   # a record: its snapshot (V158)
        if (given := config_flags(args)):                 # V188: the file's own flags, where the command line has none
            print(f"heimdall: from [heimdall]: {' '.join(given)}", file=sys.stderr)
            _ask_keep(args)
        pages = args.command in HEAD_TO_HEAD and args.head_to_head
        with statstable.flagged({"head_to_head": args.head_to_head} if pages else {}):
            return args.handler(args)
    except HeimdallError as error:
        print(error.render(), file=sys.stderr)
        return 2
    except KeyboardInterrupt:                                      # Ctrl-C before a run catches it (V181)
        print("heimdall: stopped", file=sys.stderr)
        return 6
