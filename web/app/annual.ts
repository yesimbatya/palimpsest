import checks from "../checks.json";
import input from "../annual.json";
import study from "../../data/jnj.json";
import { scan, filing, labels, type ScanRow, type ScanResult } from "./scan";
export { study };
type Item = [
  string,
  string,
  string,
  [string, string][],
  [string, string][],
  [string, string, [number, number, string][]][],
];
export function unpackPanel() {
  return (input as unknown as Item[]).map(
    ([ticker, cik, entityName, forms, dates, metrics]) => {
      const gaap: Record<string, { units: Record<string, unknown> }> = {};
      for (const [concept, unit, points] of metrics) {
        (gaap[concept] ??= { units: {} }).units[unit] = points.map(
          ([f, p, val]) => {
            const [accn, filed] = forms[f],
              [start, end] = dates[p];
            return { start, end, accn, filed, form: "10-K", val };
          },
        );
      }
      return { ticker, cik, entityName, facts: { "us-gaap": gaap } };
    },
  );
}
export const panel = unpackPanel().map((item) => scan(item, item.ticker));
export type Mode = "all" | "usd" | "shares";
export function eligible(r: ScanRow, mode: Mode) {
  return (
    mode === "all" || (mode === "usd" ? r.unit === "USD" : r.unit !== "USD")
  );
}
export function inspect(r: ScanRow, custom: boolean) {
  return (
    !custom &&
    r.ticker === study.ticker &&
    r.concept === study.concept &&
    r.accn === study.sources[0].accn &&
    r.next_accn === study.sources[1].accn &&
    r.original === String(study.sales.original * 1000000) &&
    r.prior === String(study.sales.prior * 1000000) &&
    r.current === String(study.sales.current * 1000000)
  );
}
export const priority = (r: ScanRow) =>
  (r.reversal ? 1000 : r.changed ? 100 : 0) +
  (/Revenue|Sales/.test(r.concept) && r.concept !== "CostOfRevenue"
    ? 20
    : r.unit === "USD"
      ? 10
      : 0);
export function groupRows(data: ScanResult[], mode: Mode) {
  return data.map((d) => {
    const years: Record<string, ScanRow[]> = {};
    for (const r of d.rows
      .filter((row) => eligible(row, mode))
      .sort((a, b) => priority(b) - priority(a)))
      (years[r.next_filed.slice(0, 4)] ??= []).push(r);
    return { ...d, years };
  });
}
export const dateLabel = (iso: string) =>
  new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeZone: "UTC",
  }).format(new Date(iso));
export function bridge(q: boolean, adjust: boolean, exclude: boolean) {
  const m = q ? study.quarter.medicine : study.medicine;
  const i = q ? 0 : 1,
    j = q ? 1 : 0;
  const op = study.opsTenths;
  const diff = (k: keyof typeof op) =>
    adjust ? m[k][i] * op[k][j] : 1000 * (m[k][i + 1] - m[k][i]);
  const total = diff("total"),
    darzalex = diff("darzalex"),
    caplyta = 1000 * (m.caplyta[i + 1] - m.caplyta[i]),
    tremfya = diff("tremfya");
  const net = total - darzalex - caplyta - (exclude ? tremfya : 0);
  const round = (v: number) =>
    Math.sign(v) * Math.floor((Math.abs(v) + 500) / 1000);
  return {
    total: round(total),
    darzalex: round(darzalex),
    caplyta: round(caplyta),
    tremfya: round(tremfya),
    residual: round(net),
    share: ((net / total) * 100).toFixed(1),
    formula: adjust
      ? m.total[i].toLocaleString("en-US") +
        " × " +
        (op.total[j] / 10).toFixed(1) +
        "% − " +
        m.darzalex[i].toLocaleString("en-US") +
        " × " +
        (op.darzalex[j] / 10).toFixed(1) +
        "% − " +
        round(caplyta) +
        (exclude
          ? " − " +
            m.tremfya[i].toLocaleString("en-US") +
            " × " +
            (op.tremfya[j] / 10).toFixed(1) +
            "%"
          : "")
      : [
          round(total),
          round(darzalex),
          round(caplyta),
          ...(exclude ? [round(tremfya)] : []),
        ]
          .map((v) => v.toLocaleString("en-US"))
          .join(" − "),
  };
}
export function writeNote(r: ScanRow, custom: boolean) {
  const isCase = inspect(r, custom);
  const lines = [
    "# " + r.ticker + " · " + labels[r.concept],
    custom
      ? "User-supplied Companyfacts file. Identity and source content have not been authenticated."
      : "SEC Companyfacts panel · filings through 30 June 2026.",
    "CIK " + r.cik + " · us-gaap:" + r.concept + " · " + r.unit,
    "Historical period " +
      r.start +
      " to " +
      r.end +
      "  \nFollowing period " +
      r.next_start +
      " to " +
      r.next_end,
    "| Version | Amount | Growth |",
    "|---|---:|---:|",
    "| Original | " + r.original + " | " + (r.mixed || "Unavailable") + " |",
    "| Later comparative | " +
      r.prior +
      " | " +
      (r.revised || "Unavailable") +
      " |",
    "| New amount | " + r.current + " | |",
    "Growth = 100 × (new amount / historical amount − 1). Percentages require a positive base.",
    r.changed
      ? "The historical amount changed. Check reporting scope, unit changes and rounding in the original statements."
      : "Historical amounts match. Wording and scope still need review.",
    "## Filing indexes",
    "[Filed " +
      r.filed +
      "](" +
      filing(r.cik, r.accn) +
      ")  \n[Filed " +
      r.next_filed +
      "](" +
      filing(r.cik, r.next_accn) +
      ")",
  ];
  if (isCase)
    lines.push(
      "## Research follow-up · separate from the automatic comparison",
      "J&J removed $14,953m of FY 2022 Consumer Health sales from continuing operations after the Kenvue separation. That reconciles the two figures. The next question concerns Innovative Medicine alone.",
      study.question,
      "After excluding growth from DARZALEX and CAPLYTA, FY 2025 growth was $56m, or an estimated −$248m excluding currency translation. Q1 2026 showed $556m and about $180m respectively. Removing TREMFYA as well makes both periods negative. CAPLYTA entered the accounts on 2 April 2025.",
      "Reported amounts use year-over-year differences. Currency-adjusted estimates use the issuer’s rounded operating growth rates on the prior period amounts. " +
        study.limit,
      "I would revisit the concentration risk if the remaining products accounted for most of a full year’s increase and still grew without TREMFYA and currency effects.",
      ...[...study.sources, study.quarter.source].map(
        (s) => "[" + s.year + " · " + s.locator + "](" + s.url + ")",
      ),
    );
  return lines
    .map(
      (s, i) => s + (i === 4 || i === 5 || i === 6 || i === 7 ? "\n" : "\n\n"),
    )
    .join("");
}

const internal = new WeakSet(panel.flatMap((s) => s.rows));
export function sources(r: ScanRow, custom: boolean) {
  const entry =
    custom || !internal.has(r)
      ? null
      : (checks.pairs as Record<string, Record<string, number[]>>)[
          r.accn + "|" + r.next_accn
        ]?.[checks.concepts.indexOf(r.concept)];
  const checked = !!entry;
  const urls = entry
    ? entry.map((i) => checks.urls[i])
    : [filing(r.cik, r.accn), filing(r.cik, r.next_accn)];
  return {
    checked,
    original: urls[0],
    later: urls[1],
    additional: urls[2] && urls[2] !== urls[1] ? urls[2] : null,
  };
}
