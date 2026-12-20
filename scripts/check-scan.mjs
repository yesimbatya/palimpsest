import test from "node:test";
import assert from "node:assert/strict";
import { build } from "../web/node_modules/esbuild/lib/main.js";
const pack = await build({
  entryPoints: ["web/app/scan.ts"],
  bundle: true,
  write: false,
  format: "esm",
});
const { scan, parseCompany, filing, rate } = await import(
  "data:text/javascript;base64," +
    Buffer.from(pack.outputFiles[0].contents).toString("base64")
);
const basic = [
  {
    form: "10-K",
    filed: "2024-02-01",
    accn: "0000000001-24-000010",
    start: "2023-01-01",
    end: "2023-12-31",
    val: 100,
  },
  {
    form: "10-K",
    filed: "2025-02-01",
    accn: "0000000001-25-000015",
    start: "2023-01-01",
    end: "2023-12-31",
    val: 80,
  },
  {
    form: "10-K",
    filed: "2025-02-01",
    accn: "0000000001-25-000015",
    start: "2024-01-01",
    end: "2024-12-31",
    val: 95,
  },
];
function doc(a = basic) {
  return {
    cik: 1,
    entityName: "Test and Co",
    facts: { "us-gaap": { Revenues: { units: { USD: a } } } },
  };
}
function edit(i, d) {
  return basic.map((r, j) => (i === j ? { ...r, ...d } : r));
}
const go = (rows) => scan(doc(rows)).rows;
test("F1 same historical period, opposing directions, exact SEC URLs", () => {
  const out = scan(doc()),
    r = out.rows[0];
  assert.equal(out.rows.length, 1);
  assert.equal(out.filings, 2);
  assert.equal(out.conflicts, 0);
  assert.deepEqual(
    [r.mixed, r.revised, r.changed, r.reversal],
    ["−5.00%", "+18.75%", true, true],
  );
  assert.equal(
    filing(out.cik, r.accn),
    "https://www.sec.gov/Archives/edgar/data/1/000000000124000010/0000000001-24-000010-index.htm",
  );
  assert.throws(() => filing("1", "../../x"));
  assert.throws(() => filing("a/b", r.accn));
});
test("F1 whole file reader keeps large numbers, decimals and exponents exact", () => {
  const s = JSON.stringify(doc())
    .replace('"val":100', '"val":9007199254740993')
    .replace('"val":80', '"val":9.007199254740992e15');
  const u = scan(parseCompany(s));
  assert.equal(u.rows[0].original, "9007199254740993");
  assert.equal(u.rows[0].prior, "9007199254740992");
  assert.equal(u.rows[0].changed, true);
  assert.equal(u.cik, "0000000001");
  assert.equal(rate("3", "4"), "+33.33%");
  assert.equal(rate("32", "31"), "−3.13%");
  assert.equal(rate("32", "33"), "+3.13%");
  assert.equal(rate("0", "3"), null);
});
test("F2 conflicting duplicates withhold evidence, identical repeats count once", () => {
  assert.deepEqual(go([...basic, basic[0]]), go(basic));
  assert.deepEqual(go([...basic].reverse()), go(basic));
  const c = scan(doc([...basic, { ...basic[1], val: 70 }]));
  assert.equal(c.rows.length, 0);
  assert.ok(c.conflicts);
  assert.equal(
    go([...basic, { ...basic[0], accn: "0000000001-24-000003" }]).length,
    0,
  );
});
test("F2 no inference across periods, form, unit, tag or invalid dates", () => {
  for (const [i, x] of [
    [1, { start: "2023-01-02" }],
    [1, { end: "2023-02-29" }],
    [0, { filed: "2025-02-01" }],
    [1, { form: "10-K/A" }],
    [1, { filed: "2025-01-29" }],
    [2, { start: "2024-01-02" }],
    [2, { form: "10-Q" }],
    [2, { filed: "2024-10-20" }],
  ]) {
    assert.equal(go(edit(i, x)).length, 0, JSON.stringify(x));
  }
  const d = doc([basic[0], basic[2]]);
  d.facts["us-gaap"].Revenues.units.shares = [basic[1]];
  d.facts["us-gaap"].SalesRevenueNet = { units: { USD: [basic[1]] } };
  assert.equal(scan(d).rows.length, 0);
});
test("F2 empty, invalid and unsupported inputs never masquerade as unchanged", () => {
  for (const v of [
    null,
    [],
    {},
    { cik: "../", facts: {} },
    { cik: 1, entityName: "x", facts: { "us-gaap": {} } },
  ])
    assert.throws(() => scan(v));
  assert.throws(() => parseCompany("not-json"));
  assert.throws(() => parseCompany("[1,]"));
  const s = scan(doc(edit(0, { val: "1e1000000" })));
  assert.equal(s.rows.length, 0);
  assert.ok(s.ignored);
  assert.equal(go(edit(0, { val: "80.000" }))[0].changed, false);
  assert.equal(go(edit(0, { val: 0 }))[0].mixed, null);
  assert.equal(go(edit(1, { val: -1 }))[0].reversal, false);
  assert.equal(go(edit(1, { val: 95 }))[0].reversal, false);
});
test("F2 only compare successive years, exclude incomplete rows and expose coverage", () => {
  const rows = basic.map((x) => ({ ...x }));
  rows.splice(1, 1);
  const r = scan(doc(rows));
  assert.ok(r.skipped);
  assert.equal(r.rows.length, 0);
  assert.equal(
    go([...basic, { ...basic[2], form: "10-K/A", val: 47 }]).length,
    1,
  );
});
