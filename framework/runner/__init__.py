"""The runner (doc:runner).

One flat package. A module imports only from its own rank or a lower one, with no cycles. `RANKS` is
the one table of ranks: tests/runner/test_imports.py enforces it, and tests/runner/test_docs.py holds
doc:runner to it. A tool folder's plugin (render.py, backend.py) may import only `PLUGINS_MAY_IMPORT`.
"""

RANKS = {
    "errors": 0, "cards": 0, "paths": 0, "schema": 0, "hepfiles": 0, "formats": 0, "palettes": 0, "plugins": 0,
    "shellrc": 0, "image": 0, "fileio": 0, "colormaps": 0,
    "config": 1, "config_model": 1, "config_chain": 1, "config_imports": 1, "config_check": 1, "request": 1,
    "quantities": 1, "values": 1, "sweep": 1, "sweep_sets": 1, "labels": 1, "events": 1, "workdirs": 1, "runs": 1,
    "runs_recorder": 1, "knowledge": 1, "progress": 1, "derived": 1,
    "tools": 2, "tools_packages": 2, "tools_folders": 2, "tools_cards": 2, "tools_point": 2, "tools_argv": 2,
    "tools_check": 2, "identity": 2,
    "execute": 3, "execute_prelim": 3, "point_live": 3, "launch": 3, "job_state": 3, "quorum": 3, "stopping": 3, "status": 3, "record": 3, "record_snapshot": 3, "library": 3,
    "jobqueue": 3, "archive": 3, "results": 3, "serials": 3,
    "watch": 4, "watch_reducer": 4, "plot": 4, "plot_figures": 4, "plot_style": 4, "look": 4, "plot_data": 4, "plot_checks": 4,
    "plot_pages": 4, "overlay": 4, "measure": 4, "plotdoc": 4, "statstable": 4, "measures": 4, "measure_job": 4, "rankcmd": 4, "report": 4,
    "report_sources": 4, "report_plan": 4, "report_fill": 4, "stats_pages": 4, "post": 4,
    "cluster": 4, "cluster_probe": 4, "site": 4, "launch_read": 4,
    "cli": 5, "cluster_watch": 5, "cli_parse": 5, "groups": 5, "cli_plot": 5, "cli_runs": 5, "cli_house": 5, "session": 5, "run_phases": 5, "session_plan": 5,
    "session_jobs": 5, "launch_view": 5, "session_signals": 5, "session_queue": 5, "stages": 5, "configure": 5, "complete": 5,
    "house": 5, "house_render": 5, "house_explain": 5, "house_status": 5, "house_clean": 5, "diffcmd": 5, "docs": 5,
    "setup": 5, "doctor": 5, "bifrost": 5,
}

PLUGINS_MAY_IMPORT = {"errors", "cards", "paths", "quantities", "values", "labels", "hepfiles", "palettes", "colormaps"}
