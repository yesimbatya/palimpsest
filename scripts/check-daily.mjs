// Black-box CLI tests. All fixtures are synthetic and contain no issuer labels.
import test from "node:test";
import assert from "node:assert/strict";
import {
  mkdtempSync, mkdirSync, rmSync, readFileSync, writeFileSync, existsSync,
  realpathSync, statSync, symlinkSync, truncateSync, readdirSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { createHash } from "node:crypto";

const script = fileURLToPath(new URL("run-scan.mjs", import.meta.url));
function sandbox(t) {
  const dir = mkdtempSync(join(realpathSync(tmpdir()), "daily-test-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const input = join(dir, "in");
  mkdirSync(input);
  function run(result = "brief.md", opts = [], source = input) {
    const dest = join(dir, result);
    const child = spawnSync(process.execPath, [script, "--input", source, "--output", dest, ...opts],
      { cwd: dir, encoding: "utf8", timeout: 15000 });
    assert.ifError(child.error);
    return { status: child.status, stderr: child.stderr, stdout: child.stdout, dest,
      text: child.status === 1 ? "" : readFileSync(dest, "utf8") };
  }
  return { dir, input, run, put: (name, raw) => writeFileSync(join(input, name), raw) };
}

function sample(cik = 1000001, original = 100, prior = 80, current = 95) {
  function fact(year, filing, val) {
    const yy = String(filing).slice(-2);
    return { start: year + "-01-01", end: year + "-12-31", form: "10-K",
      filed: filing + "-02-20", val, accn: String(cik).padStart(10, "0") + "-" + yy + "-000015" };
  }
  return JSON.stringify({
    cik, entityName: "Fixture " + cik,
    facts: { "us-gaap": { Revenues: { units: { USD: [
      fact(2023, 2024, original), fact(2023, 2025, prior), fact(2024, 2025, current),
    ] } } } },
  });
}

test("D1 D2 batch output is reproducible, traceable, private and date-inclusive", (t) => {
  const { put, run, dir } = sandbox(t);
  const raw = sample();
  put("private-name.JSON", raw);
  put("notes.txt", "do not read");
  const opts = ["--since", "2025-02-20"];
  const first = run("first.md", opts);
  assert.equal(first.status, 0, first.stderr);
  const report = first.text;
  assert.equal(run("second.md", opts).text, report);
  assert.equal(statSync(first.dest).mode & 0o077, 0);
  assert.ok(report.includes(createHash("sha256").update(raw).digest("hex")));
  assert.match(report, /2024-02-20/);
  assert.match(report, /2025-02-20/);
  assert.match(report, /−5\.00%/);
  assert.match(report, /\+18\.75%/);
  assert.ok((report.match(/https:\/\/www\.sec\.gov\/Archives\//g) || []).length >= 2);
  assert.doesNotMatch(report, /private-name|do not read/);
  assert.equal(report.includes(dir), false);
  const empty = run("after.md", ["--since", "2025-02-21"]);
  assert.equal(empty.status, 0);
  assert.match(empty.text, /No comparisons in this filing window/);
  assert.doesNotMatch(empty.text, /18\.75%/);
  assert.ok(empty.text.includes(createHash("sha256").update(raw).digest("hex")));
});

test("D3 D6 reversals lead, then relative revisions, with every change accounted for", (t) => {
  const { put, run } = sandbox(t);
  put("00.json", sample(1000001, 100, 60, 140));
  put("01.json", sample(1000002, 100, 99, 110));
  put("02.json", sample(1000003, 100, 98, 99));
  for (let i = 4; i <= 10; i++) put(i + ".json", sample(1000000 + i, 100, 90, 140));
  put("same.json", sample(1000011, 7, 7, 8));
  put("zero.json", sample(1000012, 0, 2, 10));
  const result = run();
  assert.equal(result.status, 0, result.stderr);
  const text = result.text;
  assert.match(text, /12 comparisons · 11 changed · 1 unchanged · 1 direction reversal/);
  assert.ok(text.indexOf("0001000003") < text.indexOf("0001000001"));
  assert.ok(text.indexOf("0001000001") < text.indexOf("0001000002"));
  assert.match(text, /Other changes \(3\)/);
  assert.match(text, /Check base/);
  assert.doesNotMatch(text, /NaN|Infinity/);
});

test("D4 partial and duplicate sources do not silently inflate coverage", (t) => {
  const { put, run } = sandbox(t);
  put("a.json", sample());
  put("b.json", sample(1000001, 100, 90, 110));
  put("c.json", sample(1000002, 100, 100, 120));
  put("secret.json", "{SECRET damaged JSON");
  const noPair = JSON.parse(sample(1000003));
  noPair.facts["us-gaap"].Revenues.units.USD.length = 1;
  put("single.json", JSON.stringify(noPair));
  const r = run();
  assert.equal(r.status, 2, r.stderr);
  assert.match(r.text, /1 comparison · 0 changed · 1 unchanged/);
  assert.equal(r.text.match(/Duplicate issuer/g)?.length, 2);
  assert.match(r.text, /No eligible pair|Unsupported/);
  assert.match(r.text, /Invalid JSON/);
  assert.doesNotMatch(r.text + r.stderr + r.stdout, /SECRET|secret\.json|18\.75%/);
});

test("D5 unsafe paths and invalid options never overwrite or follow links", (t) => {
  const { dir, input, run, put } = sandbox(t);
  put("a.json", sample());
  writeFileSync(join(dir, "keep.md"), "preserve");
  symlinkSync(join(dir, "keep.md"), join(dir, "link.md"));
  symlinkSync(input, join(dir, "alias"));
  assert.equal(run("keep.md").status, 1);
  assert.equal(run("link.md").status, 1);
  assert.equal(run("alias/sub.md").status, 1);
  assert.equal(run("point.md", [], join(dir, "alias")).status, 1);
  assert.equal(readFileSync(join(dir, "keep.md"), "utf8"), "preserve");
  for (const opt of [["--since", "2025-02-29"], ["--unknown", "x"], ["--input", input]]) {
    assert.equal(run("bad.md", opt).status, 1);
  }
  assert.equal(existsSync(join(dir, "bad.md")), false);
  assert.deepEqual(readdirSync(input), ["a.json"]);
});

test("D5 rejects linked, nonregular and oversized entries without exposing data", (t) => {
  const { dir, input, run, put } = sandbox(t);
  symlinkSync(join(dir, "not-present"), join(input, "linked.json"));
  mkdirSync(join(input, "folder.json"));
  put("huge.json", "");
  truncateSync(join(input, "huge.json"), 25 * 1024 * 1024 + 1);
  put("![go](file).json", sample().replace("Fixture 1000001", "![x](file) <img src=x> | unsafe"));
  const r = run();
  assert.equal(r.status, 2, r.stderr);
  assert.match(r.text, /25 MiB/);
  assert.match(r.text, /regular file/);
  assert.doesNotMatch(r.text, /!\[|<img|\(file\)|\| unsafe/);
});

test("D4 empty folder is an error, never a clean scan", (t) => {
  const { dir, run } = sandbox(t);
  const r = run();
  assert.equal(r.status, 1);
  assert.equal(existsSync(join(dir, "brief.md")), false);
  assert.match(r.stderr, /No JSON/);
});

test("D7 several changes in one filing pair share a single priority slot", (t) => {
  const { run, put } = sandbox(t);
  const x = JSON.parse(sample(1000001, 1500000000, 1300000000, 1400000000));
  const tags = x.facts["us-gaap"];
  tags.NetIncomeLoss = JSON.parse(sample(1000001, 50, 10, 60)).facts["us-gaap"].Revenues;
  put("a.json", JSON.stringify(x));
  const r = run();
  assert.equal(r.status, 0, r.stderr);
  assert.match(r.text, /2 changed · 0 unchanged · 1 direction reversal/);
  assert.match(r.text, /1 filing pair with changes/);
  assert.equal(r.text.match(/^### [0-9]/gm)?.length, 1);
  assert.match(r.text, /1,500,000,000/);
  assert.match(r.text, /NetIncomeLoss/);
  assert.ok(r.text.indexOf("Revenues") < r.text.indexOf("NetIncomeLoss"));
});

test("D4 contradictory values are visible alongside unaffected matches", (t) => {
  const { run, put } = sandbox(t);
  const x = JSON.parse(sample());
  const tags = x.facts["us-gaap"];
  tags.NetIncomeLoss = JSON.parse(sample(1000001, 1, 1, 3)).facts["us-gaap"].Revenues;
  tags.Revenues.units.USD.push({ ...tags.Revenues.units.USD[0], val: 101 });
  put("a.json", JSON.stringify(x));
  const r = run();
  assert.equal(r.status, 2);
  assert.match(r.text, /1 comparison · 0 changed/);
  assert.match(r.text, /Conflicts excluded/);
  assert.doesNotMatch(r.text, /18\.75%/);
});

test("D3 relative change ordering retains digits beyond native floating-point precision", (t) => {
  const { run, put } = sandbox(t);
  // Both revisions display a tiny change. Q2 is bigger even though its CIK sorts last.
  const input = (id, prior) => sample(id, 100, 95, 110)
    .replace('"val":100', '"val":1e17')
    .replace('"val":95', '"val":' + prior)
    .replace('"val":110', '"val":1.1e17');
  put("Q1.json", input(1000001, "100000000000000001"));
  put("Q2.json", input(1000002, "100000000000000002"));
  const r = run();
  assert.equal(r.status, 0);
  assert.match(r.text, /2 changed/);
  assert.ok(r.text.indexOf("0001000002") < r.text.indexOf("0001000001"));
  assert.match(r.text, /100,000,000,000,000,002/);
});

function switchTag() {
  const x = JSON.parse(sample());
  const g = x.facts["us-gaap"];
  g.SalesRevenueNet = { units: { USD: [g.Revenues.units.USD.shift()] } };
  return x;
}

test("D8 separate revenue reading queue has no values, respects cutoff, and counts no match", (t) => {
  const { run, put } = sandbox(t);
  put("a.json", JSON.stringify(switchTag()));
  const first = run("first.md", ["--since", "2025-02-20"]);
  assert.equal(first.status, 2);
  assert.match(first.text, /0 comparisons · 0 changed/);
  assert.match(first.text, /Review revenue tags manually/);
  assert.match(first.text, /SalesRevenueNet.*Revenues/);
  assert.doesNotMatch(first.text, /18\.75%|−5\.00%/);
  const second = run("second.md", ["--since", "2025-02-21"]);
  assert.doesNotMatch(second.text, /Review revenue tags manually/);
});

test("D8 Dover 2018 prompts manual comparison of the 2017 revenue tags", (t) => {
  const { run, put } = sandbox(t);
  const data = JSON.parse(readFileSync(new URL("../validation/external/inputs.json", import.meta.url)));
  const row = data.find((x) => x.issuer.cik === "0000029905");
  put("dover.json", JSON.stringify(row.issuer));
  const report = run().text;
  assert.match(report, /2017-01-01.*2017-12-31.*SalesRevenueNet.*Revenues.*0000029905-18-000013.*0000029905-19-000019/);
});

test("D8 abstains on overlap, date mismatch, duplicate values, malformed links and gaps", async () => {
  const { build } = await import("../web/node_modules/esbuild/lib/main.js");
  const bundle = await build({
    entryPoints: [fileURLToPath(new URL("../web/app/handoffs.ts", import.meta.url))],
    bundle: true, write: false, format: "esm", logLevel: "silent",
  });
  const { handoffs } = await import("data:text/javascript;base64," + Buffer.from(bundle.outputFiles[0].contents).toString("base64"));
  assert.deepEqual(handoffs(switchTag()), [{
    start: "2023-01-01", end: "2023-12-31", next_end: "2024-12-31",
    from: "SalesRevenueNet", to: "Revenues", accn: "0001000001-24-000015",
    next_accn: "0001000001-25-000015", next_filed: "2025-02-20",
  }]);
  for (const mutate of [
    (a,b) => a.push({...b[0]}),
    (a,b) => b[0].start = "2023-01-02",
    (a,b) => b.push({...b[0], val: 9}),
    (a,b) => b[1].accn = "file:",
    (a,b) => b[1].start = "2024-01-02",
    (a,b) => b[1].filed = "2025-02-30",
    (a,b) => b[1].val = "not a number",
    (a,b) => b[1].form = "10-Q",
    (a,b) => b.push({...b[1], accn: "0001000001-25-000016"}),
  ]) {
    const x = switchTag(), g = x.facts["us-gaap"];
    mutate(g.SalesRevenueNet.units.USD, g.Revenues.units.USD);
    assert.deepEqual(handoffs(x), []);
  }
  for (const x of [null, {}, {cik: 3}, [], JSON.parse(sample())]) assert.deepEqual(handoffs(x), []);
});
