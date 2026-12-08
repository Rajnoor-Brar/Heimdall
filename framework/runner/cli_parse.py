"""The command line read (rank 5): `parser`, every command's arguments and their help; `parse`, with a worker's own argv
and the shell verbs passed on; and the [heimdall] table's flags (`heimdall_flags`, `config_flags`). It binds no
handler: `cli.HANDLERS` holds them."""

from __future__ import annotations

import argparse
import functools

from . import formats, groups, paths, runs, session_jobs, session_plan
from . import config as configmod
from . import stages as stagesmod
from .errors import HeimdallError, did_you_mean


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


def queue_ref(text: str) -> str:
    """The argparse type of a queue named by `--merge`: `grand` (the grand queue, V486), or a job of the queue (JOB)."""
    return text.strip() if text.strip() == "grand" else job_ref(text)


def job_ref(text: str) -> str:
    """The argparse type of every option naming a job (JOB): its form checked, else refused with the forms."""
    text = text.strip()
    if not session_plan.job_form(text):
        raise argparse.ArgumentTypeError(f"'{text}' names no job: {session_jobs.RUN_FORMS}")
    return text


#: `--stages` of plot and stats: a plot document's own stages, the command's one by default.
DOCUMENT_STAGES_HELP = ("these of a plot document's stages, in their order, in place of {own} alone: stats, plot, report "
                        "(comma-separated)")


#: The words each command's --keep takes (paths.KEEP_WORDS are a run's; style is plot's own).
KEEPS = {"run": ("logs", "journal", "work", "cache"), "plot": ("cache", "style"), "stats": ("cache",)}


