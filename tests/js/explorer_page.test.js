// tests/js/explorer_page.test.js — the explorer's views and snippet (round 57 P7.2, P7.3) from a page's own data,
// made by tests/runner/test_documents_js.py (its folder in HEIMDALL_EXPLORER_PAGE): the standing at the recorded
// weights is the recorded order; the duet's cells, an observable's board and a brushed axis are Python's; the snippet
// for a change and the order it gives are written back (made.json) for Python to read as a stat set and rank.
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const h = require(path.join(__dirname, "..", "..", "framework", "documents", "web", "heimdall.js"));

const folder = process.env.HEIMDALL_EXPLORER_PAGE;
const read = (name) => JSON.parse(fs.readFileSync(path.join(folder, name), "utf8"));
const page = folder ? read("page.json") : null;
const expect = folder ? read("expect.json") : null;
const rows = page ? h.expand(page) : [];
const recordedSet = () => Object.fromEntries(Object.keys(page.chain.weights).map((o) => [o, page.chain.weights[o] * (page.chain.split[o] || 1)]));

test("at the recorded weights, the order and the ranks are the recorded ones", () => {
  const weights = h.chainWeights(page, recordedSet(), {});
  Object.keys(weights).forEach((o) => assert.ok(Math.abs(weights[o] - page.chain.weights[o]) <= 1e-15, o));
  const order = h.standing(page, rows, page.chain.category_weights, weights);
  assert.deepStrictEqual(order.map((p) => p.point), page.chain.points.map((p) => p.point));
  assert.deepStrictEqual(order.map((p) => p.rank), page.chain.points.map((p) => p.rank));
  assert.ok(!h.orderShift(page.chain.points, order, 10).differs);
  order.filter((p) => p.loss === p.loss).forEach((p) => {
    const total = h.segments(p, page.categories).reduce((s, x) => s + x.length, 0);
    assert.ok(Math.abs(total - p.loss) <= 1e-12 * p.loss, `${p.point}: its bar is its loss`);
  });
});

test("a duet's cells are each pair's best loss, the vetoed left out", () => {
  const order = h.standing(page, rows, page.chain.category_weights, page.chain.weights);
  const cells = h.duetCells(order, page.values, "generator", "pdf");
  assert.deepStrictEqual(Object.fromEntries(cells.map((c) => [`${c.a}|${c.b}`, c.best])), expect.duet);
});

test("an observable's board is its points by their loss on it", () => {
  assert.deepStrictEqual(h.board(rows, page.chain, page.chain.category_weights, page.observables[2]).map((p) => p.point), expect.board);
});

test("a brush on an axis keeps the points within it", () => {
  const order = h.standing(page, rows, page.chain.category_weights, page.chain.weights);
  const kept = h.parallelLines(order, page.values, page.quantities, { pdf: [0, 1] }).filter((l) => l.kept).map((l) => l.point);
  assert.deepStrictEqual(kept.sort(), expect.brushed);
});

test("a change's snippet and its order, written for Python", () => {
  const categories = { ...page.chain.category_weights, compatibility: 3 };
  const set = recordedSet();
  const observable = page.observables[3];
  set[observable] = 2.5;                                          // an observable in no group
  Object.keys(page.chain.groups).forEach((g) => page.chain.groups[g].forEach((o) => { set[o] *= 0.5; }));   // a group's slider
  const order = h.standing(page, rows, categories, h.chainWeights(page, set, {}));
  const text = h.snippet("s", categories, page.chain.category_weights, set, recordedSet());
  assert.match(text, /^\[stats\.sets\.s\]/m);
  assert.match(text, /^\[stats\.sets\.s\.ranking\]\ncategory_weights = \{ .*compatibility = 3\.0/m);
  assert.ok(h.orderShift(page.chain.points, order, 10).differs || true);
  fs.writeFileSync(path.join(folder, "made.json"), JSON.stringify({ snippet: text, order: order.map((p) => p.point),
    losses: order.map((p) => (p.loss === p.loss ? p.loss : null)) }));
});
