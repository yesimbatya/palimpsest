import type { Finding } from "./Desk";

export const draftId = (f: Finding) => f.id + "-" + f.version;
export function selectAt(
  available: Finding[],
  selected: string,
  replay: boolean,
) {
  return (
    available.find((x) => x.id === selected) ??
    (replay && selected ? undefined : available[0])
  );
}

export function outcomes(f: Finding, threshold: number) {
  return [f.mixed, f.consistent].map((n) =>
    n == null ? null : -Number(n) >= threshold,
  );
}

// Shared linear scale. The text table is used when labels would collide.
export function axis(f: Finding) {
  if (!f.current || f.mixed == null || f.consistent == null) return null;
  const vals = [f.original, f.later, f.current].map((x) => Number(x.value));
  const max = Math.max(...vals),
    span = max - Math.min(...vals);
  if (!Number.isFinite(span) || span <= 0) return null;
  const pts = vals.map((v) => (100 * (max - v)) / span);
  return Math.abs(pts[1] - pts[0]) < 32 ? null : pts;
}

export function headline(f: Finding) {
  const rate = f.metric === "rate",
    title = f.issuer === "KSPI" ? "Kaspi’s" : "MercadoLibre’s";
  if (!f.current || f.mixed == null || f.consistent == null)
    return rate
      ? "Two take rates for one quarter"
      : "Two figures for one period";
  const a = Number(f.mixed),
    b = Number(f.consistent);
  if (a === b || a * b <= 0) return "What changed in the comparison?";
  const label = (n: number) => Math.abs(n) + (rate ? " bp" : "%");
  if (rate)
    return (
      "Did " +
      title +
      " take rate " +
      (a < 0 ? "fall " : "rise ") +
      label(a) +
      " or " +
      label(b) +
      "?"
    );
  return (
    "Did payment volume " +
    (a < 0 ? "fall " : "grow ") +
    label(a) +
    " or " +
    label(b) +
    "?"
  );
}

export function emphasized(quote: string, raw: string) {
  const i = quote.indexOf(raw);
  if (!raw || i < 0) return [quote, "", ""];
  return [quote.slice(0, i), raw, quote.slice(i + raw.length)];
}

export function labelPositions([a, b, c]: number[]) {
  // Keep wide charts horizontally aligned. On narrow spreads, put the label
  // furthest from the endpoint nearer the start, regardless of direction.
  return Math.abs(a - b) >= 50
    ? [0.48, 0.48]
    : Math.abs(a - c) > Math.abs(b - c)
      ? [0.33, 0.66]
      : [0.66, 0.33];
}
export function findDocs<
  T extends {
    issuer: string;
    title: string;
    id: string;
    available: string;
    locator: string;
  },
>(docs: T[], facts: Finding["evidence"], query: string) {
  const terms = query.toLowerCase().trim().split(/\s+/);
  const buckets = new Map<string, string[]>();
  for (const f of facts) {
    const group = buckets.get(f.source_id) ?? [];
    group.push(
      [f.period, f.raw, f.quote, f.scope, f.definition, f.locator].join(" "),
    );
    buckets.set(f.source_id, group);
  }
  return docs.filter((d) => {
    const company =
      d.issuer === "KSPI"
        ? "Kaspi.kz"
        : d.issuer === "MELI"
          ? "MercadoLibre"
          : "";
    const text = [
      d.title,
      d.issuer,
      d.id,
      company,
      d.locator,
      d.available,
      ...(buckets.get(d.id) || []),
    ]
      .join(" ")
      .toLowerCase();
    return terms.every((t) => text.includes(t));
  });
}
const keys: Record<string, string> = {
  K1: "731c739316b551760a295fd78a6f01c61dc1f07de343032a27c7a62119d09cd7",
  K2: "b7bbc7e5510e481d1d89e6e5ff6ab42bf431bb748fd26ac781a10b71ebf85554",
  K3: "56e8a584a6a119f257b7ec0f1b8796aae0a8946b3201e57c115a977343394dd1",
  K4: "f1bdc4692454bcafc597717a75967a0ea17c4b9825ab4484843a76313bba4ed8",
};
export function hasAnnex(f: Finding) {
  return (
    f.issuer === "KSPI" &&
    f.period === "2025Q3" &&
    f.original.sha256 === keys.K1 &&
    f.later.sha256 === keys.K3 &&
    f.current?.sha256 === keys.K3 &&
    f.consistent === "-2" &&
    f.revision === "-6" &&
    f.bridge.length === 2 &&
    f.bridge[0].estimate === "126.44" &&
    f.bridge[1].estimate === "126.69" &&
    Object.entries(keys).every(([id, sha]) =>
      f.evidence.some((x) => x.source_id === id && x.sha256 === sha),
    )
  );
}
export function feeState(f: Finding) {
  if (f.bridge.length !== 2) return "incomplete";
  const [a, b] = f.bridge;
  return Number(a.low) <= Number(b.high) && Number(b.low) <= Number(a.high)
    ? "overlap"
    : "apart";
}
