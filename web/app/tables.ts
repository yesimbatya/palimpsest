// Reconcile two small analyst-selected tables entirely in memory.
// One integer unit is one millionth of the display unit from the input table.
import msft from "../../data/msft.json";
const scale = 1000000n;
export type Cell = { n: bigint; tick: bigint; text: string };
type SourceRow = { label: string; values: Cell[] };
export type Comparison = {
  label: string;
  cells: (Cell | undefined)[];
  mixed: string | null;
  revised: string | null;
  state: string;
  move: bigint | null;
  rates: (bigint | null)[];
};
export type Result = {
  rows: Comparison[];
  total: "balanced" | "incomplete" | "mismatch" | "none";
  mismatches: string[];
};
const key = (s: string) => s.trim().replace(/\s+/g, " ").toLowerCase();
export function example(metric: "income" | "revenue"): [string, string] {
  const lines = (col: number[]) =>
    msft.rows
      .map((row) => [row.label, ...col.map((i) => row[metric][i])].join("\t"))
      .join("\n");
  return [
    "label\toriginal\n" + lines([0]),
    "label\tprior\tcurrent\n" + lines([1, 2]),
  ];
}
export function fmt(n: bigint, digits = 0) {
  const sign = n < 0n ? "−" : "",
    v = n < 0n ? -n : n;
  const tail = String(v % scale)
    .padStart(6, "0")
    .replace(/0+$/, "")
    .padEnd(digits, "0");
  return sign + (v / scale).toLocaleString("en-US") + (tail ? "." + tail : "");
}
function readNumber(raw: string, location: string) {
  const v = raw.replace(/^−/, "-").replace(/^\(([^()+-]+)\)$/, "-$1");
  if (
    !/^[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,6})?$/.test(v) ||
    v.length > 27
  )
    throw Error(
      location +
        " needs a number. Use 1234.56, with up to six decimals, and no currency symbol or %.",
    );
  const [int, frac = ""] = v.replace(/,/g, "").replace(/^[+-]/, "").split(".");
  const n =
    (BigInt(int) * scale + BigInt(frac.padEnd(6, "0"))) *
    (v.startsWith("-") ? -1n : 1n);
  if (n >= 10n ** 21n || n <= -(10n ** 21n))
    throw Error(location + " exceeds 15 integer digits.");
  return { n, tick: 10n ** BigInt(6 - frac.length), text: fmt(n, frac.length) };
}
// RFC-style double quotes, single-line cells. Reject broken quotes instead
// of shifting numbers into an adjacent column.
function fields(line: string, sep: string, loc: string) {
  const cells: string[] = [];
  let quoted = false,
    closed = false,
    cell = "";
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (quoted) {
      if (c !== '"') cell += c;
      else if (line[i + 1] === '"') {
        cell += '"';
        i++;
      } else {
        closed = true;
        quoted = false;
      }
    } else if (c === sep) {
      cells.push(cell.trim());
      cell = "";
      closed = false;
    } else if (c === '"' && !closed && !cell.trim()) {
      quoted = true;
      cell = "";
    } else if (c === '"' || (closed && c.trim()))
      throw Error(loc + " has an unexpected quote or text after it.");
    else cell += c;
  }
  if (quoted) throw Error(loc + " has an unclosed quote.");
  return [...cells, cell.trim()];
}
function parse(source: string, later: boolean) {
  const sheet = later ? "Later table" : "Earlier table",
    cols = later ? ["label", "prior", "current"] : ["label", "original"];
  if (source.length > 100000)
    throw Error(sheet + " is too large. Paste up to 100,000 characters.");
  const lines = source.replace(/^\ufeff/, "").split(/\r\n?|\n/);
  const sep = lines.find((s) => s.trim())?.includes("\t") ? "\t" : ",";
  const rows = new Map<string, SourceRow>();
  let first = true;
  for (const [i, s] of lines.entries()) {
    if (!s.trim()) continue;
    const where = sheet + ", line " + (i + 1),
      cells = fields(s, sep, where);
    if (cells.length !== cols.length)
      throw Error(
        where +
          " needs " +
          cols.length +
          " columns. Paste tabs or use CSV with quoted thousands separators.",
      );
    if (first && cells.every((s, j) => key(s) === cols[j])) {
      first = false;
      continue;
    }
    first = false;
    const label = cells[0],
      k = key(label);
    if (
      !label ||
      label.length > 110 ||
      /^[=+@-]|[<>\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/.test(label)
    )
      throw Error(where + " needs a plain text label of 1 to 110 characters.");
    if (rows.has(k))
      throw Error(
        where + " repeats a label. Include a unique business or segment name.",
      );
    rows.set(k, {
      label,
      values: cells
        .slice(1)
        .map((v, j) => readNumber(v, where + ", column " + (j + 2))),
    });
    if (rows.size > 250)
      throw Error(sheet + " exceeds 250 rows. Use a smaller selection.");
  }
  if (!rows.size)
    throw Error(sheet + " is empty. Include at least one data row.");
  return rows;
}
const abs = (v: bigint) => (v < 0n ? -v : v);
function basis(n: bigint, d: bigint) {
  const q = (abs(n) * 20000n + d) / (2n * d);
  return n < 0n ? -q : q;
}
export function percent(b: bigint | null, showSign = true) {
  if (b === null) return null;
  return (
    (b < 0n ? "−" : showSign && b > 0n ? "+" : "") +
    abs(b) / 100n +
    "." +
    String(abs(b) % 100n).padStart(2, "0") +
    "%"
  );
}
export function margins(index: number) {
  const { income, revenue } = msft.rows[index];
  const m = income.map((v, i) =>
    percent(basis(BigInt(v), BigInt(revenue[i])), false),
  );
  const delta = basis(
    BigInt(income[2]) * BigInt(revenue[1]) -
      BigInt(income[1]) * BigInt(revenue[2]),
    BigInt(revenue[2]) * BigInt(revenue[1]),
  );
  return { old: m[0], base: m[1], latest: m[2], change: delta };
}
export function compare(left: string, right: string): Result {
  const a = parse(left, false),
    b = parse(right, true);
  if (!Array.from(a.keys()).some((k) => b.has(k)))
    throw Error(
      "No labels match. Use the same names and units for corresponding rows.",
    );
  const keys = Array.from(new Set([...a.keys(), ...b.keys()]));
  const rows = keys.map((k) => {
    const older = a.get(k),
      newer = b.get(k),
      o = older?.values[0],
      p = newer?.values[0],
      c = newer?.values[1];
    const rates = [o, p].map((x) =>
      x && c && x.n > 0n ? basis(c.n - x.n, x.n) : null,
    );
    let state = "Missing row";
    if (o && p && c) {
      if (o.n === p.n) state = "Same figure";
      else if (2n * abs(o.n - p.n) < o.tick + p.tick)
        state = "Possible rounding";
      else if (o.n > 0n && p.n > 0n && (c.n - o.n) * (c.n - p.n) < 0n)
        state = "Direction flips";
      else state = "Revised";
    }
    return {
      label: (older || newer)!.label,
      cells: [o, p, c],
      rates,
      mixed: percent(rates[0]),
      revised: percent(rates[1]),
      state,
      move: o && p ? p.n - o.n : null,
    };
  });
  const i = keys.indexOf("total");
  if (i < 0) return { rows, total: "none", mismatches: [] };
  if (rows.length < 2 || rows.some((r) => r.state === "Missing row"))
    return { rows, total: "incomplete", mismatches: [] };
  const mismatches = ["original", "prior", "current"].filter(
    (_, j) =>
      rows.reduce((sum, r, n) => (n === i ? sum : sum + r.cells[j]!.n), 0n) !==
      rows[i].cells[j]!.n,
  );
  return {
    rows,
    total: mismatches.length ? "mismatch" : "balanced",
    mismatches,
  };
}
export function totalText(r: Result) {
  switch (r.total) {
    case "balanced":
      return "All three columns add up to their reported totals.";
    case "incomplete":
      return "Totals cannot be checked. Include all components in both tables.";
    case "mismatch":
      return (
        "The " +
        r.mismatches.join(" and ") +
        (r.mismatches.length === 1 ? " column does" : " columns do") +
        " not add up to the total. Check units, omitted rows and rounding."
      );
    case "none":
      return "No Total row supplied. Column sums were not checked.";
  }
}
export function report(r: Result, title: string) {
  // Render arbitrary user labels as indented literal text, never Markdown markup.
  return [
    "# " + title,
    "",
    new Date().toISOString().slice(0, 10) +
      " · Printed values · growth in percent",
    "",
    totalText(r),
    "",
    "    Row | Original | Prior in later report | Current | Mixed | Later basis | Result",
    ...r.rows.map(
      (v) =>
        "    " +
        [
          v.label,
          ...v.cells.map((x) => x?.text ?? "Missing"),
          v.mixed ?? "N/A",
          v.revised ?? "N/A",
          v.state,
        ].join(" | "),
    ),
    "",
    "Growth = 100 × (current ÷ baseline − 1). The mixed calculation uses the earlier filing. The later calculation uses the prior amount presented with the current amount. Missing or nonpositive bases have no percentage. Growth is rounded to two decimals. A possible rounding difference means that the intervals implied by displayed precision overlap. Matching labels alone cannot establish equivalent definitions or periods.",
    "",
  ].join("\n");
}
