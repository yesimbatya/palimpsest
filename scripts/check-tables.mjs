import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { build } from "../web/node_modules/esbuild/lib/main.js";
const out = await build({
  entryPoints: ["web/app/tables.ts"],
  bundle: true,
  write: false,
  format: "esm",
});
const { compare, example, report, fmt, margins } = await import(
  "data:text/javascript;base64," +
    Buffer.from(out.outputFiles[0].contents).toString("base64")
);
const run = (a, b) => compare(a, b);
const one = (a, b, c) => run("A\t" + a, "A\t" + b + "\t" + c).rows[0];
test("W1 MSFT annual reports reverse the sign with exact rounding", () => {
  const r = run(...example("income"));
  assert.equal(r.rows.length, 4);
  assert.equal(r.rows[0].label, "Intelligent Cloud");
  assert.deepEqual(
    [r.rows[0].mixed, r.rows[0].revised],
    ["−10.07%", "+17.92%"],
  );
  assert.equal(r.rows[0].state, "Direction flips");
  assert.equal(r.total, "balanced");
  assert.equal(r.rows[3].state, "Same figure");
  assert.equal(run(...example("revenue")).total, "balanced");
  assert.equal(run(...example("revenue")).rows[0].revised, "+21.50%");
});
test("W2 tab, CSV, grouping, quotes, BOM and parentheses", () => {
  const r = run(
    '\ufefflabel,original\r\n"A, B","2,000"\r\nOther,(30)',
    "label\tprior\tcurrent\nother\t40\t50\n A,  B \t1000\t2000",
  );
  assert.equal(r.rows[0].revised, "+100.00%");
  assert.equal(r.rows[1].mixed, null);
  assert.equal(r.rows[1].revised, "+25.00%");
});
test("W2 no accidental inner join, no imputation", () => {
  const r = run("Store,3\nOffice,120", "office,119,122\nOther,22,33");
  assert.equal(r.rows.length, 3);
  assert.equal(r.rows.filter((x) => x.state === "Missing row").length, 2);
  assert.equal(r.rows[0].revised, null);
});
test("W3 exact half-away rounding and sign guard", () => {
  assert.equal(one("20000", "1000", "20001").mixed, "+0.01%");
  assert.equal(one("20000", "1000", "19999").mixed, "−0.01%");
  assert.equal(one("-5", "0", "10").mixed, null);
  assert.equal(one("5", "0", "10").revised, null);
  assert.equal(one("10", "10", "(5)").revised, "−150.00%");
  assert.equal(one("199", "199.3", "229.0").state, "Possible rounding");
  assert.equal(one("199", "197.6", "229.0").state, "Revised");
  assert.equal(one("99.00", "99.0", "100").state, "Same figure");
});
test("W3 exact totals, with no tolerance for missing rows", () => {
  assert.equal(
    run("A,0.1\nB,0.2\nTotal,0.3", "A,0.2,0.2\nB,0.3,0.3\nTotal,0.5,0.5").total,
    "balanced",
  );
  assert.equal(run("A,4\nTotal,4", "A,6,9\nTotal,6,8").total, "mismatch");
  assert.equal(run("A,4\nTotal,4", "Total,4,5").total, "incomplete");
});
test("W3 fail closed on bad cells, duplicates, no matches, unsupported formulas", () => {
  for (const a of [
    "",
    "X,3",
    "A,1\na ,3",
    "A,1.2.3",
    "A,1,2",
    "A,",
    "A,NaN",
    "A,1e3",
    "A,=0+2",
    "A,3%",
    "A,1.1234567",
    'A,"1,20"',
    'A,"1',
    "\t4",
    "=WEBSERVICE(1),2",
    "A,3\nA,4",
    "x".repeat(100001),
  ])
    assert.throws(() => run(a, "A,4,5"), a.slice(0, 50));
});
test("W4 export includes unmatched rows, treated as text and no sample attribution", () => {
  const t = report(run("A,2\nB,6", "A,4,3"), "Custom table");
  assert.match(t, /−25.00%/);
  assert.match(t, /Missing row/);
  assert.match(t, /B/);
  assert.doesNotMatch(t, /Microsoft|sec.gov/);
  assert.throws(() => run("A,4\n<img src=x>,2", "A,3,4"));
});
test("W3 Twitter filing example distinguishes changed mDAU from unchanged GAAP revenue", () => {
  const r = run(
    ...["before", "after"].map((f) =>
      readFileSync("validation/twitter/" + f + ".csv", "utf8"),
    ),
  );
  assert.deepEqual(
    r.rows.map((x) => [x.state, x.mixed, x.revised]),
    [
      ["Revised", "+15.08%", "+15.89%"],
      ["Same figure", "+15.92%", "+15.92%"],
    ],
  );
});
test("W1 margin bridge is independent of the mixed baseline",()=>{
 const cloud=margins(0)
 assert.equal(cloud.base,"43.23%")
 assert.equal(cloud.latest,"41.96%")
 assert.equal(cloud.change,-127n)
 assert.equal(87464-29611-20040,37813)
 assert.equal(106265-40171-21505,44589)
 assert.equal(((29611/87464-40171/106265)*10000).toFixed(1),"-394.8")
 assert.equal(((20040/87464-21505/106265)*10000).toFixed(1),"267.5")
})
test("W2 exact rational bounds on 1,000 generated comparisons",()=>{
 // A different check than rounding with a precomputed ratio. The distance
 // between the rendered growth and the rational value must be <= 0.005 pp.
 let seed=2357
 const next=()=>{seed=(seed*16807)%2147483647;return seed}
 for(let i=0;i<1000;i++){
   const o=1+next(),p=1+next(),c=next()-750000000
   const row=one(o,p,c)
   for(const [idx,d] of [o,p].entries()){
     const error=BigInt(c-d)*10000n-row.rates[idx]*BigInt(d)
     assert.ok(2n*(error<0n?-error:error)<=BigInt(d))
   }
   assert.equal(row.state==="Direction flips",(c>o&&c<p)||(c<o&&c>p))
 }
})
test('W3 250-row reverse ordering, limit check, and exact values above the binary integer range',()=>{
 const a=Array.from({length:250},(_,i)=>'item '+i+','+(i+1))
 const b=a.map(l=>l+',400').reverse()
 const r=run(a.join('\n'),b.join('\n'))
 assert.equal(r.rows.length,250)
 assert.ok(r.rows.every(x=>x.move===0n))
 assert.throws(()=>run(a.join('\n')+'\nlast,5',b.join('\n')),/250/)
 const large=one('999999999999999.123456','999999999999999.123457','888888888888888.123456')
 assert.equal(large.move,1n)
 assert.equal(fmt(large.cells[0].n),'999,999,999,999,999.123456')
})
