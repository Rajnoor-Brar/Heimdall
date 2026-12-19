"""`runner`, kept for what imports it from outside the tree (round 61; questions L1 and L2, answered a).

Each module here *is* the new tree's module of that name (`sys.modules` aliased, never a copy), so an error a plugin
raises is the tree's own `HeimdallError`. What may import it:

* a tool folder's plugin (render.py, backend.py, provider.py), Heimdall's or a work dir's: `PLUGINS_MAY_IMPORT`;
* rt2yd's program (`framework/bin/rt2yd`: `errors`, `formats`), whose bytes are in every identity of a chain that
  runs it (L1);
* your own scripts' `from runner import results` (L2).

Nothing in the tree imports it (pyproject.toml's contract "the tree never imports runner").
"""

PLUGINS_MAY_IMPORT = {"errors", "cards", "paths", "quantities", "values", "labels", "hepfiles", "palettes", "colormaps"}
#: Each kept name and the module it is.
KEPT = {"errors": "core.primitives.errors", "paths": "core.primitives.paths", "hepfiles": "core.primitives.hepfiles",
        "palettes": "core.primitives.palettes", "colormaps": "core.primitives.colormaps",
        "labels": "core.primitives.labels", "values": "core.primitives.values", "formats": "core.primitives.formats",
        "quantities": "core.errand.quantities", "cards": "core.tools.cards", "results": "core.tools.results"}
