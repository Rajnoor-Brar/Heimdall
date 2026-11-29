---
id: live-library-twins
summary: Two points of one run that share a library entry run it once; the others wait for it and come from the library.
affects: outputs
issue: I-165
---

# Points of one run with one library entry (live)

## Now holds

- Points of one `run_points` call whose library key is the same (names that differ in a quantity no tool reads into a card) each wait for the entry's lock instead of being skipped as `running in another session`. The first to take it runs the point; each other finds it complete, links its Run's `points/<name>` to it, and says `from the library: another point of this run ran its entry`. The end line counts it as complete, neither done again nor failed (`execute.run_points`, `run_point(twins=)`).
- A point another session holds is still skipped, naming its pid, unless `wait_held`.

## No longer holds

- Two such points run at once: the second skipped as another session's, the run ending `1 done, 1 failed, 2 skipped` where each point ran. Run one after another: the entry run twice.

## Decisions

- **V436** A point waits for an entry another point of the same run holds, and comes from the library: the run knows its own points, so it waits where it would only guess at another session's.

## Stable pages need

- `outputs` § The points library: a line that points of one run sharing an entry run it once.
