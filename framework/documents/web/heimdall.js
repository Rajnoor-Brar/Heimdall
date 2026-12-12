/* framework/documents/web/heimdall.js — the one shell's behaviours (round 43 P3.2, R43 § The web pages, D20): one classic
   script (a browser refuses a module from file://), no library. Each behaviour is switched on by a data attribute:
   data-sort (a table sorted by a header), data-toc (the contents: the section being read, folding), data-figure (a
   view's size, S / M / L, remembered per page), data-keys (← → between sections), data-theme (light or dark,
   remembered). data-copy and data-explorer are round 57's. A remembered choice is read inside try: the page works the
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
                neighbour: neighbour };
  if (typeof module !== "undefined" && module.exports) {
    module.exports = logic;
  } else if (typeof document !== "undefined") {
    theme(document, root);
    sortable(document);
    toc(document, root);
    figures(document, root);
    keys(document, root);
  }
})(typeof window !== "undefined" ? window : this);
