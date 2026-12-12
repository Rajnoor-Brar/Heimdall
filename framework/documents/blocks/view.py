"""A view block's data (round 43 P5.1, moved from plot/figures/summary_model.py's `_view_images`): its view's figures as
the stats stage lists them (Inputs.views, statstable.view_jobs' entries; a declared view by its family, `metric`), one
model.Images a view: on the web page those its `where` puts on the summary (S) or the web page alone (H), the H ones
loaded lazily, each with its CSV; in the PDF the S ones drawn in a format it sets. A view the set does not draw has no
entry, and so no block, said nowhere."""

from __future__ import annotations

from ..model import Images


def images(views, name: str) -> list:
    out = []
    for view in dict.fromkeys(e["view"] for e in views if e["view"].split(":")[0] == name):
        web = [e for e in views if e["view"] == view and {"S", "H"} & set(e["where"])]
        if not web:
            continue
        printed = [(e["printed"], e["caption"], e.get("page", 1)) for e in web if "S" in e["where"] and e["printed"]]
        out.append(Images(f"view-{view.replace(':', '-')}", web[0]["title"],
                          [(e["path"], e["caption"], e["csv"], "S" not in e["where"]) for e in web],
                          only="" if printed else "html", printed=printed))
    return out


def fill(block, section, inputs):
    return images(inputs.views, block.view) or None
