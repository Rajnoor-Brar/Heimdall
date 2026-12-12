// tests/js/explorer.test.js — the explorer's chain in heimdall.js held to Python's (round 57 P6.2, A14, D5): each
// fixture (made by tests/runner/test_documents_js.py from chains ranked now, its folder in HEIMDALL_EXPLORER_FIXTURES)
// re-weighed here gives the chain's own order, ranks and losses, to 1e-12 relative. The vetoes are the recorded ones (U3).
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const h = require(path.join(__dirname, "..", "..", "framework", "documents", "web", "heimdall.js"));

const folder = process.env.HEIMDALL_EXPLORER_FIXTURES;
const fixtures = folder ? fs.readdirSync(folder).filter((f) => /^explorer-.*\.json$/.test(f)).sort() : [];

function close(got, want, what) {
  if (want === null) return assert.ok(got !== got || got === null, `${what}: ${got} for no loss`);
  assert.ok(Math.abs(got - want) <= 1e-12 * Math.abs(want), `${what}: ${got} against ${want}`);
}

function ranked(fixture, categoryWeights, weights) {
  const vetoes = new Map(fixture.data.points.map((p) => [`${p.stratum}\u0000${p.point}`, p]));
  const losses = new Map(h.reweigh(fixture.costs, fixture.data, categoryWeights, weights)
    .map((p) => [`${p.stratum}\u0000${p.point}`, p.loss]));
  return h.rank([...vetoes].map(([key, p]) => ({ stratum: p.stratum, point: p.point, vetoed: p.vetoed,
    failed_pages: p.failed_pages, loss: losses.has(key) ? losses.get(key) : NaN })));
}

function same(got, expect, what) {
  assert.deepStrictEqual(got.map((p) => p.point), expect.map((p) => p.point), `${what}: the order`);
  assert.deepStrictEqual(got.map((p) => p.rank), expect.map((p) => p.rank), `${what}: the ranks`);
  got.forEach((p, i) => close(p.loss, expect[i].loss, `${what}: ${p.point}`));
}

test("the fixtures are there", () => assert.ok(fixtures.length > 0, "HEIMDALL_EXPLORER_FIXTURES names no fixture"));

for (const name of fixtures) {
  test(`${name}: the recorded order and each weight change, as the chain gives them`, () => {
    const fixture = JSON.parse(fs.readFileSync(path.join(folder, name), "utf8"));
    same(ranked(fixture), fixture.recorded, "recorded");
    fixture.cases.forEach((c, k) => same(ranked(fixture, c.category_weights, c.weights), c.expect, `change ${k + 1}`));
  });
}

test("a mean the page does not hold is NaN; the power means are the registry's", () => {
  assert.ok(Number.isNaN(h.meanOf("median", [1, 2, 3])));
  close(h.meanOf("rms", [3, 4], [1, 1]), Math.sqrt(12.5), "rms");
  close(h.meanOf("geometric", [2, 8]), 4, "geometric");
  close(h.meanOf("harmonic", [1, 4], [1, 1]), 1.6, "harmonic");
  assert.strictEqual(h.meanOf("max", [1, 7, 3]), 7);
  assert.ok(Number.isNaN(h.meanOf("geometric", [0, 1])), "a zero refused, as Python does");
});
