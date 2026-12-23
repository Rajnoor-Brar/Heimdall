# Interaction, layout and access

## A07 — Long confirmations hide their own answers

**P1 · confirmed by headless rendering and geometry · overlap: [I-190](../../Issues.md) concerns narrow layouts, but cites a different, older renderer.**

`AskScreen` uses one horizontal row. Its question has auto width, while its answers take the remaining fraction (`chrome.py:146`, `styles/app.tcss:147`). A long Run name and explanation consume more than the terminal width. In the 80×24 probe the question occupied `x=2, width=109`; the answers began at **x=114**, outside the 80-column viewport.

The user sees a destructive question with neither the complete consequence nor its available answers. Enter still means yes. This is substantially worse than ordinary text truncation.

**Improve:** use a wrapping confirmation card with target, consequence and controls on separate rows. Give controls a guaranteed visible area; default focus to Cancel. For expensive operations, summarize the affected object count and workspace. Use specific verbs such as “Stop after current tasks” and “Kill now”.

**Closes when:** stop/kill/cancel/quit confirmations with long paths and wide Unicode characters keep the full target available and both controls visible and keyboard reachable at 60×20, 80×24 and 150×46. Escape must cancel; focus movement must not imply acceptance.

[Captured SVG](evidence/confirm-80x24.svg).

## A08 — The empty Sites state crowds its working controls out of view

**P2 · confirmed by headless rendering · overlap: none identified.**

The no-site state prints a lengthy explanation and two TOML examples above the command tabs (`screens/sites.py:26`, `:112`). `#sites` takes auto height outside the command page's scrolling `.halves` (`styles/app.tcss:176`). At 80×24, the Sites page was 21 rows high from y=2, but its form began at **y=22 and needed 11 rows**. Only a sliver remained for the working area.

This is the exact state where a new user most needs a useful action. It also requires users to locate and edit two files after presenting the app as the place to manage sites.

**Improve:** replace the permanent tutorial with a compact empty state: “No sites configured”, Add site / Show setup instructions / Open configuration. Put expanded documentation inside the scrollable content, or in a dismissible help panel. A later guided setup should preview the two-file change before applying it.

**Closes when:** a no-site installation can reach and operate its site form at 80×24 without resizing; help can expand and collapse without reducing the form to a one-row viewport. Empty/error states must receive their own screenshots.

[Captured SVG](evidence/sites-80x24.svg).

## A09 — Keyboard-only readers cannot reach all log/help content

**P2 · confirmed by headless keyboard probes · overlap: none identified.**

`Rows` owns arrow, PageUp/PageDown and Home/End navigation, but implements them only through selectable `items` (`widgets/rows.py:135`). Staff log lines have no owners (`screens/watch.py:399`). Their enclosing scroller cannot take focus. With 200 lines, End, PageDown and Down left `scroll_y=0`, despite `max_scroll_y=189`.

About panels have a related problem: only “Start from” examples are owners; the long argument reference after them is not (`about.py:67`). A component probe had 51 lines and the last actionable line at 14; End/PageDown did not reach the later options. Mouse-wheel scrolling is not a sufficient substitute in a terminal-first product.

**Improve:** separate viewport navigation from item selection. PageUp/PageDown should scroll content even without selectable items; Home/End should have explicit document semantics in log/help viewers. A focusable read-only viewer with search is simpler than teaching every prose row to behave like an item.

**Closes when:** keyboard-only users can reach first and last lines of staff logs and complete About content, including text after the last example, without activating an example. Add focus and scroll-position assertions rather than checking text existence alone.

## A10 — Action words and shortcuts change meaning between neighboring pages

**P2 · confirmed by reading; usability recommendation, no measured user-error rate · overlap: none identified.**

Run uses `p` for plan and `r` for launch (`screens/run.py:112`). Watch uses `p` for pause and `r` for resume (`screens/watch.py:216`). Generic command pages use `x` and the label RUN even for reading a record, ranking results or deleting content (`screens/command.py:35`, `widgets/form.py:38`). There are three adjacent concepts named run/runs/watch, while “records” contains actions on the same objects.

The footer drops commands to fit and simulates keystrokes when clicked (`chrome.py:86`). Those simulated letters remain subject to input focus, so footer text is not an independent action API. Explanations such as “take it”, “the line”, “what to do with it” and “Do it” add interpretation without explaining consequence.

**Improve:** name the operation: Preview, Launch, Show record, Compute statistics, Delete selected. Reserve stable global navigation keys and use contextual actions with clear focus. Clickable footer actions should invoke the advertised action directly. Show disabled/unavailable actions with a reason, not an apparently universal key that refuses later.

**Closes when:** a shortcut/action inventory has one stated scope per key, every primary button names its effect, and clicking a footer action behaves consistently from a text field and a list. Validate the critical flows with keyboard-only users; this is not closed by renaming labels alone.

## A11 — Responsive layout hides meaning while preserving decoration

**P2 · confirmed by reading and headless rendering · overlap: [I-190](../../Issues.md), new Textual implementation.**

The rail reserves 15 columns at all widths, plus page padding (`styles/app.tcss:15`). At 80 columns only 62 remain for content. At larger sizes the banner takes seven rows and the entire frame is capped at 150 columns (`chrome.py:40`, `app.py:144`, `formatting.py:35`). The cap is an intentional design choice, but it is poorly matched to dense logs, comparisons and long technical identifiers.

Narrow views retain significant chrome while reducing working context. Below 40 rows the Run configuration replaces the errand tree and command output replaces the form. Below 30 rows Watch's `draw_head` returns before rendering stages or method descriptions (`screens/watch.py:305`). The advertised `m` key still toggles `methods`, but the 80×24 probe showed an unchanged header. Several `.facts` and Rows renderers truncate long content without an inspector for the complete value.

**Improve:** make chrome yield first: a one-line header, collapsible rail, optional full-width data mode and a readable document width only where appropriate. Preserve selection and action context when switching panels. Show stages/methods in an inspectable details panel at every supported size. Provide a full identifier on focus/inspect/copy.

**Closes when:** a size matrix covers Run selection, launch summary, failed point details, method inspection, output and confirmations. Every promised action has an observable result at 80×24. Long identifiers remain recoverable without widening the terminal. Large terminals gain usable data space when requested.
