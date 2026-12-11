

1. Defaults, config and libraries
- The built-in default for report and stats becomes an empty file: no options set means no options. Move the working default (its options and layout) into a TOML file in the Heimdall repo, or in Himinbjorg if that fits better; tell me which and why. Configs opt into it explicitly.
- `library` defaults to true.
- `errand.name` may be left empty when the selected run's config already gives `<cfgs>.errand = <name>`. If neither is set, raise a clear error.
- Library merging: (a) merge the libraries of two assignments, and (b) import, by copying, any library and merge it into the current one. Define how conflicts are handled (same key, different value) and report them; never overwrite without telling the user.

2. Plot command: terminal output and run control
- Layout. Replace the current output with labelled blocks, for example:
    configs in <abs path to config dir>
    <assignment>/<errand>
    plot (root):      
                 <live n> of <N> page(s) drawn
    stats:       
                <live n> of <N> <unit> of <C> curve(s), <S> set(s)
                 <B> bar graph(s) → <abs output dir>
    plot (mpl): 
                <N> of <N> page(s) drawn in <S> page set(s)
    report:      
                <live progress>
  Counters update in place on a TTY and fall back to one line per stage when output isn't a TTY (piped or logged). Choose the natural progress unit for stats and report and say which you picked.
- Add `--no-stats`: rebuild the plots only and skip the statistics.
- Add `heimdall.plot.report = true` to plot.toml. When set, `heimdall plot <dir>` also runs `heimdall report <dir>` at the end.
- Add a "plotting" state to heimdall runs, so a `heimdall plot` run can be detached and later listed or reattached like other runs. Reuse the existing run/detach mechanism.
- Run references: commands take a run's index by default. Don't guess between index and PID from the size of the number; use an explicit form for PIDs, such as `pid:<n>`, `p<n>` or `--pid`. Show me the rule you chose before you build it.

3. Sets and paging
- Today this takes one set per beam energy:
    [plot.sets.beam1_18]
    pages  = { pdf = "MSHT20lo_as130" }
    curves = { energies = ["18x275", "18x130"] }
    ...repeated for beam1_10, beam1_9, beam1_5
  Design a single-set form where one or more axes are held at a fixed value (here pdf = "MSHT20lo_as130"), one axis generates the pages (beam1 = 18, 10, 9, 5 → pages b1_18, b1_09, …; also by beam2 → b2_130, …), and the curves on each page come from the remaining axis values. Keep the existing explicit-set syntax working. Explore various this can be went about.
- Option aggregation: Options set per figure, plot.figures.<figure>.<option>. Ways to make it so that <option> for every figure can be set in one physical space in toml. This is possible currently with below syntax. But in results tomls, heimdall rewrite in into block per figure. Consider whether it would be worth the changes when cost is just scroll time.
```toml
[plot.figures]
d01 = { objects = ["d01-x01-y01"], y_range = [1e-3, 1e3] }
d02 = { objects = ["d02-x01-y01"], y_range = [0, 1000] }
```
- OVerall consider more adanvace/powerful paging and sets capabilities.

4. Label placement and filled curves (all plot backends, including mpl)
- Title and label slots: Top-Left, Top-Center, Top-Right, plus Right-Up, Right-Middle and Right-Bottom. Text in a Right-* slot is rotated 90° so it reads top to bottom. Bottom-* and Left-* slots stay reserved for axis labels. Expose the slots in the plot TOML.
- Shaded and area-filled curves: fill to zero, fill between two curves, and an error band, with configurable alpha and colour.

5. Content of the stats and report documents
Stats:
- Rewrite the prose: proper paragraphs, plain vocabulary, and each term defined where it's first used. Replace ambiguous labels: "vs strata" becomes "vs median" when it means the median or explain better what exatcly it means in easier terms; audit the other labels the same way.
- Typeset maths in proper display blocks where needed, with more line spacing and breathing room.
- Marginals: add a separate table of key metrics, and make the marginal trimming configurable.
- Make the table of contents clickable, jumping to the right page.
- For "lower is better" metrics, say whether lower means closer to zero or toward −∞, and make the scoring follow that.
Report:
- Rewrite the "How points are made" section clearly.
- Fix the rendering and formatting bugs. List each one you find and fix, with before and after.
- When a figure is missing, fall back to rendering it with mpl.
Both:
- Add a density setting with 3 to 5 levels (for example compact → spacious) for stats and for report separately. Each level sets the font size, figure columns and spacing.

6. Efficiency of the statistics compute
- Curves are derived from points, and many analyses use slices of the same data. Profile one real stats run and look for repeated or duplicated computation: recomputed aggregates, reloads, and per-curve work that could run once per point set.
- Report the top hotspots with their timings, each source of duplication with file:line, and the proposed fixes ranked by expected saving. Wait for my OK before you change anything.

7. Heimdall daemon (design only)
- Design a persistent Heimdall daemon. `heimdall <command>` calls would go through it so the environment is loaded once instead of on every call.
- Cover: how a client finds and starts the daemon, the IPC mechanism, isolation of working directory and environment per call, streaming stdout/stderr and exit codes back to the client, how the daemon picks up code or config changes, behaviour under concurrent calls, and a fallback that runs without the daemon.
- Write the design as a short markdown doc. 
- Discussion on whether it a good idea, how good or bad it would be, benefits, added complexity, User Experience issues or improvements.

8. Command forms in context.md
- Write every command in its minimal working form with arguments, using the most likely real usage, for example `heimdall run <config>` and `heimdall plot <A>/<E>/<R>`. Make each form match the current CLI (check the argument parser).

9. Shaded or Area Filled Curves. Shading maybe area filling to axis, or zero axis, or bin uncertainty.

10. errand.queue_to = <live_run_index> (default = False), to queue to or add to queue of the live run.