KEEP_HELP = ("also keep (comma-separated): logs, journal, work (a finished point's whole working folder) on run; "
             "cache (card checks, the plot stage's working files) on run, plot and stats; style "
             "(--with's style written into each document) on plot. Also heimdall.toml's and machine.toml's [run] keep")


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

    run = commands.add_parser("run", help="plan and run a configuration",
                              description="Plan and run a configuration. On a terminal a run is a job of its own, followed "
                                          "here (with --detach, in the background); a sweep of runs ([errand].sweep_runs) is a queue: a job, "
                                          "an entry in heimdall runs and a log a configuration, each started when the one "
                                          "before ends. With --plain, a pipe, cron, a Slurm job or HEIMDALL_DETACH=never, "
                                          "it runs in this process: a sweep is one job and one entry in heimdall runs, "
                                          "its configurations in turn.")
    run.add_argument("config", nargs="?", help="configs/<folder>/<E>[.toml], ./path from the work dir, or a record "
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
                     help="start the job in the background and return: heimdall runs -w follows it, heimdall runs -s stops it "
                          "(on a terminal, a job started without it leaves on d too)")
    run.add_argument("--worker", metavar="ID", help=argparse.SUPPRESS)       # a detached run's own process (V183)
    run.add_argument("--queued-to", metavar="JOB", type=job_ref,
                     help=f"queue the run in another's queue ({JOB_HELP}), in its last place: it starts, detached, when "
                          "the job it is behind ends (done, failed, stopped or lost; heimdall runs -s --hold holds it until "
                          "heimdall runs --dispatch)")
    run.add_argument("--queue", action="store_true", dest="grand",
                     help="join the grand queue: it starts, detached, when one of the queue's slots is free, first in "
                          "first out (heimdall runs --queue-slots K: how many at once)")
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
    run.add_argument("--with", choices=paths.WITH, dest="via",
                     help="how its points run: direct (here) or slurm (as Slurm jobs, sbatch: a pre job, a point per "
                          "array task, a finish job); default [run] with in heimdall.toml or machine.toml, else slurm on "
                          "a login node (machine.toml has [slurm]), else direct")
    run.add_argument("--here", action="store_true",
                     help="on a Slurm login node (machine.toml has [slurm]): run it on this node, not as Slurm jobs")
    run.add_argument("--force", action="store_true",
                     help="with --here on a login node: run beside the latest submission's jobs still pending or running; "
                          "with slurm: submit without checking the previous submission's jobs (a site whose squeue "
                          "fails), said and recorded in jobs.toml")
    run.add_argument("--on", metavar="SITE", help="send the work dir's inputs to its twin on SITE ([sites.SITE]), then run it there")
    run.add_argument("--via", metavar="PROFILE", dest="profile", help="with --on: reach the site by this ssh profile alone")
    run.add_argument("--overwrite-twin", action="store_true", help="with --on: send though a file changed on the twin")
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
    run.add_argument("--redraw", action="store_true",
                     help="draws every stats drawing again; measures nothing whose inputs are unchanged")
    run.add_argument("--wait", action="store_true",
                     help="a point another session is running: wait for it (default: skip it, naming who runs it)")
    run.add_argument("--journal", action="store_true",
                     help="also write every event but heartbeats to records/…/status.jsonl (for heimdall runs -w --file and "
                          "replay): about 2 MB a point per million events at one thread, for Pythia")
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
    draw.add_argument("--detach", action="store_true",
                      help="draw in the background: configured here, then a job of its own (heimdall runs lists it, "
                           "heimdall runs -w follows it); on a terminal a drawing is such a job anyway, followed here")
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
    measuring.add_argument("--redraw", action="store_true", help="draws every stats drawing again; measures nothing whose inputs are unchanged")
    measuring.add_argument("--plan", action="store_true", help="say each set, and whether it is kept or measured; read nothing")
    measuring.add_argument("--head-to-head", metavar="PAGE|all", dest="head_to_head",
                           help="the summary plays this page's curves pairwise (\"<stratum>/<object>\", an observable, or all), over [ranking].head_to_head")
    measuring.add_argument("--detach", action="store_true",
                           help="measure in the background: a job of its own (heimdall runs lists it, heimdall runs -w follows it)")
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
    overlay.add_argument("--style", metavar="FILE", help="a style file over framework/plot/style/base.toml")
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
                       help="configs to check (default: every configs/<folder>/*.toml with an [errand])")
    add_overrides(check)

    watch = commands.add_parser("watch", help="heimdall runs -w [JOB]: attach the live view to a running job")
    watch.add_argument("job", nargs="?", type=job_ref, metavar="JOB",
                       help=f"the running job to watch ({JOB_HELP}; default: the latest job)")
    watch.add_argument("--file", metavar="EVENTS.JSONL", help=WATCH_FILE_HELP)

    listed = commands.add_parser("runs", allow_abbrev=False,       # --1 is no --10
                                 help="the current list: the live, queued, held and paused jobs, each with its index [N]; with --5, --10, --20 or --50 "
                                      "the latest jobs, with --week or --month jobs of the last 7 or 28 days")
    listed.add_argument("job", nargs="?", type=job_ref, metavar="JOB",
                        help=f"a job's block and, on a terminal, its keys: heimdall runs -i JOB ({JOB_HELP}); a Slurm "
                             "submission's with its state, or <A>/<E>/<R> for a Run's latest submission")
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
    run_limits.add_argument("--pause", metavar="JOB", type=job_ref,
                            help="pause a running job as p in its view does: no point more starts, its running points "
                                 "end, then heimdall runs --resume continues it; a second --pause stops them at once")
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
    run_limits.add_argument("--sync", metavar="JOB", type=job_ref,
                            help="send a Slurm submission's Run (a JOB, or <A>/<E>/<R> for its latest) to the clients its "
                                 "[slurm] sync names, as its sync job does after the finish job")
    run_limits.add_argument("-i", "--index", metavar="JOB", type=job_ref,
                            help="a job's block, and on a terminal a prompt of what "
                                 "to do with it: watch, stop, pause, resume, run again, forget (the word typed to confirm)")
    run_limits.add_argument("--jobs", nargs=2, metavar=("JOB", "M"),
                            help="change a running job's points at once to M, while it runs (never stops a running "
                                 "point; lowering waits for them to end, unless --force)")
    run_limits.add_argument("--clean", action="store_true",
                            help="remove ended runs from the registry, whole chains of attempts, older than a day (--older, "
                                 "--all, --state choose; --plan only lists): their entries, logs and asks, never records/")
    run_limits.add_argument("--queue-slots", metavar="K", type=int, dest="queue_slots",
                            help="the grand queue's slots: how many of its jobs run at once (heimdall run … --queue joins it)")
    run_limits.add_argument("--merge", nargs=2, metavar=("Q1", "Q2"), type=queue_ref,
                            help="append queue Q1's waiting jobs, in order, after queue Q2's last (a job of each, or grand); "
                                 "Q1's running head stays")
    listed.add_argument("--queued-to", metavar="JOB", type=job_ref, dest="queued_to",
                        help=f"with --resume or --again: queue the relaunch in another's queue ({JOB_HELP}), in its last "
                             "place, as heimdall run --queued-to does")
    listed.add_argument("--priority", action="store_true",
                        help="with --queued-to: in that queue's first place, behind its head")
    listed.add_argument("--force", action="store_true",
                        help="with --jobs: the running points over M with the least progress stop now and run again later, "
                             "from their start")
    listed.add_argument("--older", metavar="DAYS", type=float,
                        help="with --clean: the chains whose last attempt ended more than DAYS ago (default 1)")
    listed.add_argument("--all", action="store_true", dest="every", help="with --clean: ended chains of any age")
    listed.add_argument("--keep-logs", action="store_true", help="with --clean: keep their logs")
    listed.add_argument("--plan", action="store_true", help="with --clean: list what it would remove, and remove nothing")
    listed.add_argument("--yes", action="store_true", help="with --clean: remove without asking")
    listed.add_argument("--file", metavar="EVENTS.JSONL", help="with -w: " + WATCH_FILE_HELP)
    listed.add_argument("--hold", action="store_true", help="with -s: " + STOP_HOLD_HELP)
    listed.add_argument("--no-wait", action="store_true", help="with -s: " + STOP_NO_WAIT_HELP)
    listed.add_argument("--state", metavar="S[,S]", help="only the runs (with --clean: the chains whose latest attempt is) at "
                        "these stages or in these states (live: every stage): "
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

    for action, about in LIBRARY:                                  # u-lib's (V487): once `heimdall u-lib ACTION`
        pool = commands.add_parser(action, help=about)
        if action == "adopt":
            pool.add_argument("scope", metavar="AER", help="the Run <A>/<E>/<R> whose complete points it takes in")
        else:
            pool.add_argument("scope", nargs="?", default="", metavar="A", help="an Assignment (default: every one)")
        if action in ("prune", "adopt"):
            pool.add_argument("--yes", action="store_true", help="do it (without it, it only says what it would do)")
            pool.add_argument("--plan", action="store_true", help="say what it would do (the default); do nothing")
        if action == "prune":
            pool.add_argument("--duplicates", action="store_true", help="also the <name>.adopted-duplicate folders adopt kept")
        if action == "list":
            pool.add_argument("--json", action="store_true", help="the entries as JSON, one object per entry")
        pool.set_defaults(yes=False, plan=False, duplicates=False, json=False)

    packed = commands.add_parser("archive", help="an assignment packed into archives/<A>-<date>.tar.gz (records with its "
                                                 "library, results, reports, a copy of its configs and modules), read back, "
                                                 "then cleared but its configs and modules")
    packed.add_argument("assignment", metavar="A", help="the Assignment")
    packed.add_argument("--plan", action="store_true", help="say what it would pack and clear; write nothing")
    packed.add_argument("--with-logs", action="store_true", help="the records' working folders (logs/) too")
    packed.add_argument("--keep", action="store_true", help="pack, and clear nothing")
    packed.add_argument("--yes", action="store_true", help="do it without asking for the word archive")
    unpacked = commands.add_parser("reinstate", help="an archive unpacked into a work dir whose assignment holds nothing "
                                                     "(this one, or --into): each member checked before a byte is written")
    unpacked.add_argument("file", metavar="FILE", help="the archive: its path, or its name in the work dir's archives/")
    unpacked.add_argument("--into", metavar="WORKDIR", help="the work dir to unpack it into (default: this one)")
    unpacked.add_argument("--plan", action="store_true", help="say what it would write; write nothing")
    unpacked.add_argument("--yes", action="store_true", help="do it without asking for the word reinstate")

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


    hepdata = commands.add_parser("hepdata", help="a HEPData record's YAML archive into datasets/hepdata/, listed in datasets.toml",
                                  description="Fetches a record's YAML archive from HEPData (its size said first) into "
                                              "datasets/hepdata/ins<N>v<V>.<ending>, and lists it in datasets.toml (its "
                                              "url pinned to the version, its sha256), so heimdall utils setup fetches it "
                                              "elsewhere. A map value \"hepdata:ins<N>v<V>/d01-x01-y01\" then draws its "
                                              "table. --list names its objects from the saved file, with no network.")
    hepdata.add_argument("record", help="ins<N> (its latest version) or ins<N>v<V>")
    hepdata.add_argument("--list", action="store_true", help="the saved record's objects, read from datasets/hepdata/")

    folders_ = commands.add_parser("tools", help="every tool folder: the work dir's tools/, Himinbjorg's, Heimdall's",
                                   description="Each tool folder by name, nearest first: a work dir's tools/<name>/, the "
                                               "Himinbjorg's tools/<name>/, Heimdall's framework/tools/<name>/. A nearer "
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
    joined = commands.add_parser("unify", help="a fetched Run copied into this work dir's records, under its next number")
    reach = commands.add_parser("sites", help="each ssh profile of a site tried: which answer, how fast, which is in use")
    twin.add_argument("action", choices=("init", "send", "do"))
    for each in (twin, fetch, joined, reach):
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
    joined.add_argument("run", metavar="A/E/R")
    joined.add_argument("--as", dest="as_", metavar="A/E/R", help="the number it takes here")
    build = commands.add_parser("build", help="compile the work dir's module programs and Rivet plugins (make all)")
    build.add_argument("targets", nargs="*", help="make goals: all (the default), docs, or one source, <path>/<X>.exe or <path>/<x>.so")
    build.add_argument("--framework", action="store_true", help="Heimdall's apps instead (framework/Apps/)")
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
                                 description="An image holds a clean copy of this Heimdall and a Himinbjorg built "
                                             "inside it; it lives in Himinbjorg's images/. The runtime is the "
                                             "system's (apptainer, or singularity). gjallarhorn --image <name> [title] "
                                             "runs a shell in one; [slurm] image runs heimdall run --with slurm's jobs in one.")
    images.add_argument("action", nargs="?", choices=("list", "build"), default="list")
    images.add_argument("settings", nargs="*", metavar="KEY=VALUE",
                        help="build: packages=@kit (default @primary), cores=N, root_cores=N")
    images.add_argument("--name", default="", help="build: the image's name (default: the toolkit's)")
    images.add_argument("--dirty", action="store_true", help="build: take uncommitted changes as they are")

    where = commands.add_parser("where", help="which Heimdall and which work dir this shell sees")
    which = where.add_mutually_exclusive_group()
    which.add_argument("--heimdall", action="store_const", const="heimdall", dest="which", help="only Heimdall's folder")
    which.add_argument("--work", action="store_const", const="work", dest="which", help="only the work dir (exit 2 outside one)")
    return groups.grouped(top, commands)


#: The library's actions, u-lib's commands (V487), each with its help.
LIBRARY = (("list", "the points library's points, and who links them"),
           ("verify", "the library's points checked: complete for their keys, their links resolving (it reports only)"),
           ("prune", "the library's points no Run links, removed (it only says what it would do unless --yes)"),
           ("adopt", "a Run's complete points taken into the library (it only says what it would do unless --yes)"))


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
    argv, group = groups.ungrouped(argv, "--worker" in argv, commands.helps)
    if argv[0] in PASSED_ON:
        return argparse.Namespace(command=argv[0], rest=argv[1:], plain=plain, group=group)
    if argv[0] not in commands.choices:
        if argv[0].startswith("-"):
            return top.parse_args(argv)
        raise HeimdallError(f"no command '{argv[0]}'", hint=did_you_mean(argv[0], commands.choices)
                            or "heimdall help lists them")
    if argv[0] == "bifrost":                                       # -c, -b, -b@<toolkit> (runner/bifrost.py)
        from .bifrost import flags
        argv = [argv[0], *flags(argv[1:])]
    groups.refuse_retired(argv[0], argv[1:])
    args = commands.choices[argv[0]].parse_intermixed_args(argv[1:])
    args.command = argv[0]
    args.group = group
    args.plain = plain                                             # taken out of argv above: no subparser sees it
    args.argv = groups.canonical(typed)                            # stored and replayed in the group form (V487)
    return args


#: The commands whose flags an errand file's [heimdall] gives (V188): those that read one config.
FLAGGED = ("run", "plot", "status", "watch", "stop")


#: Options a file never sets: what it would name of itself, or change of itself (its own text does that).
UNFLAGGED = {"overrides", "worker", "configured", "as_configured", "serial_seen", "sweep_member", "help"}


#: What [heimdall] may set (the user, 2026-10-25): switches that say how you like a command to run, and keep.
PREFERENCES = ("rerun", "wait", "detach", "plain", "journal", "logs", "keep", "queued_to", "priority")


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
