// UI01 to UI04. Existing integration test uses a separate browser to exercise controls.
// These regression fixtures verify actual R1.1 logic without an external connection.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { build } from "../web/node_modules/esbuild/lib/main.js";
const artifact = await build({
  entryPoints: ["web/app/decisions.ts"],
  bundle: true,
  format: "esm",
  write: false,
});
const { axis, outcomes, selectAt, emphasized, headline, draftId } =
  await import(
    "data:text/javascript;base64," +
      Buffer.from(artifact.outputFiles[0].contents).toString("base64")
  );
const bundle = JSON.parse(readFileSync("web/cases.json", "utf8"));
const [k, q2, q1, m, m2] = bundle.latest.findings;
test("UI01 Threshold is inclusive and never fires on a missing value", () => {
  assert.deepEqual(outcomes(k, 5), [true, false]);
  assert.deepEqual(outcomes(k, 2), [true, true]);
  assert.deepEqual(outcomes(k, 9), [false, false]);
  assert.deepEqual(outcomes({ ...k, consistent: null }, 1), [true, null]);
});
test("UI01 Three endpoints use one linear scale, including rising volumes", () => {
  for (const f of [k, q2, q1, m, m2]) {
    const c = axis(f);
    assert.ok(c.every((v) => v <= 100 && v >= 0));
    const v = [f.original, f.later, f.current].map((o) => Number(o.value));
    assert.ok(
      Math.abs((c[1] - c[0]) / (c[2] - c[0]) - (v[1] - v[0]) / (v[2] - v[0])) <
        0.00001,
    );
  }
  assert.equal(axis({ ...k, current: null }), null);
});
test("UI01 Both cases use calculated values, including the smaller quarters", () => {
  assert.match(headline(k), /8 bp.*2 bp/);
  assert.match(headline(q2), /11 bp.*7 bp/);
  assert.match(headline(m), /7.57%.*34.02%/);
});
test("UI02 Match the correct historical amount or rate in a shared passage", () => {
  for (const f of bundle.latest.findings) {
    for (const x of f.evidence) {
      const parts = emphasized(x.quote, x.raw);
      assert.equal(parts.join(""), x.quote);
      assert.equal(parts[1], x.raw);
    }
  }
  assert.equal(emphasized("no matching figure", "12%")[1], "");
});
test("UI03 Replay keeps the target, withholds unavailable cases and restores choice", () => {
  const first = Object.values(bundle)[0];
  assert.equal(selectAt(first.findings, m.id, true), undefined);
  assert.equal(selectAt(bundle.latest.findings, m.id, true).id, m.id);
  assert.equal(selectAt([m], k.id, true), undefined);
  assert.equal(selectAt([m], k.id, false).id, m.id);
});
test("UI04 Draft identity follows period and evidence version", () => {
  assert.notEqual(draftId(k), draftId(q2));
  assert.notEqual(draftId(k), draftId({ ...k, version: "changed" }));
});
const api = await import(
  "data:text/javascript;base64," +
    Buffer.from(artifact.outputFiles[0].contents).toString("base64")
);
test("W6 dense labels stay vertically separated for every chart in the portable collection", () => {
  for (const snapshot of Object.values(bundle))
    for (const f of snapshot.findings) {
      const points = axis(f);
      if (!points) continue;
      const [a, b, c] = points,
        [x, y] = api.labelPositions(points);
      const gap = Math.abs(a + (c - a) * x - b - (c - b) * y);
      assert.ok(gap > 24, f.period + " labels have a projected gap of " + gap);
    }
});
test("W6 search across issuer names, dates, quote and amount", () => {
  const q = (search) =>
    api
      .findDocs(bundle.latest.documents, bundle.latest.observations, search)
      .map((d) => d.id);
  assert.equal(q("  Kaspi.kz ").length, 8);
  assert.equal(q("Kaspi").length, 8);
  assert.equal(q("  MercadoLibre").length, 2);
  assert.ok(q("Kaspi 1.03%").includes("K3"));
  assert.ok(q("Q3 2025 1.09%").includes("K1"));
  assert.deepEqual(q("nonsense-invalid-issuer"), []);
});
test("W5 accounting supplement is gated on the right source versions", () => {
  assert.equal(api.hasAnnex(k), true);
  assert.equal(api.hasAnnex(q1), false);
  assert.equal(
    api.hasAnnex({ ...k, later: { ...k.later, sha256: "edited" } }),
    false,
  );
  assert.equal(api.feeState(k), "overlap");
  assert.equal(api.feeState(q2), "incomplete");
  assert.equal(
    api.feeState({ ...k, bridge: [k.bridge[0], { low: "149", high: "150" }] }),
    "apart",
  );
});
