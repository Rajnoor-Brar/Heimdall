---
id: stages
summary: a Run's stages as tasks of one graph: their order, which a launch runs, what each waits for, what a points-only launch leaves
code: framework/core/tools/graph.py, framework/core/cli/stage.py, framework/core/cli/late.py, framework/core/ui/printers/plan.py
---

# A Run's stages

In this order, whatever the list's: `pre`, `points`, `combine`, `post`, `stats`, `plot`, `report`. `pre` and `post` run a chain's `{ before }` and `{ after }` entries ([chains](../guide/chains.md)).

**Which ones** is the configuration's `stages` (`[errand] stages`, or a configuration's own; left out, all but `report`), or `--stages LIST` in its place, never added to it.

**Each stage is tasks of one graph** ([run-queue](run-queue.md)), handed out when every task of the stages before it has ended. A sharded point's merge needs its own shards only, so points close one by one. A stage with no work has no task. A task failed for good fails the stages after it, since statistics or a page over a subset would look like the whole.

`stats`, `plot`, `report` and `sync` are each one subprocess of a worker, `heimdall stage <stage> <AER> --attempt N`: the Run planned again from its own `configs/`, then the same code `heimdall plot`, `stats` and `report` run (`core/cli/late.py`). The statistics are measured before the pages are drawn, so a page reads its set's numbers: [plot-stage](plot-stage.md).

**A launch of points alone** still writes the Run's plot document, as a task `document`, and says `heimdall plot <AER>` draws it.

`heimdall plot`, `stats` and `report` typed by hand start no launch: they draw in the command typed.
