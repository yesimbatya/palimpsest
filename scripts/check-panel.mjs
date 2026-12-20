import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { build } from "../web/node_modules/esbuild/lib/main.js";
const packed = await build({
  entryPoints: ["web/app/annual.ts"],
  bundle: true,
  write: false,
  format: "esm",
});
const {
  panel,
  inspect,
  writeNote,
  bridge,
  unpackPanel,
  eligible,
  groupRows,
  sources,
} = await import(
  "data:text/javascript;base64," +
    Buffer.from(packed.outputFiles[0].contents).toString("base64")
);
const rows = panel.flatMap((a) => a.rows);
test("F3 panel from production browser matches 990 independently prepared exact triplets", () => {
  assert.equal(
    createHash("sha256").update(readFileSync("web/app/scan.ts")).digest("hex"),
    "bb3f196e0a8af9ef2d2f262793ae0458fb5098b50de1919da341ab6690392d8d",
  );
  const [head, ...data] = readFileSync("validation/panel/reference.csv", "utf8")
    .trim()
    .split(/\r?\n/);
  const fields = head.split(",").slice(1);
  function tuple(r) {
    return fields
      .map((f) => (typeof r[f] === "boolean" ? String(Number(r[f])) : r[f]))
      .join(",");
  }
  const expected = data.map((s) => s.slice(s.indexOf(",") + 1));
  assert.equal(rows.length, 990);
  const found = new Set(rows.map(tuple));
  for (const key of expected) assert.ok(found.has(key), "unmatched " + key);
  assert.equal(new Set(expected).size, rows.length);
});
test("F3 round-trip every packed value and all accession identities", () => {
  assert.deepEqual(
    unpackPanel(),
    JSON.parse(readFileSync("data/universe.json")),
  );
  assert.equal(
    panel.reduce((s, x) => s + x.filings, 0),
    143,
  );
});
test("F4/F9 visible category totals equal map counts. No empty cells masquerade as unchanged", () => {
  assert.equal(rows.filter((r) => r.changed).length, 111);
  for (const [mode, total, count] of [
    ["all", 990, 27],
    ["usd", 625, 14],
    ["shares", 365, 13],
  ]) {
    const groups = groupRows(panel, mode);
    const every = groups.flatMap((g) => Object.values(g.years).flat());
    assert.equal(every.length, total);
    assert.equal(every.filter((r) => r.reversal).length, count);
    assert.ok(every.every((r) => eligible(r, mode)));
  }
});
test("F5 JNJ bridge and later-quarter retest use period-specific inputs", () => {
  assert.deepEqual(
    [
      bridge(false, false, false).residual,
      bridge(false, true, false).residual,
      bridge(true, false, false).residual,
      bridge(true, true, false).residual,
      bridge(true, false, true).residual,
    ],
    [56, -248, 556, 180, -96],
  );
});
test("F4 exports identify period, basis and evidence. Imported copies cannot inherit authored claims", () => {
  const r = rows.find(
    (r) => r.ticker === "JNJ" && r.reversal && r.concept.startsWith("Revenue"),
  );
  assert.ok(inspect(r, false));
  assert.ok(!inspect(r, true));
  assert.ok(!inspect({ ...r, original: "123" }, false));
  const text = writeNote(r, false);
  assert.ok(text.includes("Kenvue"));
  assert.ok(!writeNote(r, true).includes("Kenvue"));
  for (const k of [
    "accn",
    "next_accn",
    "concept",
    "end",
    "original",
    "prior",
    "current",
    "mixed",
    "revised",
  ])
    assert.ok(text.includes(r[k]), k);
});
test("F4 original SEC drill-throughs cover only independently checked rows", () => {
  const trusted = rows.filter((r) => sources(r, false).checked);
  assert.equal(trusted.length, 238);
  assert.equal(trusted.filter((r) => r.changed).length, 63);
  for (const r of rows) {
    const { original, later, additional } = sources(r, false);
    const prefix =
      "https://www.sec.gov/Archives/edgar/data/" + Number(r.cik) + "/";
    assert.ok(original.startsWith(prefix + r.accn.replaceAll("-", "") + "/"));
    assert.ok(later.startsWith(prefix + r.next_accn.replaceAll("-", "") + "/"));
    if (additional)
      assert.ok(
        additional.startsWith(prefix + r.next_accn.replaceAll("-", "") + "/"),
      );
    assert.equal(sources(r, true).checked, false);
    assert.equal(sources({ ...r, original: "0" }, false).checked, false);
  }
});
test("F5 J&J operating growth estimates and exact contribution arithmetic", () => {
  assert.deepEqual(
    [bridge(true, true, true).residual, bridge(false, true, true).residual],
    [-430, -1709],
  );
  for (const q of [true, false]) {
    const x = bridge(q, false, false),
      y = bridge(q, false, true);
    assert.equal(x.total - x.darzalex - x.caplyta, x.residual);
    assert.equal(x.residual - x.tremfya, y.residual);
  }
});
test("F9 a reversal involving shares never appears in dollar-only results", () => {
  const splits = panel
    .filter((p) => ["AMZN", "MSFT", "GOOGL", "NVDA"].includes(p.ticker))
    .flatMap((d) => d.rows)
    .filter((r) => r.reversal);
  assert.equal(splits.length, 6);
  assert.ok(splits.every((r) => !eligible(r, "usd") && eligible(r, "shares")));
});
