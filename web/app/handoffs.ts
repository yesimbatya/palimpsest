// A reading queue only. Never pass these pairs into the numerical scanner.
import { filing, labels } from "./scan";

export type Handoff = {
  start: string;
  end: string;
  next_end: string;
  from: string;
  to: string;
  accn: string;
  next_accn: string;
  next_filed: string;
};
type Mark = { tag: string; start: string; end: string };
type Annual = {
  accn: string;
  filed: string;
  end: string;
  invalid: boolean;
  marks: Mark[];
};
const revenue = new Set([
  "SalesRevenueNet",
  "Revenues",
  "RevenueFromContractWithCustomerExcludingAssessedTax",
]);
function record(v: unknown): v is Record<string, unknown> {
  return !!v && typeof v === "object" && !Array.isArray(v);
}
function date(v: unknown): v is string {
  return typeof v === "string" && /^\d{4}-\d\d-\d\d$/.test(v) &&
    Number.isFinite(Date.parse(v)) && new Date(v).toISOString().slice(0, 10) === v;
}
const days = (a: string, b: string) => (Date.parse(b) - Date.parse(a)) / 86400000;
const year = (n: number) => n >= 350 && n <= 380;

export function handoffs(input: unknown): Handoff[] {
  if (!record(input) || typeof input.entityName !== "string" || !input.entityName.trim() ||
      !record(input.facts) || !record(input.facts["us-gaap"]) ||
      (typeof input.cik !== "number" && typeof input.cik !== "string")) return [];
  const forms = new Map<string, Annual>();
  // Use all supported annual facts for the calendar. A sole older comparison
  // may otherwise be mistaken for a filing's current year.
  for (const tag of Object.keys(labels)) {
    const metric = input.facts["us-gaap"][tag];
    if (metric === undefined) continue;
    if (!record(metric) || !record(metric.units)) return [];
    const unit = tag.startsWith("EarningsPerShare") ? "USD/shares" :
      tag.startsWith("WeightedAverage") ? "shares" : "USD";
    const facts = metric.units[unit];
    if (facts === undefined) continue;
    if (!Array.isArray(facts)) return [];
    for (const point of facts) {
      if (!record(point) || point.form !== "10-K") continue;
      const { start, end, accn, filed, val } = point;
      if (!date(start) || !date(end) || !date(filed) || filed < end ||
          typeof accn !== "string") return [];
      if (!year(days(start, end) + 1)) continue;
      let form = forms.get(accn);
      if (!form) {
        try { filing(String(input.cik), accn); } catch { return []; }
        form = { accn, filed, end, invalid: false, marks: [] };
        forms.set(accn, form);
      }
      if (filed !== form.filed) form.invalid = true;
      if (end > form.end) form.end = end;
      if (!revenue.has(tag)) continue;
      // Decline ambiguous or irregular tokens. No value is carried forward.
      if ((typeof val !== "string" && typeof val !== "number") ||
          !/^-?\d{1,36}(?:\.\d{1,18})?$/.test(String(val))) form.invalid = true;
      form.marks.push({ tag, start, end });
    }
  }
  const years = new Map<string, Annual | null>();
  for (const f of forms.values()) {
    years.set(f.end, f.invalid || years.has(f.end) ? null : f);
  }
  const sorted = [...years.keys()].sort().map((k) => years.get(k));
  const hints: Handoff[] = [];
  for (let i = 1; i < sorted.length; ++i) {
    const a = sorted[i - 1], b = sorted[i];
    if (!a || !b || !year(days(a.end, b.end)) || b.filed <= a.filed) continue;
    const earlier = a.marks.filter((x) => x.end === a.end);
    const comparator = b.marks.filter((x) => x.end === a.end);
    const current = b.marks.filter((x) => x.end === b.end);
    if (earlier.length !== 1 || comparator.length !== 1 || current.length !== 1) continue;
    const [old] = earlier, [prior] = comparator, [now] = current;
    if (old.start !== prior.start || days(old.end, now.start) !== 1 ||
        old.tag === prior.tag || prior.tag !== now.tag) continue;
    hints.push({
      start: old.start, end: old.end, next_end: now.end,
      from: old.tag, to: prior.tag, accn: a.accn, next_accn: b.accn, next_filed: b.filed,
    });
  }
  return hints.reverse();
}
