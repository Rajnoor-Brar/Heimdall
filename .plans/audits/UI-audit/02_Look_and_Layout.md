# 02 · What it looks like

From frames drawn in colour out of Textual's own cell grid, in both themes, at 60×20 to 230×60. Contrast is WCAG 2's ratio over the real cell colours; 4.5 is the AA floor for text. Paths are under `framework/core/ui/`.

## First look

- **The eye goes to the wordmark.** At 150×46 its band takes the top seven rows, and it is the largest and darkest thing on screen. The state of the work, `1 live`, is small text in the opposite corner.
- **The frame itself is good:** quiet ground, few colours, one aligned margin, and each state a word as well as a colour. The base is worth keeping.
- **The trouble is proportion.** Padding, borders and repeated words take the room, and the data is cut to fit what is left.

## UI-13 · One long name hides every Run's state

**P1 · confirmed by running, two forms.**

`Picker.draw` lines the notes up after the widest name, up to 60 cells, whatever width it has (`widgets/picker.py:97`).

- **At 80×24** one 47-character name pushes the notes off the panel for *every* row. The short form made for this, a coloured dot, is placed at the same column, so all four Runs end in `…` ([picture](evidence/picker-states-lost-80x24.png)).
- **At 150×46** a name past the cap runs into its state with no space: `…name_for_a_sweepSTOPPED`, and its column is out of line ([picture](evidence/results-150x46.png)).

The user picks a Run to rank, or to clean, without seeing whether it is done, failed or running.

**Improve:** put the state **before** the name, in a fixed column. It then survives any name and any width. Cut a long name in its middle, since Runs differ at both ends.

**Closes when:** with a 60-character name every row still shows its state at 60, 80 and 150 columns.

## UI-14 · The default theme fails contrast where it matters

**P1 · measured.**

| What | Theme | Ratio | AA |
|---|---|---|---|
| `STOPPED`, `PAUSED`, `PENDING`, `WAITING`: `#C9971F` on white | light | **2.65** | fails |
| the same on the cursor's row | light | **2.15** | fails |
| a blank field's hint, "type or pick a Run" | light | **2.68** | fails |
| the same | dark | **3.54** | fails |
| the **Stop** chip | light, dark | 3.97, 3.84 | fails |
| muted text on the cursor's row | light | 4.38 | just fails |
| all other text measured | both | 5.0 or more | passes |

Dark is the better theme ([picture](evidence/runs-dark-150x46.png)). Amber marks what needs attention, and in the default theme it is the faintest text there is. Success is a teal, `#0E7490`, close to the running blue, `#0047AB`, so DONE and RUNNING are told apart mostly by their words.

**Improve**, all in `schemas/style/ui_themes.toml` but the hint, which is Textual's own style:

| Key | Now | Proposed | On white · on the cursor's row |
|---|---|---|---|
| light `warning` | `#C9971F` | `#7A5500` | 6.72 · 5.44 |
| light `success` | `#0E7490` | `#176F30`, a green | 6.26 · 5.08 |
| light `muted` | `#6A6A6A` | `#5C5C5C` | 6.69 · 5.42 |
| dark `error` | `#E85D50` | `#F07A6E` | 6.94 on the card, 4.85 on a chip |
| a field's hint | 2.68, 3.54 | the theme's `muted` | 6.69 light, 6.88 dark |

The light Stop chip needs a paler ground as well: red on `#DCDCDC` stays under 4.5.

**Closes when:** a test computes these from the drawn cells, on every page in both themes, and finds no text under 4.5.

## UI-15 · The filter row reads as one list, and "all" lies

**P2 · confirmed by running.**

`latest 5  10  20  50  week  month  all  done  failed  stopped` is two choices in one row with nothing between them (`screens/runs.py:110`). `all` is the first *state*, but it stands after `month` and is lit, so it reads as "all Runs" while ten are shown ([picture](evidence/runs-150x46.png)).

**Improve:** two named controls, as design 34 drew them: `latest 10 ▾   any state ▾`.

**Closes when:** each control is named, and no word belongs to both.

## UI-16 · The list of Runs is five times taller than it needs to be, and it moves

**P1 · measured.**

