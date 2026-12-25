# Following a Run

Keep the sidebar small. A user should be able to tell whether a Run has started, whether the numbers are current and where to read a failure. Leave recovery actions in the console. All three findings overlap [I-81](../../Issues.md#L342).

## R1 · Queued does not mean submitted

**P1 · confirmed by reading.** The [row table](../../design_plans/35_editor/02_VSCode.md#L50) gives both states the text `submitted · Slurm not asked`. [The watcher](../../../framework/core/watcher/find.py#L59) identifies a queued Run precisely when its chain is alive and this attempt has neither a submission nor an end. [The state calculation](../../../framework/core/watcher/runs.py#L69) also distinguishes a handover, a starting process and a stopped chain. Calling a local queue a Slurm submission could send someone looking for a job that does not exist.

**Recommended copy.** Keep the state first so a narrow tree preserves it. The reason follows when known.

| Evidence | Suggested row text |
|---|---|
| Waiting for an earlier configuration in the chain | `Queued · waiting its turn` |
| Slurm job recorded, scheduler deliberately unqueried | `Submitted · Slurm not queried` |
| Local process starting | `Starting` |
| Waiting for the next overseer | `Waiting · handover` |
| Failed or stopped | `Failed` or `Stopped`, then the cause if present |

Preserve these words in the accessible label. The cause alone may be empty. Use the same vocabulary in the tree, the status item and the notice.

**Closing check.** Feed the sidebar each case, including a stopped chain and a failure with no cause. Check the visible text and spoken label without colour. No scheduler query occurs. [The current nonblocking option](../../../framework/core/watcher/find.py#L86) can still start a background query, so checking response time alone would miss one.

## R2 · Hiding the tree can leave a live count on screen

**P2 · confirmed conflict in the specification.** [Refresh stops while hidden](../../design_plans/35_editor/01_Service.md#L136). The [status item and end notice](../../design_plans/35_editor/02_VSCode.md#L94) depend on knowing when a live Run ends. Someone who returns to editing can lose the one update that matters.

**Recommendation.** Stop listing history when hidden. Continue a lightweight read of Runs already seen live while a status item or end notice needs it. If that read fails, show when progress was last seen. A connection failure alone gives no verdict.

**Closing check.** Hide the tree at 9 of 16, let the fixture finish, then reopen. The live count clears and exactly one notice appears. With notifications off, progress still clears. Disconnect mid-Run and verify that no false completion appears.

## R3 · A record can have several launches

**P2 · plausible failure on retry, confirmed omission in the protocol.** [The Run response](../../design_plans/35_editor/01_Service.md#L129) identifies the record by path. [The watcher](../../../framework/core/watcher/runs.py#L66) also has an attempt number. [The console](../../../framework/core/ui/runs_facts.py#L82) discards a progress sample from another attempt. A failure followed quickly by a retry can otherwise leave a notice pointing at a different launch.

**Recommendation.** Keep the stable record row. Include the attempt in progress samples, end notices and their log targets. When a newer attempt exists, identify the older launch in the notice. [The log reader](../../../framework/core/cli/log.py#L99) can show several launches.

**Closing check.** Fail one attempt and start another at the same path before opening the notice. The row shows the retry, the notice opens the failed launch's section and a delayed old sample cannot replace the retry's count.
