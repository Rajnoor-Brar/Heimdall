"""framework/documents/blocks — each block kind's fill (round 43 P5.1, R43 § Building a document): `fill(block, section,
inputs)` gives the block's data, or None when it has nothing to show (it is left out, and a section with nothing left
is: model.shown). A block draws nothing: a view's figures are drawn by the stats stage, in the same pass.

`Inputs` is what the caller hands the engine, read from the set (documents imports no plot): its title, tiles and
facts, its tables by id (their items: model.Table, Ranking, Text), its views' figures as the stats stage lists them,
the method record (a model.Text a stage, keyed `method-<stage>`), the templates' fields by section, the notes, the
page's meta, the work dir (a files block's paths are under it) and the set's facts for `when` (build.WHEN).

`fill(document, inputs)`: every block of `document` filled, as a model.Filled.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .. import model as m
from . import contents, files, prose, raw, record, table, tiles, title, view

#: Each kind's fill; round 57's kinds have none (build refuses them).
FILLS = {"title": title.fill, "contents": contents.fill, "prose": prose.fill, "tiles": tiles.fill, "view": view.fill,
         "table": table.fill, "record": record.fill, "files": files.fill, "raw": raw.fill}


@dataclass
class Inputs:
    title: dict = field(default_factory=dict)            # title, subtitle, kicker
    tiles: list = field(default_factory=list)            # (value, label) a tile
    facts: list = field(default_factory=list)            # sentences under the tiles
    tables: dict = field(default_factory=dict)           # table id → its items
    views: list = field(default_factory=list)            # the views' figures, each a dict (view, title, path, caption, csv, where, printed, page)
    record: list = field(default_factory=list)           # model.Text a stage of the method record
    fields: dict = field(default_factory=dict)           # section id → its templates' fields
    notes: dict = field(default_factory=dict)            # note key → its text
    meta: dict = field(default_factory=dict)             # the page's crumbs, links, version, date, stamp, colours
    root: Path | None = None                              # the work dir: a files block's paths are under it
    facts_of_set: dict = field(default_factory=dict)     # build.WHEN's facts


def fill(document: m.Document, inputs: Inputs) -> m.Filled:
    """Every block of `document` (the front's and each section's) filled from `inputs`; a block with nothing to show
    left out of the data."""
    data = {}
    for section, block in [(None, b) for b in document.front] + list(document.blocks()):
        made = FILLS[block.KIND](block, section, inputs)
        if made is not None:
            data[block.id] = made
    return m.Filled(data, dict(inputs.notes), dict(inputs.fields), dict(inputs.meta))