- A closed Run takes **5 rows** and the open one 12 or 13. Ten Runs are 72 rows and fifty are 272. At 150×46 about four are in view; at 80×24, one and a half beside a live one ([picture](evidence/runs-80x24.png)). `heimdall runs` prints one row a Run.
- `+` and `-` change density on Watch alone and do nothing here, without a word (`app.py:191`).
- Moving the cursor opens each Run it passes and closes the one before. One `↓` moved the next Run from row 32 to row 23. With the mouse, the Run clicked at row 32 was at row 23 afterwards, so a second click lands on another Run.
- `↓` here took a median 118–140 ms, against 73 in the errand list and 51 for a key that does nothing, on a machine busy with a test suite.

**Improve:** a row a Run: `state · name · points · when · took`. Details go in a panel that does not move the list ([06](06_Direction.md)).

**Closes when:** at 150×46 at least 25 Runs are in view, and moving the cursor changes no row's place.

## UI-17 · Descriptions are cut beside empty space

**P2 · confirmed by running.**

On Run at 150×46 each of `Decay/decay`'s seven configurations is cut at about 26 characters ("Mass-window scan through …") while the card under them has a dozen empty rows. `Configurations.draw` counts three rows for each before choosing one line each (`screens/run.py:39`), and nothing shows the whole text ([picture](evidence/run-150x46.png)).

**Improve:** one line each, and the chosen one's whole description under it or in its card.

**Closes when:** the chosen configuration's description can always be read whole.

## UI-18 · Three totals for the same points

**P2 · confirmed by running; may be right for each reader, wrong together.**

Watch shows `points 0/2` in its header, `points · 4` on its chip and `point 01/04` on its card, at once ([picture](evidence/watch-150x46.png)). The header counts this launch; the others count the configuration.

**Improve:** count the launch everywhere, and say the rest once: `points 0/2 · 2 not in this launch`.

**Closes when:** one Run shows one total on one screen.

## UI-19 · A command's output is the smallest thing on its page

**P2 · confirmed by running.**

After Record at 150×46 the output has 16 of 46 rows, at the bottom, under a form and a picker that are no longer needed ([picture](evidence/record-output-150x46.png)). The page has scrolled, so the line and RUN are gone from the top. The command is printed three times: line, `$` line, foot. There are two or three scrollbars, one inside another.

**Improve:** once a command runs, form and picker fold to their one line and the output takes the rest; `e` unfolds them. Drop the foot's copy of the line. One scrollbar a page.

**Closes when:** after a command, at least 60 % of the rows are its output, at every size.

## UI-20 · A task's log looks like another program

**P2 · confirmed by running · see also UI-48 and UI-50.**

It has Textual's own footer in place of the key bar, no top bar, and other habits ([picture](evidence/task-log-80x24.png)):

| | Watch's log | A task's log |
|---|---|---|
| How grave | chips: `warning and above` | keys: `+` for *fewer*, `-` for *more* |
| `+` elsewhere | more detail | less |
| Order | newest first | newest last |

**Improve:** one log viewer for staff, task and command output: newest at the bottom, following, `/` to search, the same chips, `Y` to copy.

**Closes when:** the three are one widget.

## UI-21 · The app's words are not the command's words

**P2 · confirmed by running.**

- Chips say `log_intensity`, `with_logs`; the flags are `--log-intensity`, `--with-logs` (`widgets/slots.py:123`). What the app teaches cannot be typed.
- `-D` is called `set`, beside Plot's unrelated `sets`.
- On Run, "options" is a row of flags and "Options of pdf" a card of settings.
- `errand` labels a chip that begins with `errand`.
- "take it", "the line", "next part" and "what to do with it" name no result.

**Improve:** write the flag as it is typed. Call the card **Settings** and `-D` **override**. Verbs from UI-28.

**Closes when:** each label is the CLI's spelling or a plain word with one meaning.

## UI-22 · Under 80×24 the app fails without saying so

**P2 · confirmed by running.**

At 60×20, half a laptop's screen, Run lists **no errand at all**: a title over an empty box. The line has lost its first letter and the wordmark wraps ([picture](evidence/run-60x20.png)).

**Improve:** under 80 columns drop the rail and the wordmark. Under a stated least size, say so.

**Closes when:** at 60×20 an errand can be chosen, or the app names the size it needs.
