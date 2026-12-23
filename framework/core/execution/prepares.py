"""The prepare entries a Run has still to fill (V763): which tasks need each, and which are being filled now.

Every shard of a point needs one entry (`[prepare]`, keyed by the card before its seed), and points of one card share
it. One task fills it under its flock, while any other given out meanwhile would hold a worker and wait. So while a
task that needs an unfilled entry is held, the others that need it are held back (`order.pick`).

An entry is filled once its stamp is there, or once a task that needs it beats a later phase (a network filesystem may
show the stamp late). A task that ends without filling it holds nothing back any more: the next one fills it."""

from __future__ import annotations

import json
import time
from pathlib import Path

import apsw

from core.primitives.spec import decode_spec

STAMP = ".prepared"


class Prepares:
    """`look_every`: seconds between two looks at the stamps of the entries being filled."""

    def __init__(self, conn: apsw.Connection, look_every: float = 0.5):
        self.look_every, self.looked = look_every, 0.0
        self.needs: dict[int, list[str]] = {}          # a task → its unfilled entries
        self.tasks: dict[str, list[int]] = {}          # an unfilled entry → the tasks that need it, the costliest first
        stamped: dict[str, bool] = {}
        for task, blob in conn.execute("SELECT task, spec FROM tasks WHERE stage = 'points' AND state NOT IN "
                                       "('done','failed','spared','cancelled') ORDER BY cost DESC, task").fetchall():
            for step in decode_spec(blob).prepare:
                if step.dir not in stamped:
                    stamped[step.dir] = (Path(step.dir) / STAMP).exists()
                if not stamped[step.dir]:
                    self.needs.setdefault(task, []).append(step.dir)
                    self.tasks.setdefault(step.dir, []).append(task)

    def filled(self, task: int) -> None:
        """`task` is past its prepares: its entries are filled."""
        for entry in self.needs.get(task, ()):
            self.tasks.pop(entry, None)
        self.needs.pop(task, None)

    def filling(self, conn: apsw.Connection) -> set[str]:
        """The unfilled entries a held task needs; their stamps looked at, at most every `look_every` seconds."""
        if not self.tasks:
            return set()
        held = {entry for (task,) in conn.execute("SELECT task FROM tasks WHERE holder IS NOT NULL").fetchall()
                for entry in self.needs.get(task, ()) if entry in self.tasks}
        if held and time.monotonic() - self.looked >= self.look_every:
            self.looked = time.monotonic()
            for entry in [e for e in held if (Path(e) / STAMP).exists()]:
                self.tasks.pop(entry)
                held.discard(entry)
        return held

    def held_back(self, filling: set[str]) -> str:
        """The tasks that need an entry being filled, as a JSON array (a query's `json_each`)."""
        return json.dumps(sorted({task for entry in filling for task in self.tasks[entry]}))

    def openers(self, filling: set[str]) -> list[str]:
        """Each unfilled entry several tasks wait for and none fills: its tasks, as JSON arrays."""
        return [json.dumps(tasks) for entry, tasks in self.tasks.items() if entry not in filling and len(tasks) > 1]
