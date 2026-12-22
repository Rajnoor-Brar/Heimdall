"""--why and heimdall utils check (V57): what changed since a point completed; every configuration planned."""

from __future__ import annotations


import pytest

from core.cli import parse as cli_parse
from core.cli import drawing as cli_plot
from core.primitives import fileio
from core.tools import identity
from core.tools import record

from helpers import plan, raw, file_text


@pytest.fixture(autouse=True)
def own_output(scratch, monkeypatch):
    """Each test's points under its own output/: a completed point must not be another test's."""
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "records"))
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))


def completed(data, scratch):
    """Plan the point and record it complete, as execute.run_point does at the end."""
    _, _, p = plan(data, scratch)
    p.identity = identity.identity(p)
    p.out.mkdir(parents=True, exist_ok=True)
    record.write_identity(p)
    fileio.write_atomic(record.complete_marker(p), p.identity + "\n")
    return p


def test_the_identity_is_the_hash_of_its_recorded_parts(scratch):
    p = completed(raw(), scratch)
    import hashlib, json
    parts = json.loads(record.identity_record(p).read_text(encoding="utf-8"))
    assert parts.pop("format") == record.FORMAT                           # the file's own version, outside the hashed parts
    assert hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest() == p.identity
    assert record.why(p) == []                                           # complete: nothing to say


def test_why_names_what_changed(scratch):
    completed(raw(), scratch)
    _, _, again = plan(raw(errand__event_count=20, tools__rivet__analyses=["photo_eic:R=0.4"]), scratch)
    again.identity = identity.identity(again)
    lines = record.why(again)
    assert "events: 10 → 20" in lines
    assert any(l.startswith("tools.rivet.analyses: ") and "R=0.4" in l for l in lines)
    assert any("Main:numberOfEvents = 20" in l and l.startswith("tools.pythia.card: +") for l in lines)


def test_why_without_a_record(scratch):
    _, _, p = plan(raw(), scratch)
    p.identity = identity.identity(p)
    assert "never run" in record.why(p)[0]


def test_check_plans_every_configuration_and_fails_with_2(scratch, capsys):
    ok = cli_parse.parse(["utils", "check", "Demo/jets", "Demo/validation"])
    assert cli_plot.cmd_check(ok) == 0
    bad = scratch / "bad.toml"
    bad.write_text(file_text(raw(errand__cfgs__one__sweeps=["pfd"])), encoding="utf-8")
    assert cli_plot.cmd_check(cli_parse.parse(["utils", "check", str(bad)])) == 2
    out = capsys.readouterr().out
    assert "ok    Demo/jets: 13 configuration(s)" in out and "FAIL  " + str(bad) in out


def test_an_identity_records_format_is_not_in_it_and_a_newer_one_is_refused(scratch):
    """The record's `format` is not a part of the identity: --why says nothing changed; a record without it,
    or written by a newer Heimdall, is refused with a hint."""
    import json
    from core.primitives.errors import HeimdallError
    p = completed(raw(), scratch)
    file = record.identity_record(p)
    written = json.loads(file.read_text(encoding="utf-8"))
    assert written["format"] == record.FORMAT == 3
    record.complete_marker(p).unlink()                                     # a failed attempt: not complete, so --why compares the parts
    assert record.why(p) == ["nothing changed since it last ran: it did not complete (failed or stopped)"]
    file.write_text(json.dumps({k: v for k, v in written.items() if k != "format"}), encoding="utf-8")
    with pytest.raises(HeimdallError, match="this record has no format"):          # made before records had one
        record.why(p)
    file.write_text(json.dumps({**written, "format": record.FORMAT + 1}), encoding="utf-8")
    with pytest.raises(HeimdallError, match="format 4") as caught:
        record.why(p)
    assert "update Heimdall" in caught.value.hint

