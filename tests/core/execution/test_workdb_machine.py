"""`workdb.transition`, 02's state machine, under random sequences (round 61 P3a): hypothesis drives transitions at
a small graph (a point of three shards and its merge, a plain point, post) and every invariant holds after each.

- no state outside the machine (the schema's CHECK and the edges);
- fences only rise;
- `points.shards_done` equals the point's points-stage tasks in `done`;
- `tries` moves only on the task's own failures, `requeues` only on the staff's; `busy` moves neither;
- `not_before` is set only on `ready`;
- a merge is readied only at its point's quorum, every other task only with every need done;
- a refused edge or a stale fence changes nothing.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from hypothesis import settings, strategies as st
from hypothesis.stateful import RuleBasedStateMachine, initialize, invariant, rule

from conftest import SCRATCH
from core.execution import workdb
from core.primitives.errors import HeimdallError

STATES = ("blocked", "ready", "leased", "running", "committing", "done", "failed", "spared", "cancelled", "suspect")
CAUSES = (None, "busy", "failed", "stalled", "oom", "worker", "requeued", "lost", "launch", "upstream", "unmarked", "found",
          "kept")
#: name, stage, point, shard, needs; a merge's by the rule `quorum`, a sync's `ended`, any other's `done`
GRAPH = [("p1/shards/s1", "points", "p1", "s1", []), ("p1/shards/s2", "points", "p1", "s2", []),
         ("p1/shards/s3", "points", "p1", "s3", []), ("p1/merge", "combine", "p1", None, [1, 2, 3]),
         ("p2", "points", "p2", None, [8]), ("post", "post", None, None, [4, 5]),
         ("sync", "sync", None, None, [6]), ("p2/prepare/gen", "prepare", "p2", None, [])]
RULES = {"combine": "quorum", "sync": "ended"}


def _columns(conn) -> dict[int, dict]:
    keys = ("state", "fence", "tries", "requeues", "not_before", "holder")
    return {t: dict(zip(keys, rest)) for t, *rest in
            conn.execute("SELECT task, state, fence, tries, requeues, not_before, holder FROM tasks")}


class Machine(RuleBasedStateMachine):
    @initialize()
    def made(self):
        folder = Path(tempfile.mkdtemp(dir=SCRATCH / "pytest"))
        self.conn = workdb.open_db(folder / "work.db", create=True)
        workdb.add_launch(self.conn, scheduler="direct", argv=[], intensity=2, packaging="normal", began=0)
        with workdb.transaction(self.conn):
            for point, shards, quorum in (("p1", 3, 2), ("p2", 1, 1)):
                self.conn.execute("INSERT INTO points(point, identity, events, quorum, shards, state, launch) "
                                  "VALUES (?, 'x', 10, ?, ?, 'open', 1)", (point, quorum, shards))
            for number, (name, stage, point, shard, needs) in enumerate(GRAPH, start=1):
                self.conn.execute("INSERT INTO tasks(task, name, stage, kind, point, shard, launch, cores, cost, "
                                  "state, max_tries, max_requeues, spec) VALUES (?,?,?,?,?,?,1,1,1.0,?,2,2,x'00')",
                                  (number, name, stage, "internal" if stage == "sync" else "chain", point, shard,
                                   "blocked" if needs else "ready"))
            for number, (_, stage, *_, needs) in enumerate(GRAPH, start=1):
                for need in needs:
                    self.conn.execute("INSERT INTO deps(task, needs, rule) VALUES (?, ?, ?)",
                                      (number, need, RULES.get(stage, "done")))
        self.before = _columns(self.conn)
        self.clock = 0

    @rule(task=st.integers(1, len(GRAPH)), to=st.sampled_from(STATES), cause=st.sampled_from(CAUSES),
          stale=st.booleans(), wait=st.integers(0, 3))
    def step(self, task, to, cause, stale, wait):
        self.clock += 1
        before = _columns(self.conn)
        fence = before[task]["fence"] + (7 if stale else 0)
        try:
            reached = workdb.transition(self.conn, task, to, fence, cause=cause, holder=f"w_00_{task:03d}",
                                        lease_until=self.clock + 10, not_before=self.clock + wait, now=self.clock)
        except (workdb.Stale, HeimdallError):
            assert _columns(self.conn) == before, "a refused transition changed something"
            return
        assert not stale, "a stale fence was taken"
        after = _columns(self.conn)
        was, now = before[task], after[task]
        assert now["state"] == reached
        assert {t: c for t, c in after.items() if t != task} == {t: c for t, c in before.items() if t != task}
        if cause == "launch":
            assert now["tries"] == now["requeues"] == 0
            return
        if GRAPH[task - 1][1] == "combine" and (was["state"], reached) == ("blocked", "ready"):
            done, quorum = workdb.quorum_count(self.conn, GRAPH[task - 1][2])
            assert done >= quorum, "a merge readied below its point's quorum"
        elif (was["state"], reached) == ("blocked", "ready"):
            met = {"done"} if GRAPH[task - 1][1] != "sync" else {"done", "failed", "spared", "cancelled"}
            assert all(before[n]["state"] in met for n in GRAPH[task - 1][4]), "readied before its needs met their rule"
        if cause == "busy" and was["state"] != "suspect":          # a suspect's return is a requeue, whatever is said of it
            assert (now["tries"], now["requeues"]) == (was["tries"], was["requeues"])
        if now["tries"] != was["tries"]:
            assert cause in workdb.OWN and now["tries"] == was["tries"] + 1
        if now["requeues"] != was["requeues"]:
            assert (cause in workdb.STAFF or was["state"] == "suspect") and now["requeues"] == was["requeues"] + 1

    @invariant()
    def fences_rise_and_states_hold(self):
        if not hasattr(self, "conn"):
            return
        now = _columns(self.conn)
        for task, columns in now.items():
            assert columns["state"] in STATES
            assert columns["fence"] >= self.before[task]["fence"]
            assert columns["not_before"] is None or columns["state"] == "ready"
            assert (columns["holder"] is not None) == (columns["state"] in workdb.HELD)
        self.before = now

    @invariant()
    def shards_done_counts_the_done_shards(self):
        if not hasattr(self, "conn"):
            return
        for point, done, counted in self.conn.execute(
                "SELECT point, shards_done, (SELECT count(*) FROM tasks t WHERE t.point = points.point "
                "AND t.stage = 'points' AND t.state = 'done') FROM points"):
            assert done == counted, point


Machine.TestCase.settings = settings(max_examples=150, stateful_step_count=40, deadline=None)
TestTransitions = Machine.TestCase
