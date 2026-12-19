/* framework/documents/web/heimdall.js — the one shell's behaviours (round 43 P3.2, R43 § The web pages, D20): one classic
   script (a browser refuses a module from file://), no library. Each behaviour is switched on by a data attribute:
   data-sort (a table sorted by a header), data-toc (the contents: the section being read, folding), data-figure (a
   view's size, S / M / L, remembered per page), data-keys (← → between sections), data-theme (light or dark,
   remembered). data-copy and data-explorer are round 57's; so is the explorer's chain (overCategories, overObjects,
   reweigh, rank), the chain's last two means held to stats/explorer.py. A remembered choice is read inside try: the page works the
   same without storage. Its logic is in plain functions, exported when `module` exists, so Node tests them
   (tests/js/heimdall.test.js) and a browser ignores the export. */
(function (root) {
  "use strict";

  // ── the logic ──────────────────────────────────────────────────────────────────────────────────────────────────

  /** A cell's value to sort by: a number when its text reads as one (commas and % dropped), else its text; null for a
      blank, a dash or "ref", which sort last whichever way. */
  function cellValue(text) {
    text = String(text === undefined || text === null ? "" : text).trim();
    if (text === "" || text === "–" || text === "ref") return null;
    var number = parseFloat(text.replace(/,/g, "").replace("%", ""));
    return isNaN(number) ? text : number;
  }

  /** Numbers before text, numbers by value, text by locale. */
  function compareValues(x, y) {
    if (typeof x === "number" && typeof y === "number") return x - y;
    if (typeof x === "number") return -1;
    if (typeof y === "number") return 1;
    return String(x).localeCompare(String(y));
  }

  /** Rows sorted by a column: `rows` [{i, value, pinned}] (i: the table's own order); `up` ascending; col < 0 the
      table's own order. Blanks last, ties in the table's order, pinned rows last in their own order. */
  function sortRows(rows, col, up) {
    var free = rows.filter(function (r) { return !r.pinned; });
    var pinned = rows.filter(function (r) { return r.pinned; });
    free.sort(function (a, b) {
      var order = a.i - b.i;
      if (col < 0) return order;
      var x = a.value, y = b.value;
      if (x === null || y === null) return x === y ? order : x === null ? 1 : -1;
      return (up ? compareValues(x, y) : compareValues(y, x)) || order;
    });
    pinned.sort(function (a, b) { return a.i - b.i; });
    return free.concat(pinned);
  }

  /** The section being read: the last of `tops` [[id, top]] (in page order) whose top is at or above `y` + `margin`;
      the first when none is. */
  function currentSection(tops, y, margin) {
    var current = tops.length ? tops[0][0] : null;
    for (var k = 0; k < tops.length; k++) {
      if (tops[k][1] <= y + (margin || 0)) current = tops[k][0];
    }
    return current;
  }

  /** The theme: a stored choice ("light", "dark") wins, else the system's. */
  function chooseTheme(stored, prefersDark) {
    if (stored === "light" || stored === "dark") return stored;
    return prefersDark ? "dark" : "light";
  }

  /** The toggle's next theme. */
  function nextTheme(current) {
    return current === "dark" ? "light" : "dark";
  }

  /** A view's size: S, M or L (a stored choice when one of them, else L), and the next on a click. */
  var SIZES = ["S", "M", "L"];
  function figureSize(stored) {
    return SIZES.indexOf(stored) >= 0 ? stored : "L";
  }
  function nextSize(size) {
    return SIZES[(SIZES.indexOf(figureSize(size)) + 1) % SIZES.length];
  }

  /** The section `step` (+1, -1) from `current` among `ids`, held at the ends. */
  function neighbour(ids, current, step) {
    var at = ids.indexOf(current);
    if (at < 0) return ids.length ? ids[0] : null;
    return ids[Math.max(0, Math.min(ids.length - 1, at + step))];
  }

  // ── the explorer's chain (round 57 P6, A14, D5): the chain's last two means, held to stats/explorer.py by Node ──────

  /** The means the page holds: the power means of stats/means.py by their registry names, each its p. */
  var POWERS = { linear: 1, rms: 2, cubic: 3, geometric: 0, harmonic: -1, min: -Infinity, max: Infinity, power: 1 };

  /** means._clean: the finite values with a finite, positive weight, the weights summing to 1; null when none. */
  function clean(x, w) {
    var xs = [], ws = [], total = 0;
    for (var k = 0; k < x.length; k++) {
      var wk = w ? w[k] : 1;
      if (isFinite(x[k]) && x[k] !== null && isFinite(wk) && wk !== null && wk > 0) { xs.push(+x[k]); ws.push(+wk); total += +wk; }
    }
    if (!xs.length) return null;
    return { x: xs, w: ws.map(function (v) { return v / total; }) };
  }

  /** means.power_mean: (Σ w·x^p / Σ w)^(1/p), scaled by the largest value (the smallest for p < 0); p = 0 the
      geometric mean, ±∞ the largest and smallest. NaN when nothing is left, or where Python refuses (a value ≤ 0 at
      p ≤ 0, a negative value at a fractional p). */
  function powerMean(x, w, p) {
    var c = clean(x, w);
    if (!c) return NaN;
    x = c.x; w = c.w;
    var k, total = 0;
    if (p === Infinity) return Math.max.apply(null, x);
    if (p === -Infinity) return Math.min.apply(null, x);
    if (p <= 0) {
      if (x.some(function (v) { return v <= 0; })) return NaN;
      if (p === 0) {
        for (k = 0; k < x.length; k++) total += w[k] * Math.log(x[k]);
        return Math.exp(total);
      }
      var low = Math.min.apply(null, x);
      for (k = 0; k < x.length; k++) total += w[k] * Math.pow(x[k] / low, p);
      return low * Math.pow(total, 1 / p);
    }
    var integer = Number.isInteger(p), odd = integer && Math.abs(p % 2) === 1;
    if (!integer && x.some(function (v) { return v < 0; })) return NaN;
    var top = Math.max.apply(null, x.map(Math.abs));
    if (top === 0) return 0;
    for (k = 0; k < x.length; k++) total += w[k] * Math.pow(Math.abs(x[k]) / top, p) * (odd || p === 1 ? Math.sign(x[k]) : 1);
    if (p === 1) return top * total;
    return top * (total < 0 ? -1 : 1) * Math.pow(Math.abs(total), 1 / p);
  }

  /** A mean by its name (`POWERS`'), NaN for one the page does not hold. */
  function meanOf(name, x, w) {
    return Object.prototype.hasOwnProperty.call(POWERS, name) ? powerMean(x, w, POWERS[name]) : NaN;
  }

  /** chain.over_categories: an observable's category costs ([[category, cost]] in the chain's order) by the mean
      `name`, each weighted by `weights` (1 when absent); rms is the chain's own arithmetic, as Python sums it. */
  function overCategories(costs, name, weights) {
    if (!costs.length) return NaN;
    var given = costs.map(function (kc) { return kc[0] in weights ? +weights[kc[0]] : 1; });
    var k, sum = 0, mass = 0;
    if (name === "rms" && given.every(function (g) { return g === 1; })) {
      for (k = 0; k < costs.length; k++) sum += costs[k][1] * costs[k][1];
      return Math.sqrt(sum / costs.length);
    }
    if (name === "rms") {                                   // chain._rms: √(Σ w·c² / Σ w), every weight in the sum
      for (k = 0; k < costs.length; k++) { sum += given[k] * costs[k][1] * costs[k][1]; mass += given[k]; }
      return mass ? Math.sqrt(sum / mass) : NaN;
    }
    return meanOf(name, costs.map(function (kc) { return kc[1]; }), given);
  }

  /** chain.point_loss: a point's observable losses by `over_objects`, each its weight. */
  function overObjects(losses, name, weights) {
    return meanOf(name, losses, weights);
  }

  /** explorer.reweighed: [{stratum, point, loss}] in the costs' first order, each point's loss again from the cost rows
      ({point, stratum, observable, category, cost}) under `categoryWeights` and `weights` (explorer.json's when
      absent). A point whose observables are all left out has a NaN loss. */
  function reweigh(rows, data, categoryWeights, weights) {
    categoryWeights = categoryWeights || data.category_weights;
    weights = weights || data.weights;
    var observed = new Map(), points = new Map();
    rows.forEach(function (r) {
      var key = JSON.stringify([r.stratum, r.point, r.observable]);
      if (!observed.has(key)) observed.set(key, { stratum: r.stratum, point: r.point, observable: r.observable, costs: [] });
      observed.get(key).costs.push([r.category, +r.cost]);
      var at = JSON.stringify([r.stratum, r.point]);
      if (!points.has(at)) points.set(at, { stratum: r.stratum, point: r.point, losses: [], weights: [] });
    });
    observed.forEach(function (o) {
      var loss = overCategories(o.costs, data.over_categories, categoryWeights);
      if (loss === loss) {
        var p = points.get(JSON.stringify([o.stratum, o.point]));
        p.losses.push(loss);
        p.weights.push(o.observable in weights ? +weights[o.observable] : 1);
      }
    });
    var out = [];
    points.forEach(function (p) {
      out.push({ stratum: p.stratum, point: p.point, loss: p.losses.length ? overObjects(p.losses, data.over_objects, p.weights) : NaN });
    });
    return out;
  }

  /** The loss as Python's "{:.3g}" reads it, for ties: equal to three significant figures. */
  function threeFigures(loss) {
    return Number(loss.toPrecision(3)).toString();
  }

  /** order.ordered for one leaderboard: `points` [{point, loss, vetoed, failed_pages}] (vetoes as recorded, U3) put in
      order (passing points by loss, then those with no loss, then the vetoed, fewer failed pages first; then the
      loss, then the name) and numbered, ties to three significant figures sharing a rank (1, 2, 2, 4); a vetoed point
      or one without a loss has rank null. A new list; the points are copied. */
  function rank(points) {
    function group(p) { return p.vetoed ? 2 : p.loss !== p.loss || p.loss === null ? 1 : 0; }
    function lossOf(p) { return p.loss === null || p.loss !== p.loss ? Infinity : p.loss; }
    var out = points.map(function (p) { return Object.assign({}, p); });
    out.sort(function (a, b) {
      return group(a) - group(b) || (a.vetoed ? a.failed_pages - b.failed_pages : 0) || (lossOf(a) - lossOf(b) || 0) ||
        (a.point < b.point ? -1 : a.point > b.point ? 1 : 0);
    });
    var last = null, place = 0;
    out.forEach(function (p, i) {
      if (group(p)) { p.rank = null; return; }
      var shown = threeFigures(p.loss);
      place = shown === last ? place : i + 1;
      p.rank = place; last = shown;
    });
    return out;
  }

  // ── the explorer's views (round 57 P7.2): each view's data, pure, tested by Node; drawn below ────────────────────

  /** The page's cost rows from its compact payload ([stratum, point, observable, category, cost] as indices). */
  function expand(payload) {
    return payload.costs.map(function (r) {
      return { stratum: payload.strata[r[0]], point: payload.points[r[1]], observable: payload.observables[r[2]],
               category: payload.categories[r[3]], cost: r[4] };
    });
  }

  /** The chain's observable weights from the set's own: each its set weight (× its groups' sliders) over its split. */
  function chainWeights(payload, setWeights, groupWeights) {
    var chain = payload.chain, out = {};
    Object.keys(chain.weights).forEach(function (o) {
      var split = chain.split[o] || 1, own = o in setWeights ? setWeights[o] : chain.weights[o] * split;
      Object.keys(chain.groups).forEach(function (g) {
        if (chain.groups[g].indexOf(o) >= 0 && groupWeights && g in groupWeights) own *= groupWeights[g];
      });
      out[o] = own / split;
    });
    return out;
  }

  /** The set ranked again: each point's loss (reweigh), its vetoes as recorded, ranked (rank), each with its categories'
      values (√ of the observables' weighted mean square of the category, as the ranking's) for the bars. */
  function standing(payload, rows, categoryWeights, weights) {
    var recorded = new Map(payload.chain.points.map(function (p) { return [p.stratum + "\u0000" + p.point, p]; }));
    var losses = new Map(reweigh(rows, payload.chain, categoryWeights, weights).map(function (p) {
      return [p.stratum + "\u0000" + p.point, p.loss];
    }));
    var squares = new Map();
    rows.forEach(function (r) {
      var key = r.stratum + "\u0000" + r.point, w = r.observable in weights ? weights[r.observable] : 1;
      if (!(w > 0)) return;
      if (!squares.has(key)) squares.set(key, {});
      var c = squares.get(key);
      c[r.category] = c[r.category] || [0, 0];
      c[r.category][0] += w * r.cost * r.cost; c[r.category][1] += w;
    });
    var points = [];
    recorded.forEach(function (p, key) {
      var c = squares.get(key) || {}, categories = {};
      Object.keys(c).forEach(function (k) { categories[k] = Math.sqrt(c[k][0] / c[k][1]); });
      points.push({ stratum: p.stratum, point: p.point, vetoed: p.vetoed, failed_pages: p.failed_pages,
                    loss: losses.has(key) ? losses.get(key) : NaN, categories: categories });
    });
    return rank(points);
  }

  /** A bar's segments: each category's share of the point's squared loss, times its loss. */
  function segments(point, categories) {
    var total = 0;
    categories.forEach(function (k) { var v = point.categories[k]; if (v === v && v !== undefined) total += v * v; });
    return categories.map(function (k) {
      var v = point.categories[k];
      return { category: k, length: total && v === v && v !== undefined ? point.loss * v * v / total : 0 };
    });
  }

  /** How the order moved from the recorded one: whether it differs, and over the first `top` points now, how many
      places they moved in all and the largest move. */
  function orderShift(recorded, now, top) {
    var was = new Map(recorded.map(function (p, i) { return [p.stratum + "\u0000" + p.point, i]; }));
    var moved = 0, largest = null, differs = false;
    now.forEach(function (p, i) {
      var from = was.get(p.stratum + "\u0000" + p.point);
      if (from !== i) differs = true;
      if (i < (top || 10) && from !== undefined && from !== i) {
        moved += Math.abs(from - i);
        if (!largest || Math.abs(from - i) > largest.places) largest = { point: p.point, places: Math.abs(from - i), from: from + 1, to: i + 1 };
      }
    });
    return { differs: differs, moved: moved, largest: largest };
  }

  /** One observable's points by their loss on it (over_categories under the weights), NaN-free, then by name. */
  function board(rows, chain, categoryWeights, observable) {
    var by = new Map();
    rows.forEach(function (r) {
      if (r.observable !== observable) return;
      if (!by.has(r.point)) by.set(r.point, []);
      by.get(r.point).push([r.category, r.cost]);
    });
    var out = [];
    by.forEach(function (costs, point) {
      var loss = overCategories(costs, chain.over_categories, categoryWeights);
      if (loss === loss) out.push({ point: point, loss: loss });
    });
    return out.sort(function (a, b) { return a.loss - b.loss || (a.point < b.point ? -1 : a.point > b.point ? 1 : 0); });
  }

  /** A duet's cells: each pair (a, b) of values of quantities qa and qb, its best (lowest) loss among the points not
      vetoed that have one, and that point. */
  function duetCells(order, values, qa, qb) {
    var cells = new Map();
    order.forEach(function (p) {
      var v = values[p.point] || {};
      if (p.vetoed || !(p.loss === p.loss) || !(qa in v) || !(qb in v)) return;
      var key = v[qa] + "\u0000" + v[qb], cell = cells.get(key);
      if (!cell || p.loss < cell.best) cells.set(key, { a: v[qa], b: v[qb], best: p.loss, point: p.point });
    });
    return Array.from(cells.values());
  }

  /** Parallel coordinates' lines: a point each, its position on each quantity's axis (its value's index) and its loss;
      `kept` false when a brush ({axis: [lo, hi]}, a quantity's in index units, "loss" in loss) leaves it out. */
  function parallelLines(order, values, quantities, brushes) {
    brushes = brushes || {};
    return order.filter(function (p) { return p.loss === p.loss; }).map(function (p) {
      var v = values[p.point] || {}, at = {};
      quantities.forEach(function (q) { at[q.name] = q.values.indexOf(String(v[q.name])); });
      at.loss = p.loss;
      var kept = Object.keys(brushes).every(function (axis) {
        var b = brushes[axis], x = at[axis];
        return x >= Math.min(b[0], b[1]) && x <= Math.max(b[0], b[1]);
      });
      return { point: p.point, rank: p.rank, vetoed: p.vetoed, at: at, kept: kept };
    });
  }

  /** A TOML key: bare when it can be, else a basic string. */
  function tomlKey(key) {
    return /^[A-Za-z0-9_-]+$/.test(key) ? key : JSON.stringify(key);
  }
  function tomlNumber(value) {
    var shown = String(Number(Number(value).toPrecision(6)));
    return /[.eE]/.test(shown) ? shown : shown + ".0";
  }

  /** The `[stats.sets.<name>]` snippet that ranks as the page does: its categories' weights when any moved, and its
      observables' own weights (`objects`, every one, by name) when any moved. */
  function snippet(name, categoryWeights, recordedCategories, setWeights, recordedSet) {
    var lines = [], movedC = Object.keys(categoryWeights).some(function (k) { return categoryWeights[k] !== recordedCategories[k]; });
    var movedO = Object.keys(setWeights).some(function (o) { return setWeights[o] !== recordedSet[o]; });
    var table = "stats.sets." + tomlKey(name);
    if (movedO) {
      lines.push("[" + table + "]", "# replaces the set's objects: every observable it holds, by name");
      lines.push("objects = { " + Object.keys(setWeights).map(function (o) {
        return JSON.stringify(o) + " = " + tomlNumber(setWeights[o]);
      }).join(", ") + " }");
    }
    if (movedC) {
      if (lines.length) lines.push("");
      lines.push("[" + table + ".ranking]", "category_weights = { " + Object.keys(categoryWeights).map(function (k) {
        return tomlKey(k) + " = " + tomlNumber(categoryWeights[k]);
      }).join(", ") + " }");
    }
    return lines.length ? lines.join("\n") + "\n" : "# the recorded weights: nothing to change\n";
  }

  // ── storage, read inside try ───────────────────────────────────────────────────────────────────────────────────

  function stored(key) {
    try { return root.localStorage ? root.localStorage.getItem(key) : null; } catch (e) { return null; }
  }
  function store(key, value) {
    try { if (root.localStorage) root.localStorage.setItem(key, value); } catch (e) { /* the page works without */ }
  }

  // ── the page ───────────────────────────────────────────────────────────────────────────────────────────────────

  function each(list, f) { Array.prototype.forEach.call(list, f); }

  function sortable(doc) {
    each(doc.querySelectorAll("table[data-sort]"), function (table) {
      if (!table.tHead) return;
      var heads = table.tHead.rows[0].cells;
      each(heads, function (th) {
        th.addEventListener("click", function () {
          var col = +th.dataset.col, up = th.dataset.dir !== "up";
          each(heads, function (h) { delete h.dataset.dir; });
          if (col >= 0) th.dataset.dir = up ? "up" : "down";
          each(table.tBodies, function (body) {                  // a band's rows sort within it: a tbody a band
            var rows = Array.prototype.filter.call(body.rows, function (r) { return !r.classList.contains("band"); });
            var listed = rows.map(function (r) {
              var cell = r.cells[col + 1];
              var text = cell ? (cell.dataset.v !== undefined ? cell.dataset.v : cell.textContent) : "";
              return { i: +r.dataset.i, value: cellValue(text), pinned: r.classList.contains("pin"), row: r };
            });
            sortRows(listed, col, up).forEach(function (r) { body.appendChild(r.row); });
          });
        });
      });
    });
  }

  function toc(doc, win) {
    var nav = doc.querySelector("[data-toc]");
    if (!nav) return;
    var links = {};
    each(nav.querySelectorAll("a[href^='#']"), function (a) { links[a.getAttribute("href").slice(1)] = a; });
    var sections = Array.prototype.slice.call(doc.querySelectorAll("[data-section]"));
    function mark() {
      var tops = sections.map(function (s) { return [s.id, s.getBoundingClientRect().top + win.scrollY]; });
      var current = currentSection(tops, win.scrollY, 80);
      each(nav.querySelectorAll("a.current"), function (a) { a.classList.remove("current"); });
      if (current && links[current]) links[current].classList.add("current");
    }
    win.addEventListener("scroll", mark, { passive: true });
    mark();
    each(nav.querySelectorAll("li"), function (li) {               // a part folds its sections on a double click
      if (!li.querySelector("ol")) return;
      li.addEventListener("dblclick", function (event) { li.classList.toggle("folded"); event.stopPropagation(); });
    });
  }

  function figures(doc, win) {
    var key = "heimdall.figure." + win.location.pathname;
    var size = figureSize(stored(key));
    each(doc.querySelectorAll("[data-figure]"), function (f) {
      f.dataset.size = size;
      var caption = f.querySelector("figcaption");
      if (!caption) return;
      caption.title = "a click: S, M or L";
      caption.addEventListener("click", function () {
        size = nextSize(size);
        store(key, size);
        each(doc.querySelectorAll("[data-figure]"), function (g) { g.dataset.size = size; });
      });
    });
  }

  function keys(doc, win) {
    if (!doc.querySelector("[data-keys]")) return;
    doc.addEventListener("keydown", function (event) {
      if (event.target && /INPUT|TEXTAREA|SELECT/.test(event.target.tagName)) return;
      if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
      var ids = Array.prototype.map.call(doc.querySelectorAll("[data-section]"), function (s) { return s.id; });
      var tops = ids.map(function (id) { return [id, doc.getElementById(id).getBoundingClientRect().top + win.scrollY]; });
      var to = neighbour(ids, currentSection(tops, win.scrollY, 80), event.key === "ArrowRight" ? 1 : -1);
      if (to) doc.getElementById(to).scrollIntoView();
    });
  }

  // ── the explorer on the page (data-explorer, data-live, data-copy) ─────────────────────────────────────────────

  var SVG = "http://www.w3.org/2000/svg";
  function esc(text) {
    return String(text).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;" }[c]; });
  }
  function fixed(x) { return x === x ? (Math.abs(x) >= 100 ? x.toFixed(0) : x.toPrecision(3)) : "–"; }
  var HUES = ["#2f6db3", "#d1802b", "#3d9a5b", "#b8403c", "#7a5bb0", "#8c6d3f", "#c4569c", "#6f7378"];

  function drawLeaderboard(box, order, categories) {
    var shown = order.slice(0, 40), top = Math.max.apply(null, shown.map(function (p) { return p.loss === p.loss ? p.loss : 0; }).concat([1e-12]));
    var row = 18, width = 640, left = 220, h = shown.length * row + 30, out = [];
    shown.forEach(function (p, i) {
      var y = 10 + i * row, x = left;
      out.push('<text x="' + (left - 6) + '" y="' + (y + 12) + '" text-anchor="end">' + (p.rank === 1 ? "★ " : "") +
               esc((p.rank || "–") + "  " + p.point) + "</text>");
      if (p.loss === p.loss) {
        segments(p, categories).forEach(function (s, k) {
          var w = (width - left - 60) * s.length / top;
          if (w > 0) out.push('<rect x="' + x + '" y="' + (y + 2) + '" width="' + w + '" height="' + (row - 5) + '" fill="' +
                              HUES[k % HUES.length] + '"' + (p.vetoed ? ' opacity="0.35"' : "") + "><title>" + esc(s.category) + "</title></rect>");
          x += w;
        });
      }
      out.push('<text x="' + (x + 4) + '" y="' + (y + 12) + '">' + esc(fixed(p.loss) + (p.vetoed ? " vetoed" : "")) + "</text>");
    });
    var key = categories.map(function (k, j) {
      return '<rect x="' + (left + j * 90) + '" y="' + (h - 14) + '" width="10" height="10" fill="' + HUES[j % HUES.length] +
             '"/><text x="' + (left + j * 90 + 14) + '" y="' + (h - 5) + '">' + esc(k) + "</text>";
    });
    box.innerHTML = '<svg xmlns="' + SVG + '" viewBox="0 0 ' + width + " " + h + '" class="live-svg">' + out.join("") + key.join("") + "</svg>" +
      (order.length > shown.length ? "<p class=\"cut\">The first 40 of " + order.length + " points.</p>" : "");
  }

  function drawParallel(box, order, payload, brushes, redraw) {
    var qs = payload.quantities, axes = qs.map(function (q) { return q.name; }).concat(["loss"]);
    var lines = parallelLines(order, payload.values, qs, brushes);
    var width = 640, h = 300, pad = 40, step = (width - 2 * pad) / Math.max(1, axes.length - 1);
    var losses = lines.map(function (l) { return l.at.loss; }), lo = Math.min.apply(null, losses), hi = Math.max.apply(null, losses);
    function y(axis, v) {
      if (axis === "loss") return h - pad - (hi > lo ? (v - lo) / (hi - lo) : 0.5) * (h - 2 * pad);
      var n = qs[axes.indexOf(axis)].values.length;
      return h - pad - (n > 1 ? v / (n - 1) : 0.5) * (h - 2 * pad);
    }
    var out = lines.map(function (l) {
      var d = axes.map(function (a, i) { return (i ? "L" : "M") + (pad + i * step) + " " + y(a, l.at[a]); }).join(" ");
      return '<path d="' + d + '" fill="none" stroke="' + (l.rank === 1 ? "#d1802b" : "var(--accent)") + '" stroke-width="' +
             (l.rank === 1 ? 2.5 : 1) + '" opacity="' + (l.kept ? 0.8 : 0.08) + '"><title>' + esc(l.point) + "</title></path>";
    });
    axes.forEach(function (a, i) {
      var x = pad + i * step, q = qs[i];
      out.push('<line x1="' + x + '" x2="' + x + '" y1="' + pad + '" y2="' + (h - pad) + '" stroke="var(--muted)"/>');
      out.push('<text x="' + x + '" y="' + (pad - 14) + '" text-anchor="middle">' + esc(q ? q.label : "loss") + "</text>");
      (q ? q.values : [lo, hi]).forEach(function (v, k) {
        out.push('<text x="' + (x + 4) + '" y="' + (y(a, q ? k : v) + 4) + '" class="tick">' + esc(q ? v : fixed(v)) + "</text>");
      });
      if (brushes[a]) out.push('<rect x="' + (x - 6) + '" width="12" y="' + Math.min(y(a, brushes[a][0]), y(a, brushes[a][1])) +
                               '" height="' + Math.abs(y(a, brushes[a][0]) - y(a, brushes[a][1])) + '" fill="var(--accent)" opacity="0.25"/>');
      out.push('<rect x="' + (x - 12) + '" width="24" y="' + pad + '" height="' + (h - 2 * pad) + '" fill="transparent" data-axis="' + esc(a) + '" style="cursor:ns-resize"/>');
    });
    var kept = lines.filter(function (l) { return l.kept; }).length;
    box.innerHTML = '<svg xmlns="' + SVG + '" viewBox="0 0 ' + width + " " + h + '" class="live-svg">' + out.join("") + "</svg>" +
      '<p class="cut">' + kept + " of " + lines.length + " points kept" + (Object.keys(brushes).length ? '; <button type="button" data-unbrush>clear</button>' : "") + "</p>";
    var svg = box.querySelector("svg"), from = null;
    function value(axis, event) {
      var r = svg.getBoundingClientRect(), py = (event.clientY - r.top) * h / r.height, t = (h - pad - py) / (h - 2 * pad);
      if (axis === "loss") return lo + t * (hi - lo);
      return t * (qs[axes.indexOf(axis)].values.length - 1);
    }
    each(svg.querySelectorAll("rect[data-axis]"), function (rect) {
      rect.addEventListener("mousedown", function (event) { from = [rect.dataset.axis, value(rect.dataset.axis, event)]; event.preventDefault(); });
    });
    svg.addEventListener("mouseup", function (event) {
      if (!from) return;
      var to = value(from[0], event);
      if (Math.abs(to - from[1]) > 1e-9) brushes[from[0]] = [from[1], to]; else delete brushes[from[0]];
      from = null;
      redraw();
    });
    var clear = box.querySelector("[data-unbrush]");
    if (clear) clear.addEventListener("click", function () { Object.keys(brushes).forEach(function (k) { delete brushes[k]; }); redraw(); });
  }

  function drawDuets(box, order, payload) {
    var qs = payload.quantities, out = [];
    for (var i = 0; i < qs.length; i++) {
      for (var j = i + 1; j < qs.length; j++) {
        var a = qs[i], b = qs[j], cells = duetCells(order, payload.values, a.name, b.name), size = 22, left = 70, topPad = 20;
        var losses = cells.map(function (c) { return c.best; }), lo = Math.min.apply(null, losses), hi = Math.max.apply(null, losses);
        var w = left + a.values.length * size + 10, h = topPad + b.values.length * size + 40, parts = [];
        cells.forEach(function (c) {
          var t = hi > lo ? (c.best - lo) / (hi - lo) : 0;
          parts.push('<rect x="' + (left + a.values.indexOf(c.a) * size) + '" y="' + (topPad + b.values.indexOf(c.b) * size) +
                     '" width="' + (size - 1) + '" height="' + (size - 1) + '" fill="var(--accent)" opacity="' + (1 - 0.85 * t).toFixed(3) +
                     '"><title>' + esc(a.label + " " + c.a + ", " + b.label + " " + c.b + ": " + fixed(c.best) + " (" + c.point + ")") + "</title></rect>");
        });
        b.values.forEach(function (v, k) { parts.push('<text x="' + (left - 4) + '" y="' + (topPad + k * size + 15) + '" text-anchor="end" class="tick">' + esc(v) + "</text>"); });
        a.values.forEach(function (v, k) { parts.push('<text x="' + (left + k * size + 10) + '" y="' + (topPad + b.values.length * size + 12) + '" text-anchor="middle" class="tick">' + esc(v) + "</text>"); });
        parts.push('<text x="' + left + '" y="12">' + esc(b.label + " over " + a.label) + "</text>");
        out.push('<svg xmlns="' + SVG + '" viewBox="0 0 ' + w + " " + h + '" class="duet-svg" style="max-width:' + w + 'px">' + parts.join("") + "</svg>");
      }
    }
    box.innerHTML = '<div class="duets">' + out.join("") + "</div>";
  }

  function drawBoard(box, rows, payload, categoryWeights, observable) {
    var listed = board(rows, payload.chain, categoryWeights, observable);
    box.innerHTML = '<table class="board"><thead><tr><th>#</th><th>point</th><th>loss on it</th></tr></thead><tbody>' +
      listed.map(function (p, i) { return "<tr><td>" + (i + 1) + "</td><td>" + esc(p.point) + "</td><td>" + fixed(p.loss) + "</td></tr>"; }).join("") +
      "</tbody></table>";
  }

  function explorerPage(doc) {
    var host = doc.querySelector("[data-explorer]"), source = doc.getElementById("explorer-data");
    if (!host || !source) return;
    var payload = JSON.parse(source.textContent), rows = expand(payload), brushes = {};
    var recordedOrder = payload.chain.points;
    function read(kind) {
      var out = {};
      each(doc.querySelectorAll("input[data-weight='" + kind + "']"), function (input) { out[input.dataset.key] = +input.value; });
      return out;
    }
    function redraw() {
      each(doc.querySelectorAll("input[data-weight]"), function (input) { input.nextElementSibling.textContent = input.value; });
      var categoryWeights = read("category"), own = read("observable"), groups = read("group");
      var setWeights = {}, recordedSet = {};
      Object.keys(payload.chain.weights).forEach(function (o) {
        recordedSet[o] = payload.chain.weights[o] * (payload.chain.split[o] || 1);
        setWeights[o] = o in own ? own[o] : recordedSet[o];
        Object.keys(payload.chain.groups).forEach(function (g) {
          if (payload.chain.groups[g].indexOf(o) >= 0 && g in groups) setWeights[o] *= groups[g];
        });
      });
      var weights = chainWeights(payload, setWeights, {}), order = standing(payload, rows, categoryWeights, weights);
      var shift = orderShift(recordedOrder, order, 10), said = doc.querySelector("[data-shift]");
      if (said) said.textContent = !shift.differs ? "The order is the recorded one." :
        "The order differs from the recorded one: its first 10 moved " + shift.moved + " place" + (shift.moved === 1 ? "" : "s") + " in all" +
        (shift.largest ? " (the most, " + shift.largest.point + ": from " + shift.largest.from + " to " + shift.largest.to + ")" : "") + ".";
      var live = function (name) { var f = doc.querySelector("[data-live='" + name + "'] .canvas"); return f; };
      if (live("leaderboard")) drawLeaderboard(live("leaderboard"), order, payload.categories);
      if (live("parallel")) drawParallel(live("parallel"), order, payload, brushes, redraw);
      if (live("duet")) drawDuets(live("duet"), order, payload);
      var pick = doc.querySelector("[data-board]");
      if (live("observables") && pick) drawBoard(live("observables"), rows, payload, categoryWeights, pick.value);
      var text = doc.querySelector("[data-snippet]");
      if (text) text.textContent = snippet(payload.set, categoryWeights, payload.chain.category_weights, setWeights, recordedSet);
    }
    each(doc.querySelectorAll("input[data-weight]"), function (input) { input.addEventListener("input", redraw); });
    var pick = doc.querySelector("[data-board]");
    if (pick) pick.addEventListener("change", redraw);
    var reset = doc.querySelector("[data-reset]");
    if (reset) reset.addEventListener("click", function () {
      each(doc.querySelectorAll("input[data-weight]"), function (input) { input.value = input.dataset.recorded; });
      redraw();
    });
    redraw();
  }

  function copies(doc, win) {
    each(doc.querySelectorAll("button[data-copy]"), function (button) {
      button.addEventListener("click", function () {
        var from = doc.getElementById(button.dataset.copy), text = from ? from.textContent : "";
        var done = function () { button.textContent = "Copied"; };
        try {
          if (win.navigator && win.navigator.clipboard) { win.navigator.clipboard.writeText(text).then(done, function () {}); return; }
        } catch (e) { /* the selection below */ }
        var range = doc.createRange();
        range.selectNodeContents(from);
        win.getSelection().removeAllRanges();
        win.getSelection().addRange(range);
      });
    });
  }

  function theme(doc, win) {
    var html = doc.documentElement;
    var dark = !!(win.matchMedia && win.matchMedia("(prefers-color-scheme: dark)").matches);
    var chosen = stored("heimdall.theme");
    if (chosen === "light" || chosen === "dark") html.dataset.theme = chosen;
    each(doc.querySelectorAll("button[data-theme]"), function (button) {
      button.addEventListener("click", function () {
        var next = nextTheme(chooseTheme(html.dataset.theme || stored("heimdall.theme"), dark));
        html.dataset.theme = next;
        store("heimdall.theme", next);
      });
    });
  }

  var logic = { cellValue: cellValue, compareValues: compareValues, sortRows: sortRows, currentSection: currentSection,
                chooseTheme: chooseTheme, nextTheme: nextTheme, figureSize: figureSize, nextSize: nextSize,
                neighbour: neighbour, POWERS: POWERS, powerMean: powerMean, meanOf: meanOf, overCategories: overCategories,
                overObjects: overObjects, reweigh: reweigh, rank: rank, expand: expand, chainWeights: chainWeights,
                standing: standing, segments: segments, orderShift: orderShift, board: board, duetCells: duetCells,
                parallelLines: parallelLines, snippet: snippet };
  if (typeof module !== "undefined" && module.exports) {
    module.exports = logic;
  } else if (typeof document !== "undefined") {
    theme(document, root);
    sortable(document);
    toc(document, root);
    figures(document, root);
    keys(document, root);
    explorerPage(document);
    copies(document, root);
  }
})(typeof window !== "undefined" ? window : this);
