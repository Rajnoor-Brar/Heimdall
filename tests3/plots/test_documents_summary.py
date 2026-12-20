"""Round 43 P5.2: the summary preset filled from a set (plot/figures/summary_model.summary_inputs): results first and
the method last; its findings the ranking's own numbers, each linked to the method line that made it; the PDF's and
the web page's numbers the same (R43's E-5)."""

from __future__ import annotations

import random
import re
from pathlib import Path

import pytest

matplotlib = pytest.importorskip("matplotlib")
matplotlib.use("Agg")

from documents import blocks, build, model, prose  # noqa: E402
from documents import html as dhtml  # noqa: E402
from documents import tex as dtex  # noqa: E402
from painter.figures import scale  # noqa: E402
from plots.summary import summary_engine
from plots.summary import summary_model
from plots.look import resolve  # noqa: E402
from stats import ranking  # noqa: E402

LOOK = resolve("stats")
SHOWERS = ("0.5", "1.0", "2.0")


def rows() -> list[dict]:
    """Six points (a tune, a shower scale) over four observables of one leaderboard; the scale matters, the tune less."""
    draw = random.Random(3)
    out = []
    for tune in ("A", "B"):
        for shower in SHOWERS:
            scale = 1.0 + abs(float(shower) - 1.0)
            for k in range(1, 5):
                out.append({"page": f"d{k:02d}", "stratum": "", "object": f"/RIVET_TEST/d{k:02d}-x01-y01",
                            "curve": f"tune {tune}, $k_{{T}}$ {shower}", "point": f"tune{tune}_shower{shower}", "reference": "data",
                            "is_reference": False, "bins": 10, "chi2": 0.0, "ndf": 10,
                            "chi2_ndf": scale * draw.uniform(1.0, 4.0), "log_yield_ratio": scale * draw.uniform(0.0, 0.3),
                            "log_dev_shrunk": scale * draw.uniform(0.0, 0.3), "tilt": draw.uniform(0.0, 0.3),
                            "peak_pull2": scale * draw.uniform(1.0, 9.0)})
    return out


VALUES = {f"tune{t}_shower{s}": {"tune": t, "shower": s} for t in ("A", "B") for s in SHOWERS}
#: The strata view's figure as statstable.view_jobs lists it (the stats stage draws it; here it is only named).
VIEWS = [{"view": "strata", "title": "Strata", "path": "views/strata/strata_01.svg", "caption": "page 1",
          "csv": "views/strata/strata.csv", "where": "SH", "printed": "", "page": 1}]


@pytest.fixture(scope="module")
def made():
    rs = rows()
    ranked = ranking.rank(summary_model.rows_of(rs), ranking.settings_of({}), None, VALUES)
    inputs = summary_engine.summary_inputs(rs, "a study · its set", ranked, views=VIEWS)
    tree = build.keep(build.build("summary"), inputs.facts_of_set)
    filled = blocks.fill(tree, inputs)
    return ranked, inputs, model.shown(tree, filled), filled


def test_the_summary_is_results_first_and_the_method_last(made):
    _, _, shown, _ = made
    parts = [p.id for p in shown.parts if not p.appendix]
    assert parts[0] == "overview" and parts[-1] == "method"
    assert parts.index("marginals") < parts.index("wrong") < parts.index("method")
    sections = [s.id for _, s in shown.sections()]
    assert "baseline" not in sections and "head-to-head" not in sections      # no baseline, no match: left out


def test_the_findings_are_the_rankings_own_numbers(made):
    ranked, inputs, _, _ = made
    leader = next(p for p in ranked.points if p.rank == 1)
    second = next(p for p in ranked.points if p.rank == 2)
    said = inputs.fields["overview"]
    assert (said["leader_loss"], said["second_loss"]) == (leader.loss, second.loss) and "$k_{T}$" in said["leader"]
    assert said["ratio"] == pytest.approx(second.loss / leader.loss)
    assert inputs.fields["marginals"]["quantities"] == len(ranked.marginals)
    assert inputs.fields["strata"]["page"] == leader.worst_page


def test_where_it_goes_wrong_says_the_leaders_worst_observable_beside_its_view(made):
    ranked, _, shown, filled = made
    wrong = next(s for _, s in shown.sections() if s.id == "strata")
    assert [b.KIND for b in wrong.blocks if filled.has(b.id)] == ["view", "prose"]
    leader = next(p for p in ranked.points if p.rank == 1)
    assert filled.data[wrong.blocks[1].id]["page"] == leader.worst_page


def test_each_findings_number_links_its_method_line_and_that_line_is_there(made):
    _, inputs, shown, filled = made
    page = dhtml.render(shown, filled, scale.Scale(LOOK), Path("."))
    links = set(re.findall(r'href="#(method-[a-z_]+)"', page))
    assert links and all(f'id="{link}"' in page for link in links), links


def test_the_pdfs_and_the_pages_findings_say_the_same_numbers(made):
    _, inputs, shown, filled = made
    page = dhtml.render(shown, filled, scale.Scale(LOOK), Path("."))
    files = dtex.project(shown, filled, scale.Scale(LOOK), "pdflatex")
    tex = "\n".join(text for name, text in files.items() if name.startswith("sections/"))
    said = inputs.fields["overview"]
    for number in (said["leader_loss"], said["second_loss"], said["ratio"]):
        assert prose.shown(number) in page and prose.shown(number) in tex, number


def test_a_points_label_in_a_finding_is_set_as_its_tables_set_it(made):
    """A label's mathtext (the copy's anti-$k_{T}$, round 43 P5.4) is math in the PDF and HTML on the page, never the raw dollars."""
    _, _, shown, filled = made
    page = dhtml.render(shown, filled, scale.Scale(LOOK), Path("."))
    files = dtex.project(shown, filled, scale.Scale(LOOK), "pdflatex")
    finding = re.search(r'<div class="prose" id="overview\.2">(.*?)</div>', page, re.S)[1]
    assert "$" not in finding and "<sub>" in finding, finding
    tex = next(text for name, text in files.items() if name.startswith("sections/") and "overview" in name)
    assert r"$k_{T}$" in tex and r"\$k" not in tex
