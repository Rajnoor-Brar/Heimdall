"""The Sites page (round 68): what this machine knows of a site is read from its files, a button is a command about
that site, and the app reaches none itself."""

from __future__ import annotations

import pytest
from test_pages import on, records, rest  # noqa: F401

from core.offices import site
from core.primitives import paths
from core.ui import sites_facts
from core.ui.screens.sites import SiteCard
from core.ui.widgets.chips import Chips

MACHINE = """[sites.lab]
ssh = ["lab", "lab-vpn"]
with = "slurm"
[sites.desk]
ssh = ["desk"]
"""


@pytest.fixture
def sites(scratch, monkeypatch, records):  # noqa: F811
    machine, work = scratch / "sites_himinbjorg", scratch / "sites_work"
    for root in (machine, work):
        root.mkdir(parents=True, exist_ok=True)
    (machine / "machine.toml").write_text(MACHINE, encoding="utf-8")
    (work / "heimdall.toml").write_text('[work]\nname = "w"\n[sites.lab]\nwork = "/far/w"\n', encoding="utf-8")
    monkeypatch.setenv(paths.MACHINE_VAR, str(machine))
    monkeypatch.setattr(paths, "find_work", lambda *a, **k: work)
    monkeypatch.setattr(site, "ssh_argv", lambda *a, **k: pytest.fail("the app reached a site itself"))
    return machine, work


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_a_site_says_what_its_files_say(sites):
    machine, work = sites
    lab, desk = sites_facts.every()
    assert lab.twin == "/far/w" and desk.twin == ""
    assert "has not answered yet" in lab.lines[0] and "none for this work dir" in desk.lines[3]
    assert [k for k, _ in desk.acts] == ["check"]
    write(machine / "sites" / "lab.toml", 'profile = "lab-vpn"\ntime = "2026-01-01T10:00:00+00:00"\n')
    write(work / "sites" / "lab" / "sync.toml", 'site = "lab"\ntime = "2026-01-02T10:00:00+00:00"\n')
    (work / "sites" / "lab" / "records" / "Demo" / "jets" / "01_a").mkdir(parents=True)
    for n, day in enumerate(("01", "03")):
        write(machine / "inbox" / "lab" / "w" / "records" / "Demo" / "jets" / f"0{n}_b" / "sync.toml", f'time = "2026-01-{day}T10:00:00+00:00"\n')
    lab = sites_facts.every()[0]
    assert "through lab-vpn" in lab.lines[0] and "lab-vpn, lab" in lab.lines[2]
    assert "1 Run," in lab.lines[-1] and "1 more pushed" in lab.lines[-1]
    assert "unify" in [k for k, _ in lab.acts]


def test_a_button_is_a_command_about_its_site(sites):
    async def do(app, pilot):
        page, out = app.base("#p-sites"), []
        cards = list(page.query(SiteCard))
        lab = cards[0].query_one(Chips)
        for key in ("send", "run"):
            lab.post_message(Chips.Pressed(lab, key))
            await rest(app, pilot)
            out.append(page.form.text)
        await pilot.click(cards[1])
        await rest(app, pilot)
        return out, page.form.text, page.site, [c.has_class("on") for c in cards]
    out, other, chosen, lit = on(do, page="sites")
    assert out == ["heimdall site send lab", "heimdall site do lab -- run Demo/jets --with slurm"]
    assert (other, chosen, lit) == ("heimdall site do desk -- run Demo/jets --with slurm", "desk", [False, True])


def test_with_no_site_the_page_says_how_to_make_one(sites):
    (sites[0] / "machine.toml").write_text("", encoding="utf-8")

    async def do(app, pilot):
        page = app.base("#p-sites")
        return len(page.query(SiteCard)), str(page.query_one("#sites .card").render())
    count, said = on(do, page="sites")
    assert count == 0 and "[sites.hpc]" in said and "No site yet" in said


def test_a_file_put_right_and_a_site_added_are_seen(sites):
    machine, _ = sites

    async def do(app, pilot):
        page, out = app.base("#p-sites"), []
        for text in ("[sites.lab\n", MACHINE + '[sites.third]\nssh = ["third"]\n'):
            (machine / "machine.toml").write_text(text, encoding="utf-8")
            await page.look()
            await rest(app, pilot)
            arg = next(a for a in page.known["site"].positionals if a.dest == "site")
            out.append((bool(page.wrong), [card.facts.name for card in page.query(SiteCard)], arg.choices))
        return out
    broken, right = on(do, page="sites")
    assert broken[0] and broken[1] == []
    assert right == (False, ["lab", "desk", "third"], ("lab", "desk", "third"))
