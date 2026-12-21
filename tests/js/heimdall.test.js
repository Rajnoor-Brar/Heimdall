// tests/js/heimdall.test.js — heimdall.js's logic under Node (round 43 P3.3, W3, D20): the sort (numbers, blanks, bands
// kept by the page's tbody, pinned rows), the section being read, the theme, a figure's size and the keys' neighbour.
// Run by `node --test` from tests/runner/test_documents_js.py when node is on PATH.
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const path = require("node:path");
const h = require(path.join(__dirname, "..", "..", "framework", "documents", "web", "heimdall.js"));

const rows = (values, pinned = []) => values.map((v, i) => ({ i, value: h.cellValue(v), pinned: pinned.includes(i) }));
const order = (sorted) => sorted.map((r) => r.i);

test("a cell's value: numbers as numbers, commas and percent dropped; a blank, a dash and ref are null", () => {
  assert.strictEqual(h.cellValue("1,234.5"), 1234.5);
  assert.strictEqual(h.cellValue("12%"), 12);
  assert.strictEqual(h.cellValue(" -0.5 "), -0.5);
  assert.strictEqual(h.cellValue("abc"), "abc");
  for (const blank of ["", "  ", "–", "ref", undefined, null]) assert.strictEqual(h.cellValue(blank), null);
});

test("numbers sort as numbers, not as text", () => {
  assert.deepStrictEqual(order(h.sortRows(rows(["10", "9", "100", "1.5"]), 0, true)), [3, 1, 0, 2]);
  assert.deepStrictEqual(order(h.sortRows(rows(["10", "9", "100", "1.5"]), 0, false)), [2, 0, 1, 3]);
});

test("numbers before text; blanks last whichever way", () => {
  const given = rows(["b", "", "2", "–", "a", "1"]);
  assert.deepStrictEqual(order(h.sortRows(given, 0, true)), [5, 2, 4, 0, 1, 3]);
  assert.deepStrictEqual(order(h.sortRows(given, 0, false)), [0, 4, 2, 5, 1, 3]);
});

test("ties keep the table's order; the label column puts it back", () => {
  const given = rows(["1", "1", "0", "1"]);
  assert.deepStrictEqual(order(h.sortRows(given, 0, true)), [2, 0, 1, 3]);
  const shuffled = h.sortRows(given, 0, false);
  assert.deepStrictEqual(order(h.sortRows(shuffled, -1, true)), [0, 1, 2, 3]);
});

test("a pinned row (a mean) stays last, however the table is sorted", () => {
  const given = rows(["3", "1", "2", "0"], [1]);
  assert.deepStrictEqual(order(h.sortRows(given, 0, true)), [3, 2, 0, 1]);
  assert.deepStrictEqual(order(h.sortRows(given, 0, false)), [0, 2, 3, 1]);
});

test("a band's rows sort within it: each tbody is sorted on its own", () => {
  const bands = [rows(["2", "1"]), rows(["9", "0", "5"])];
  assert.deepStrictEqual(bands.map((b) => order(h.sortRows(b, 0, true))), [[1, 0], [1, 2, 0]]);
});

test("the section being read: the last whose top is above the line", () => {
  const tops = [["a", 0], ["b", 400], ["c", 900]];
  assert.strictEqual(h.currentSection(tops, 0, 80), "a");
  assert.strictEqual(h.currentSection(tops, 330, 80), "b");
  assert.strictEqual(h.currentSection(tops, 2000, 80), "c");
  assert.strictEqual(h.currentSection([["a", 500]], 0, 80), "a");
  assert.strictEqual(h.currentSection([], 0, 80), null);
});

test("the theme: a stored choice wins, else the system's; the toggle flips it", () => {
  assert.strictEqual(h.chooseTheme("dark", false), "dark");
  assert.strictEqual(h.chooseTheme("light", true), "light");
  assert.strictEqual(h.chooseTheme(null, true), "dark");
  assert.strictEqual(h.chooseTheme("purple", false), "light");
  assert.strictEqual(h.nextTheme("dark"), "light");
  assert.strictEqual(h.nextTheme("light"), "dark");
});

test("a figure's size: S, M or L, L when none or nonsense is stored; a click the next", () => {
  assert.strictEqual(h.figureSize(null), "L");
  assert.strictEqual(h.figureSize("XL"), "L");
  assert.strictEqual(h.figureSize("S"), "S");
  assert.deepStrictEqual(["S", "M", "L"].map(h.nextSize), ["M", "L", "S"]);
});

test("← → between sections, held at the ends", () => {
  const ids = ["a", "b", "c"];
  assert.strictEqual(h.neighbour(ids, "b", 1), "c");
  assert.strictEqual(h.neighbour(ids, "c", 1), "c");
  assert.strictEqual(h.neighbour(ids, "a", -1), "a");
  assert.strictEqual(h.neighbour(ids, "x", 1), "a");
});
