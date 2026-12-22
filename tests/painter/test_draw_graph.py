"""draw.graph (round 41 P1.1, V542): a pass's jobs, the graphs refused and the order jobs are ready in."""

from __future__ import annotations

from pathlib import Path

import pytest

from painter.draw.graph import Call, Graph, Job
from core.primitives.errors import HeimdallError

CALL = Call("draw_jobs", "sleep", ())


def job(id, needs=(), group="", cost=1.0, writes=()):
    return Job(id, "py", CALL, needs=tuple(needs), group=group, cost=cost, writes=tuple(map(Path, writes)))


def test_a_duplicate_id_is_refused_naming_it():
    with pytest.raises(HeimdallError, match="two jobs are 'a'"):
        Graph([job("a"), job("a")])


def test_a_need_that_is_no_job_is_refused_naming_both():
    with pytest.raises(HeimdallError, match="drawing job 'b' needs 'x', which is no job"):
        Graph([job("a"), job("b", ["x"])])


def test_a_cycle_is_refused_naming_its_jobs():
    with pytest.raises(HeimdallError, match="need each other: 'a' → 'b' → 'c' → 'a'"):
        Graph([job("a", ["b"]), job("b", ["c"]), job("c", ["a"])])


def test_two_jobs_writing_one_file_are_refused_naming_them():
    with pytest.raises(HeimdallError, match="'a' and 'b' both write out.png"):
        Graph([job("a", writes=["out.png"]), job("b", writes=["out.png"])])


def test_what_after_adds_is_checked_against_the_whole_graph():
    graph = Graph([job("a", writes=["a.png"])])
    with pytest.raises(HeimdallError, match="two jobs are 'a'"):
        graph.add([job("a")])
    with pytest.raises(HeimdallError, match="both write a.png"):
        graph.add([job("b", writes=["a.png"])])
    graph.add([job("b", ["a"])])
    assert [j.id for j in graph] == ["a", "b"]


def test_a_job_of_the_wrong_kind_of_work_is_refused():
    with pytest.raises(HeimdallError, match="a py job runs a Call"):
        Job("a", "py", (("true",), None))
    with pytest.raises(HeimdallError, match="a cmd job runs argv"):
        Job("a", "cmd", CALL)


def test_ready_is_by_group_as_listed_then_costliest_then_as_listed():
    graph = Graph([job("s1", group="stats:a", cost=1), job("p1", group="plot:a", cost=2), job("s2", group="stats:a", cost=5),
                   job("p2", group="plot:a", cost=2), job("p3", group="plot:a", cost=9), job("t", ["s1", "s2"], group="stats:a")])
    assert [j.id for j in graph.ready(set())] == ["s2", "s1", "p3", "p1", "p2"]
    assert [j.id for j in graph.ready({"s1"}, {"s2"})] == ["p3", "p1", "p2"]
    assert [j.id for j in graph.ready({"s1", "s2"})] == ["t", "p3", "p1", "p2"]


def test_needing_is_every_job_downstream():
    graph = Graph([job("a"), job("b", ["a"]), job("c", ["b"]), job("d")])
    assert graph.needing("a") == ["b", "c"] and graph.needing("d") == []
