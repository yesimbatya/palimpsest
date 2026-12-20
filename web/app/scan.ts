// One issuer, one tag, one unit and one period. No company-specific rules.
export const labels: Record<string, string> = {
  Revenues: "Revenue",
  RevenueFromContractWithCustomerExcludingAssessedTax: "Contract revenue",
  SalesRevenueNet: "Net sales",
  NetIncomeLoss: "Net income",
  OperatingIncomeLoss: "Operating income",
  IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest:
    "Pretax income",
  GrossProfit: "Gross profit",
  EarningsPerShareDiluted: "Diluted EPS",
  EarningsPerShareBasic: "Basic EPS",
  WeightedAverageNumberOfDilutedSharesOutstanding: "Diluted share count",
  ResearchAndDevelopmentExpense: "R&D expense",
  CostOfRevenue: "Cost of revenue",
};
export type ScanRow = {
  cik: string;
  ticker: string;
  concept: string;
  unit: string;
  start: string;
  end: string;
  next_start: string;
  next_end: string;
  accn: string;
  filed: string;
  next_accn: string;
  next_filed: string;
  original: string;
  prior: string;
  current: string;
  mixed: string | null;
  revised: string | null;
  changed: boolean;
  reversal: boolean;
};
export type ScanResult = {
  cik: string;
  ticker: string;
  entityName: string;
  rows: ScanRow[];
  filings: number;
  skipped: number;
  conflicts: number;
  ignored: number;
};
const accession = /^\d{10}-\d\d-\d{6}$/;
const issuer = /^\d{1,10}$/;
const DAY = 86400000;
const LIMIT = 25 * 1024 * 1024;
function record(x: unknown): x is Record<string, unknown> {
  return typeof x === "object" && x !== null && !Array.isArray(x);
}
function date(x: unknown): x is string {
  if (typeof x !== "string" || !/^\d{4}-\d\d-\d\d$/.test(x)) return false;
  const d = new Date(x);
  return Number.isFinite(d.getTime()) && d.toISOString().slice(0, 10) === x;
}
function days(a: string, b: string) {
  return (Date.parse(b) - Date.parse(a)) / DAY;
}
function annual(n: number) {
  return n >= 350 && n <= 380;
}
export function filing(cik: string, accn: string) {
  if (!issuer.test(cik) || Number(cik) === 0 || !accession.test(accn))
    throw Error("Invalid filing identifier");
  return (
    "https://www.sec.gov/Archives/edgar/data/" +
    Number(cik) +
    "/" +
    accn.replaceAll("-", "") +
    "/" +
    accn +
    "-index.htm"
  );
}
// Bound the exponent before expanding, normalize signed zero and insignificant zeros.
function decimal(x: unknown) {
  if (typeof x !== "number" && typeof x !== "string") return null;
  const t = String(x);
  const match =
    t.length <= 60 && /^(-?)(\d+)(?:\.(\d+))?(?:[eE]([+-]?\d{1,2}))?$/.exec(t);
  if (!match) return null;
  const [, sign, whole, frac = "", exp = "0"] = match;
  const pos = whole.length + Number(exp),
    digits = whole + frac;
  if (Math.abs(pos) > 36 || digits.length - pos > 18) return null;
  const left = (pos < 1 ? "0" : digits.slice(0, pos).padEnd(pos, "0")).replace(
    /^0+(?=\d)/,
    "",
  );
  const right = (
    pos < 0 ? "0".repeat(-pos) + digits : digits.slice(pos)
  ).replace(/0+$/, "");
  return left === "0" && !right
    ? "0"
    : sign + left + (right ? "." + right : "");
}
function scaled(x: string) {
  const [a, b = ""] = x.split(".");
  return BigInt(a + b.padEnd(18, "0"));
}
export function rate(base: string, now: string) {
  const b = scaled(base);
  if (b <= 0n) return null;
  const delta = scaled(now) - b;
  const value = ((delta < 0n ? -delta : delta) * 20000n + b) / (b * 2n);
  const s = value === 0n ? "" : delta < 0n ? "−" : "+";
  return (
    s + String(value / 100n) + "." + String(value % 100n).padStart(2, "0") + "%"
  );
}
// ES2026 parse context exposes the original number token. A legacy runtime must
// decline raw numeric values if it cannot guarantee an exact decimal conversion.
export function parseCompany(text: string): unknown {
  if (text.length > LIMIT || new TextEncoder().encode(text).byteLength > LIMIT)
    throw Error("Choose a Companyfacts file up to 25 MiB.");
  let result: unknown;
  let legacy = false;
  try {
    result = JSON.parse(
      text.replace(/^\uFEFF/, ""),
      (key: string, value: unknown, context?: { source?: string }) => {
        if (typeof value === "number" && (key === "val" || key === "cik")) {
          if (!context?.source) legacy = true;
          return context?.source;
        }
        return value;
      },
    );
  } catch {
    throw Error(
      "Cannot read this JSON. Choose an original SEC Companyfacts file.",
    );
  }
  if (legacy)
    throw Error(
      "Reading exact SEC numbers requires an up-to-date browser or Node 24.",
    );
  return result;
}
type Point = { start: string; end: string; key: string; value: string };
type Annual = {
  accn: string;
  filed: string;
  end: string;
  points: Point[];
  invalid: boolean;
};
function unique(points: Point[], end: string) {
  const values = new Map<string, Point | null>();
  for (const p of points) {
    if (p.end !== end) continue;
    const old = values.get(p.key);
    if (old === undefined) values.set(p.key, p);
    else if (!old || old.start !== p.start || old.value !== p.value)
      values.set(p.key, null);
  }
  return values;
}
export function scan(input: unknown, ticker?: string): ScanResult {
  if (
    !record(input) ||
    !issuer.test(String(input.cik)) ||
    !["string", "number"].includes(typeof input.cik) ||
    !Number(input.cik) ||
    typeof input.entityName !== "string" ||
    !input.entityName.trim() ||
    !record(input.facts) ||
    !record(input.facts["us-gaap"])
  )
    throw Error(
      "Choose a single SEC Companyfacts JSON with a CIK and US GAAP facts.",
    );
  const cik = String(input.cik).padStart(10, "0");
  ticker = ticker || "CIK" + cik;
  const entityName = input.entityName
    .replace(/[\u0000-\u001F\u007f\u202a-\u202e\u2066-\u2069]/g, " ")
    .trim()
    .slice(0, 130);
  const result: ScanResult = {
    ticker,
    cik,
    entityName,
    rows: [],
    filings: 0,
    skipped: 0,
    conflicts: 0,
    ignored: 0,
  };
  const forms = new Map<string, Annual>();
  const gaap = input.facts["us-gaap"];
  for (const concept of Object.keys(labels)) {
    const metric = gaap[concept];
    if (!record(metric) || !record(metric.units)) continue;
    for (const [unit, points] of Object.entries(metric.units)) {
      if (!Array.isArray(points)) continue;
      const required = concept.startsWith("EarningsPerShare")
        ? "USD/shares"
        : concept.startsWith("WeightedAverage")
          ? "shares"
          : "USD";
      if (unit !== required) {
        result.ignored += points.length;
        continue;
      }
      const key = concept + "|" + unit;
      for (const raw of points) {
        if (
          !record(raw) ||
          raw.form !== "10-K" ||
          !date(raw.start) ||
          !date(raw.end) ||
          !date(raw.filed) ||
          raw.filed < raw.end ||
          typeof raw.accn !== "string" ||
          !accession.test(raw.accn) ||
          !annual(days(raw.start, raw.end) + 1)
        ) {
          result.ignored++;
          continue;
        }
        const { accn, filed, start, end } = raw;
        let f = forms.get(accn);
        if (!f) {
          f = { accn, filed, end, points: [], invalid: false };
          forms.set(accn, f);
        }
        if (f.filed !== filed) f.invalid = true;
        if (end > f.end) f.end = end;
        const value = decimal(raw.val);
        if (value === null) {
          result.ignored++;
          f.invalid = true;
          continue;
        }
        f.points.push({ start, end, key, value });
      }
    }
  }
  if (!forms.size)
    throw Error(
      "No supported US GAAP annual 10-K observations in these 12 metrics. Coverage is incomplete.",
    );
  const byEnd = new Map<string, Annual | null>();
  for (const f of forms.values()) {
    if (f.invalid || byEnd.has(f.end)) {
      byEnd.set(f.end, null);
      result.conflicts++;
    } else byEnd.set(f.end, f);
  }
  const sorted = [...byEnd.keys()].sort().map((end) => byEnd.get(end));
  result.filings = sorted.filter(Boolean).length;
  for (let i = 1; i < sorted.length; i++) {
    const first = sorted[i - 1],
      second = sorted[i];
    if (
      !first ||
      !second ||
      !annual(days(first.end, second.end)) ||
      second.filed <= first.filed
    ) {
      result.skipped++;
      continue;
    }
    const original = unique(first.points, first.end);
    const prior = unique(second.points, first.end);
    const now = unique(second.points, second.end);
    for (const key of new Set([
      ...original.keys(),
      ...prior.keys(),
      ...now.keys(),
    ])) {
      const a = original.get(key),
        b = prior.get(key),
        c = now.get(key);
      if (a === null || b === null || c === null) {
        result.conflicts++;
        continue;
      }
      if (!a || !b || !c || a.start !== b.start || days(a.end, c.start) !== 1) {
        result.skipped++;
        continue;
      }
      const [concept, unit] = key.split("|");
      const x = scaled(a.value),
        y = scaled(b.value),
        z = scaled(c.value);
      result.rows.push({
        cik,
        ticker,
        concept,
        unit,
        start: a.start,
        end: a.end,
        next_start: c.start,
        next_end: c.end,
        accn: first.accn,
        filed: first.filed,
        next_accn: second.accn,
        next_filed: second.filed,
        original: a.value,
        prior: b.value,
        current: c.value,
        mixed: rate(a.value, c.value),
        revised: rate(b.value, c.value),
        changed: x !== y,
        reversal: x > 0n && y > 0n && ((x < z && y > z) || (y < z && x > z)),
      });
    }
  }
  result.rows.sort(
    (a, b) =>
      b.next_end.localeCompare(a.next_end) ||
      a.concept.localeCompare(b.concept),
  );
  return result;
}
