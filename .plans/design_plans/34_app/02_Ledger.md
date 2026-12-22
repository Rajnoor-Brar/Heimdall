# Design 34 · 02 · The prototype, part by part

Every part a user of the prototype sees or uses. **Kept**: as it is. **Changed**: how, and why. **Dropped**: why. The round marks each line `built` with the picture or test that shows it; a line without one is not done. A gate answer (U1–U6) that takes the prototype's way changes its lines.

## The frame (`chrome.py`, `app.py`, `base.tcss`)

| # | Part | Here | Phase | Built |
|---|---|---|---|---|
| 1 | the banner in block letters | kept from 40 rows up; the plain name below that, since it takes five of a terminal's 24 | U-A | |
| 2 | the rail, its faint groups, the active entry | changed: ten entries by what you work on (U1); 38 did not fit | U-A | |
| 3 | the work dir card and its menu | kept, with live Runs counted; choosing one restarts the app there, so commands really run there. In the prototype it filtered a list | U-A | |
| 4 | assignments and errands counted | kept | U-A | |
| 5 | the clickable key bar | changed: the keys of the page in front, not five fixed ones | U-A | |
| 6 | five densities and their panel | changed: three, on `+` and `-` (U3); the five were not in order | U-A | |
| 7 | tall, short, auto | changed: always automatic (U3) | U-A | |
| 8 | two themes; the theme badge | kept on `t`; the badge goes, the key bar names it | U-A | |
| 9 | round cards, title and hint on the border | kept | U-A | |
| 10 | `[` and `]` change page | kept | U-A | |
| 11 | menus close on `esc`, follow a resize | kept | U-A | |
| 12 | pause and reset of the simulation | dropped: there is none; `space` is free | | |

## Run (`run_view.py`, `selector_menu.py`)

| # | Part | Here | Phase | Built |
|---|---|---|---|---|
| 13 | the address and RUN | changed: the whole line, editable, and obeyed (typed text was ignored); Plan beside it | U-B | |
| 14 | flag chips, their fields under them | kept, generated from the parser; the frequent ones first | U-B | |
| 15 | `--with` chips | kept | U-B | |
| 16 | `--on SITE`, `--via` | later: design 33's R6 builds the flag, and its chips with it | 33 | |
| 17 | `--queue` | later: design 33's R1 | 33 | |
| 18 | `--logs`, `--journal` | changed: `--keep`'s words | U-B | |
| 19 | the errand tree | kept, with files that do not load, a filter and arrow keys | U-B | |
| 20 | `Choose` on each row | dropped: `enter` or a click on the row does it | U-B | |
| 21 | the configuration menu | changed: the errand's card, always open (U4) | U-B | |
| 22 | the options menu, each toggled and typed | changed: in the card, the file's value beside; any schema key can be added | U-B | |
| 23 | the command shown | kept: it is the line itself | U-B | |

## Runs (`runs_view.py`)

| # | Part | Here | Phase | Built |
|---|---|---|---|---|
| 24 | Current, a card a Run: state, target, time, counts | kept, with progress, rate and ETA | U-C | |
| 25 | Watch, Pause, Resume, Stop | kept; Stop asks first; on the selected card | U-C | |
| 26 | Cancel on a queued one | changed: Stop, which is what ends one | U-C | |
| 27 | Dispatch, Prioritise, the queue's place, slots | later: design 33's R3 and R4; slots are retired there | 33 | |
| 28 | History, a card a Run | changed: two lines a Run in the one card; only the selected one shows its attempts and actions | U-C | |
| 29 | Again, Inspect | kept: Run again, Record; and the results' commands | U-C | |
| 30 | Delete, Forget | dropped (U6): no command does either | | |
| 31 | the attempts of a Run | kept, when it is open | U-C | |
| 32 | filters `--5`, `--10`, `--week` | kept, all of the CLI's, and by state | U-C | |
| 33 | `--plots` | dropped: a drawing is not a launch any more (design 33) | | |
| 34 | cards that fold | kept | U-C | |

## Watch (`watch_view.py`)

| # | Part | Here | Phase | Built |
|---|---|---|---|---|
| 35 | the header: state, points, failures, times, events, rate | kept, with the Run's stages under it | U-D | |
| 36 | the log panel, folding | changed: the staff's log, a view of its own behind a chip that counts warnings; what the initiator said is its first lines at `info` | U-D | |
| 37 | job cards, folding, their margin and rule | kept, a foreman's | U-D | |
| 38 | point sections with number, time and label | kept; its worker is shown in `full` | U-D | |
| 39 | stage rows: bar or spinner, phase, rate, counts, time left | kept, a tool's; drawn by line | U-D | |
| 40 | state tones: done, active, analysing, idle | kept | U-D | |
| 41 | (not in it) the points waiting, failed and done | added: the points view | U-D | |

## Commands (`command_view.py`, `aer_view.py`, `command_shared.py`)

| # | Part | Here | Phase | Built |
|---|---|---|---|---|
| 42 | a form a command: heading, summary, line | kept, generated | U-E | |
| 43 | the REQUIRED tag; an error when empty | kept, tagged by what is wanted (RUN, ERRAND, FILE) | U-E | |
| 44 | the Runs tree, Pick | kept; `enter` picks; other trees for other arguments | U-E | |
| 45 | flags with a field, flags as chips | kept | U-E | |
| 46 | stage chips | kept | U-E | |
| 47 | arguments counted with `−` and `+` | kept where an argument repeats | U-E | |
| 48 | the output card | changed: beside the form, streamed, with exit and time; full screen on `f` | U-E | |
| 49 | what was typed kept for each command | kept | U-E | |
| 50 | (not in it) `ctrl+p`, find any command | added | U-E | |

`runs -w` is the prototype's `watch`. Its other 37 commands are all still commands today; `retrieve` is new since.
