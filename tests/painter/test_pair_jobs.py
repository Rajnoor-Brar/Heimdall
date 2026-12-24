"""A view of pages by the pair is drawn by a job a pair, side by side, and a job that joins them: the same images, one PDF
of every page in order and one CSV, as one job draws them; a pair drawn stays drawn when another is not."""

from __future__ import annotations

import shutil
import subprocess
from types import SimpleNamespace

import pytest

from painter.draw import pool
from painter.draw.graph import Graph
from painter.draw.stamps import Stamps
from painter.figures import views as drawer
from plots import statstable
from stats import folders, views
from test_views import context, ranked_set  # noqa: F401  (fixtures)

pytestmark = pytest.mark.skipif(not shutil.which("pdfunite"), reason="poppler's pdfunite joins the pairs")
VIEW = "duet_slices"
PAIRS = ["generator-pdf", "generator-tune", "pdf-tune"]


@pytest.fixture
def made(ranked_set, tmp_path):
    folder, ranked, _, _ = ranked_set
    numbers = tmp_path / "s" / "numbers"
    shutil.copytree(folder, numbers)
    return SimpleNamespace(numbers=numbers, best_n=5, ranked=ranked, values={}, views=((views.catalogue()[VIEW], ""),))


def jobs(made, look, work):
    return statstable.view_jobs(made, ["png", "pdf"], look, "g", True, work=work)


def draw(made, look, work, **kw):
    listed, shown = jobs(made, look, work)
    book = Stamps(made.numbers.parent, ["png", "pdf"], path=made.numbers / "stamps.json")
    return pool.run(Graph(listed), workers=2, stamps={"g": book}, **kw), listed, shown


def files(made) -> dict:
    root = folders.views_of(made.numbers) / VIEW
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def words(path) -> list[str]:
    said = subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, encoding="utf-8", check=True)
    return said.stdout.split("\f")


def test_the_pairs_jobs_make_what_one_job_makes(made, context, tmp_path):
    look = context.look
    outcome, (alone,), shown_alone = draw(made, look, None)                  # no working folder: one job, as before
    assert not outcome.failed
    one, book = files(made), folders.views_of(made.numbers) / VIEW / f"{VIEW}.pdf"
    pages = words(book)
    shutil.rmtree(folders.views_of(made.numbers))
    (made.numbers / "stamps.json").unlink()
    outcome, listed, shown = draw(made, look, tmp_path / "work")
    assert not outcome.failed and [j.id for j in listed] == [*(f"g:view:{VIEW}:{p}" for p in PAIRS), alone.id]
    assert listed[-1].needs == tuple(j.id for j in listed[:-1])
    assert sum(j.pages for j in listed[:-1]) == alone.pages > len(PAIRS)
    two = files(made)
    assert two.keys() == one.keys() and shown == shown_alone
    assert [n for n in one if one[n] != two[n]] == [f"{VIEW}.pdf"] and words(book) == pages and len(pages) > 3
    shutil.rmtree(tmp_path / "work")                                          # the same bytes from the same numbers
    (made.numbers / "stamps.json").unlink()
    draw(made, look, tmp_path / "work")
    assert files(made) == two


def test_a_pair_drawn_is_kept_when_another_fails_and_drawn_once(made, context, tmp_path, monkeypatch):
    real = drawer.draw_pair

    def broken(name, folder, pair, *args, **kwargs):
        if pair == PAIRS[1]:
            raise RuntimeError("drawn wrong on purpose")
        return real(name, folder, pair, *args, **kwargs)
    monkeypatch.setattr(drawer, "draw_pair", broken)
    listed, _ = jobs(made, context.look, tmp_path / "work")
    book = Stamps(made.numbers.parent, ["png", "pdf"], path=made.numbers / "stamps.json")
    outcome = pool.run(Graph(listed), workers=1, stamps={"g": book})
    assert list(outcome.failed) == [f"g:view:{VIEW}:{PAIRS[1]}"] and list(outcome.skipped) == [listed[-1].id]
    assert any(n.startswith(PAIRS[0]) for n in files(made)) and f"{VIEW}.pdf" not in files(made)
    monkeypatch.setattr(drawer, "draw_pair", real)
    outcome, listed, _ = draw(made, context.look, tmp_path / "work")
    assert outcome.kept == {f"g:view:{VIEW}:{p}" for p in (PAIRS[0], PAIRS[2])} and not outcome.failed
    assert f"{VIEW}.pdf" in files(made)


def test_without_pdfunite_one_job_draws_them_all(made, context, tmp_path, monkeypatch):
    monkeypatch.setattr(drawer.shutil, "which", lambda name: None)
    assert [j.id for j in jobs(made, context.look, tmp_path / "work")[0]] == [f"g:view:{VIEW}:{VIEW}"]
