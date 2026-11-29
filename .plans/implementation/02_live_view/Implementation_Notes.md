# Round 02: implementation notes

## P1.2: the seam's height 10 is height 7

The plan's seam asks height 10 to show only the summary and the keys; its decision (00_Plan, "fewer than 4 rows left for points") leaves 6 rows for points at height 10 (10 less the summary, its blank, the keys' blank and the keys), so 4 one-line points fit. The decision was kept: the seam test is at height 7 (3 rows left), and height 10 is tested to show the 4 points on one line each.

## P2.1: the stats step's total stays the pages read

The plan asks the total to be the pages with rows. `plot.py` declares the step's total before any set is measured, and which pages have rows is known only inside `write_set`, once measured. The total stays the pages read; `counted` moves by pages drawn, and at a set's end the count jumps to its pages (a set with no rows included, which before counted nothing until the next set). The seam uses the real `bars.draw` with its `page` and `summary_of` replaced, not a fake module: the order asserted is the real function's.

## P2.2: a count with no bus is shown nowhere

The audit's 4.3 asks "the plain view prints its count". `library adopt`, `library verify` and `clean` run in the caller's own process with no bus, and a `progress.Reporter` without a bus emits no step event and prints only a step's last line (as `heimdall plot`'s steps in its own process do). So the functions take `report=` and count, and the CLI hands them none: a reporter there would show nothing. Showing a count in a command's own process (a bus with a view for a terminal) is the finding for the close: "an in-process command's steps are counted for no one".

## P2.2: the pre and post stages' count is a section of its own

The stage's tools have no event count, so their rows have no total to show. The count is the stage's: a section `── post · <Run>` with the step `tools`, done of the stage's tools, beside the stage's point and its tool rows. A subscriber cannot emit it (`Bus.emit` holds its lock while its subscribers hear an event, so a nested emit deadlocks); `post._Counting` wraps the bus handed to `execute.run_point` and emits the count after the exit.

## P3.1: a rate under one a second prints 0/s

The plain view's count line for the stats step reads `stats 200/492 0/s ETA 14:36`: 200 pages in 600 s is 0.33/s, printed `0/s` (`progress_text`'s rate format). A finding for the close: "a rate under 1/s is printed 0/s; print it as a time a unit (3.0 s/page) or with a decimal".
