"""External compatibility names for the converter and result-reading scripts. The tree imports the new API."""

KEPT = {"errors": "core.primitives.errors", "formats": "core.primitives.formats", "results": "core.tools.results"}

#: Tool plugins may import these new API modules; only errors also has a runner alias.
PLUGINS_MAY_IMPORT = {"core.primitives.errors", "core.tools.cards", "core.primitives.paths",
                      "core.errand.quantities", "core.primitives.values", "core.primitives.labels",
                      "core.primitives.hepfiles", "core.primitives.palettes", "core.primitives.colormaps"}
