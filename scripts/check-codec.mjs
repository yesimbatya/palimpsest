import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { pack, unpack, checksum } from "../web/codec.mjs";
import { assemble } from "../web/portable.mjs";

const raw = readFileSync(new URL("../web/cases.json", import.meta.url), "utf8");
const original = JSON.parse(raw);
const data = pack(original);

test("P01 Every snapshot, source, cutoff and note survives compaction", () => {
  const restored = unpack(data, checksum(data));
  assert.deepStrictEqual(restored, original);
  assert.equal(JSON.stringify(restored), JSON.stringify(original));
  const after = Buffer.byteLength(data);
  const before = Buffer.byteLength(raw);
  console.log(`Snapshot data · ${before} → ${after} UTF-8 bytes`);
  assert.ok(after < before / 5);
});

test("P02 Script delimiters, prototype keys, line endings and Unicode stay data", () => {
  const quote = "</sCript><script>alert(1)</script><!--\n\r\n\u2028\u2029₸";
  const value = {
    ["__proto__"]: { quote },
    constructor: "constructor",
    nested: [null, [], {}, "a", false, 0, "a\n\nb\n", [true, -2.5]],
    "\n": "x",
  };
  const payload = pack(value);
  assert.doesNotMatch(payload, /[<\u2028\u2029]/);
  const restored = unpack(payload, checksum(payload));
  assert.deepStrictEqual(restored, value);
  assert.equal(Object.getPrototypeOf(restored), Object.prototype);
});

test("P03 Corruption, truncation, wrong entry kinds and invalid references stop decoding", () => {
  assert.throws(() => unpack(data.slice(0, -1), checksum(data)));
  assert.throws(() => unpack(data.replace("2024", "2099"), checksum(data)));
  for (const bad of [
    "",
    "[]",
    "null",
    "{}",
    '[["a",0]]',
    '[["o",1]]',
    '[["?",1]]',
    '[2,["s",0]]',
    '[["a",-1]]',
  ]) {
    assert.throws(() => unpack(bad, checksum(bad)), bad);
  }
});

test("P04 Repeated entries are immutable, including nested data", () => {
  const pair = [{ notes: ["proof"] }, { notes: ["proof"] }];
  const payload = pack(pair);
  const result = unpack(payload, checksum(payload));
  assert.equal(result[0], result[1]);
  assert.throws(() => result[0].notes.push("edit"), TypeError);
  assert.throws(() => {
    result[0].notes = [];
  }, TypeError);
  assert.deepStrictEqual(result, pair);
});

test("P05 The generated offline page is self-contained and has a fallback", async () => {
  const { html } = await assemble();
  assert.ok(html.includes(data));
  assert.ok(html.includes('type="application/json"'));
  assert.ok(html.includes('role="alert"'));
  assert.ok(html.includes("<noscript>"));
  assert.doesNotMatch(
    html,
    /<script[^>]*\bsrc\s*=|<link[^>]*\bhref\s*=|window\.savedCases/i,
  );
  const css = html.match(/<style>([\s\S]*?)<\/style>/)[1];
  assert.doesNotMatch(css, /@import\s/i);
  const urls = [...css.matchAll(/url\(([^)]+)\)/g)];
  assert.equal(
    urls.filter(([, url]) => /^["']?data:font\/woff2;base64,/.test(url)).length,
    4,
  );
  for (const [, url] of urls) assert.match(url, /^["']?data:/);
  console.log(`Complete offline file · ${Buffer.byteLength(html)} UTF-8 bytes`);
});
