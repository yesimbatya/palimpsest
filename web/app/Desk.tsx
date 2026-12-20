"use client";
import FilingScan from "./FilingScan";
import Workbench from "./Workbench";
import { Annex, annexText } from "./Annex";
import React, { useState, useEffect, useRef } from "react";
import {
  Grid3X3,
  Table2,
  ArrowUpRight,
  ChevronRight,
  ChevronLeft,
  Check,
  Download,
  BookOpen,
  Files,
  ArrowRight,
  History,
  Bell,
  BellRing,
  CircleCheck,
  CircleDashed,
  MessageSquareText,
  RefreshCw,
  Menu,
  NotebookPen,
  X,
  Minus,
  Plus,
  ChevronDown,
  ScanText,
  Compass,
  LockKeyhole,
} from "lucide-react";
import {
  labelPositions,
  findDocs,
  feeState,
  hasAnnex,
  axis,
  outcomes,
  selectAt,
  emphasized,
  headline,
  draftId,
} from "./decisions";
type Fact = {
  family: string;
  id: string;
  source_id: string;
  issuer: string;
  title: string;
  period: string;
  metric: string;
  raw: string;
  value: string;
  unit: string;
  locator: string;
  quote: string;
  available: string;
  definition?: string;
  method: string;
  url: string;
  sha256: string;
  scope: string;
  precision: string;
};
type Review = {
  id: string;
  thesis: string;
  reason: string;
  disposition: string;
  created_at: string;
};
type Analysis = {
  status: string;
  mode: string;
  model?: string;
  hypothesis?: string;
  question?: string;
  citations?: string[];
  reason?: string;
  generated_at?: string;
};
export type Finding = {
  id: string;
  version: string;
  issuer: string;
  metric: string;
  period: string;
  cause: string;
  original: Fact;
  later: Fact;
  current?: Fact;
  revision: string;
  mixed: string | null;
  consistent: string | null;
  unit: string;
  evidence: Fact[];
  bridge: { volume: Fact; estimate: string; low: string; high: string }[];
  question: string;
  takeaway: string;
  review?: Review;
  reopened: boolean;
  markdown?: string;
  analysis?: Analysis;
};
type Doc = {
  id: string;
  issuer: string;
  available: string;
  url: string;
  title: string;
  sha256: string;
  locator: string;
};
type Snapshot = {
  findings: Finding[];
  cutoff: string;
  coverage: {
    documents: number;
    observations: number;
    issues: { id: string; reason: string }[];
    refresh?: Record<string, { last_success?: string; last_attempt?: string }>;
  };
  documents: Doc[];
  observations: Fact[];
  can_refresh?: boolean;
  can_ask?: boolean;
};
type Panel =
  | "Evidence"
  | "Sources"
  | "Review"
  | "Investigation"
  | "Method"
  | "Cases"
  | "";
const name = (v: string) =>
  v === "KSPI" ? "Kaspi.kz" : v === "MELI" ? "MercadoLibre" : v;
const period = (v: string) => v.slice(4) + " " + v.slice(0, 4);
const metric = (v: string) =>
  v === "rate" ? "Payments take rate" : "Total payment volume";
const format = (f: Fact) =>
  f.unit === "bp"
    ? (Number(f.value) / 100).toFixed(2) + "%"
    : (f.unit === "USD m" ? "$" : "₸") +
      (Number(f.value) / 1000).toLocaleString("en-US", {
        maximumFractionDigits: 3,
      }) +
      "bn";
const date = (s: string) =>
  new Date(s).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
const timestamp = (s: string) =>
  date(s) + " · " + new Date(s).toISOString().slice(11, 19) + " UTC";
const signed = (s: string | null, u: string) =>
  s === null
    ? "N/A"
    : (Number(s) > 0 ? "+" : "") +
      s.replace("-", "−") +
      (u === "bp" ? " bp" : "%");
const ref = (d: Fact) => d.source_id + " · " + d.title;
async function request(url: string, body?: unknown) {
  const result = await fetch(
    "/v1/" + url,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Palimpsest": "1" },
          body: JSON.stringify(body),
        }
      : { cache: "no-store" },
  );
  if (!result.ok)
    throw Error(
      result.status === 409
        ? "This case changed. Reload before saving."
        : "Request failed. Check the local service.",
    );
  return result.json();
}
function save(text: string, title: string) {
  const a = document.createElement("a");
  a.download = title + ".md";
  a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown" }));
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
function Mark({ issuer }: { issuer: string }) {
  return (
    <span aria-hidden className={"mark " + issuer}>
      {issuer === "KSPI" ? "K" : "M"}
    </span>
  );
}
function CaseList({
  s,
  active,
  choose,
  filter,
  setFilter,
  reviewed,
  watch,
}: {
  s: Snapshot;
  active: string;
  choose: (id: string) => void;
  filter: string;
  setFilter: (s: string) => void;
  reviewed: Record<string, Review>;
  watch: string[];
}) {
  const list = s.findings.filter(
    (x) => filter === "All" || x.issuer === filter,
  );
  return (
    <>
      <div className="flex spread sideTitle">
        <h2>
          Findings <span>{list.length}</span>
        </h2>
      </div>
      <div className="segments" aria-label="Company filter">
        {["All", "KSPI", "MELI"].map((x) => (
          <button
            key={x}
            disabled={x !== "All" && !watch.includes(x)}
            onClick={() => setFilter(x)}
            aria-pressed={x === filter}
          >
            {x}
          </button>
        ))}
      </div>
      {Array.from(new Set(list.map((x) => x.issuer))).map((issuer) => (
        <section className="group" key={issuer}>
          <div className="issuer">
            <Mark issuer={issuer} />
            <div>
              <b>{name(issuer)}</b>
              <span>{issuer}</span>
            </div>
          </div>
          {list
            .filter((x) => x.issuer === issuer)
            .map((f) => {
              const done = reviewed[f.id] || (f.review && !f.reopened);
              const state = done
                ? "Reviewed"
                : f.reopened
                  ? "Reopened"
                  : f.cause === "unresolved"
                    ? "Unresolved"
                    : "Explained";
              const delta =
                f.metric === "rate"
                  ? signed(f.revision, "bp")
                  : (Number(f.revision) < 0 ? "−" : "+") +
                    format({
                      ...f.later,
                      value: String(Math.abs(Number(f.revision))),
                    });
              return (
                <button
                  key={f.id}
                  className="item"
                  aria-current={active === f.id ? "true" : undefined}
                  aria-label={[
                    name(issuer) + " " + f.period + " · " + period(f.period),
                    metric(f.metric),
                    format(f.original) + " to " + format(f.later),
                    state,
                  ].join(", ")}
                  onClick={() => choose(f.id)}
                >
                  <span className="flex spread">
                    <b>{period(f.period)}</b>
                    <span
                      className={
                        "state " +
                        (done
                          ? "done"
                          : state === "Explained"
                            ? "known"
                            : "open")
                      }
                    >
                      {done ? (
                        <Check />
                      ) : state === "Explained" ? (
                        <CircleCheck />
                      ) : (
                        <CircleDashed />
                      )}{" "}
                      {state}
                    </span>
                  </span>
                  <span className="itemTitle">
                    {f.metric === "rate" ? "Rate revision" : "Volume revision"}
                  </span>
                  <span className="rowdelta">{delta}</span>
                </button>
              );
            })}
        </section>
      ))}
      {!list.length && <p className="sub">No findings for this selection.</p>}
    </>
  );
}

type Inspect = (fact?: Fact) => void;

function Compare({
  f,
  inspect,
  threshold,
  showFormula,
  change,
}: {
  f: Finding;
  inspect: Inspect;
  threshold: number;
  showFormula: (index: number) => void;
  change: (v: number) => void;
}) {
  const points = axis(f);
  const [a, b, c] = points || [0, 100, 50];
  const rate = f.unit === "bp";
  const alert = outcomes(f, threshold);
  const rows = [f.original, f.later];
  const pct = (n: number) => n + "%";
  const result = (i: number) =>
    signed(i === 0 ? f.mixed : f.consistent, f.unit);
  const refButton = (fact: Fact, i: number) => (
    <button
      type="button"
      className={"fact fact" + i}
      onClick={() => inspect(fact)}
      aria-label={
        "Inspect " +
        format(fact) +
        " in " +
        fact.title +
        " · " +
        (i === 0
          ? "Original filing"
          : i === 1
            ? "Revised baseline"
            : rate
              ? "Current rate"
              : "Current volume")
      }
      title={"See " + fact.source_id + " · " + fact.title}
    >
      <span>
        {i === 0
          ? "Original filing"
          : i === 1
            ? "Revised baseline"
            : rate
              ? "Current rate"
              : "Current volume"}
      </span>
      <strong>
        {format(fact)}
        <ArrowUpRight />
      </strong>
    </button>
  );
  return (
    <section
      className={"compare " + (rate ? "rates" : "amounts")}
      aria-label="Year-over-year comparison"
    >
      <div className="charthead flex spread">
        <h2>{metric(f.metric)}</h2>
        <button
          className="link"
          aria-label="Evidence"
          onClick={() => inspect()}
        >
          <ScanText /> Evidence <ChevronRight />
        </button>
      </div>
      {points && f.current ? (
        <div className="plot">
          <div className="periods">
            <span>{period(f.period)}</span>
            <span>{period(f.current.period)}</span>
          </div>
          <div className={"graph" + (Math.abs(a - b) < 50 ? " dense" : "")}>
            <div className="lines">
              <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden>
                <defs>
                  <linearGradient id="spread" x1="0" x2="0" y1="0" y2="1">
                    <stop offset="0%" stopColor="#e5a05a" stopOpacity=".09" />
                    <stop offset="100%" stopColor="#436cd9" stopOpacity=".08" />
                  </linearGradient>
                  <pattern
                    id="hatch"
                    width="9"
                    height="9"
                    patternUnits="userSpaceOnUse"
                  >
                    <path
                      d="M-2,2 L2,-2 M0,9 L9,0 M7,11 L11,7"
                      stroke="#94a7c6"
                      strokeOpacity=".20"
                      strokeWidth=".28"
                    />
                  </pattern>
                </defs>
                {[0, 25, 50, 75, 100].map((y) => (
                  <path key={y} d={"M0 " + y + " H100"} className="guide" />
                ))}
                <polygon
                  points={"0," + a + " 0," + b + " 100," + c}
                  fill="url(#spread)"
                />
                <polygon
                  points={"0," + a + " 0," + b + " 100," + c}
                  fill="url(#hatch)"
                />
                <path className="track amber" d={"M0 " + a + " L100 " + c} />
                <path className="track blue" d={"M0 " + b + " L100 " + c} />
              </svg>
              {[a, b].map((y, i) => {
                const x = labelPositions(points)[i];
                return (
                  <React.Fragment key={i}>
                    <i className={"point p" + i} style={{ top: pct(y) }} />
                    <button
                      type="button"
                      title={
                        i === 0
                          ? "Mixed basis · See calculation"
                          : "Issuer basis · See calculation"
                      }
                      aria-label={
                        "Show " +
                        (i === 0 ? "mixed" : "issuer") +
                        " calculation for " +
                        result(i)
                      }
                      onClick={() => showFormula(i)}
                      className={"move m" + i}
                      style={{ top: pct(y + (c - y) * x), left: pct(100 * x) }}
                    >
                      <span>{i === 0 ? "Mixed" : "Revised"}</span>
                      {result(i)}
                    </button>
                  </React.Fragment>
                );
              })}
              <i className="point end" style={{ top: pct(c) }} />
            </div>
            {rows.map((item, i) => (
              <div
                className="start"
                key={i}
                style={{ top: pct(i === 0 ? a : b) }}
              >
                {refButton(item, i)}
              </div>
            ))}
            <div className="finish" style={{ top: pct(c) }}>
              {refButton(f.current, 2)}
            </div>
          </div>
        </div>
      ) : (
        <div className="fallback">
          {rows.map((r, i) => (
            <div className="row" key={i}>
              {refButton(r, i)}
              <b>{result(i)}</b>
            </div>
          ))}
          {f.current ? (
            refButton(f.current, 2)
          ) : (
            <p>No comparable next period.</p>
          )}
        </div>
      )}
      {rate && f.current && f.consistent != null && f.mixed != null ? (
        <div className="rule">
          <div className="flex controls">
            <Bell size={16} />
            <span>Alert on a drop of</span>
            <div className="step">
              <button
                aria-label="Lower threshold"
                disabled={threshold === 1}
                onClick={() => change(threshold - 1)}
              >
                <Minus />
              </button>
              <b>{threshold} bp</b>
              <button
                aria-label="Raise threshold"
                disabled={threshold === 50}
                onClick={() => change(threshold + 1)}
              >
                <Plus />
              </button>
            </div>
          </div>
          <div
            role="status"
            aria-live="polite"
            aria-atomic="true"
            className="outcomes"
          >
            <span className="a11yOnly">
              Alert on a drop of {threshold} basis points.
            </span>
            {alert.map((hit, i) => (
              <span key={i}>
                {i ? "Revised" : "Original"}{" "}
                <b className={hit ? "fired" : "clear"}>
                  {hit ? <BellRing /> : <Check />}
                  {hit ? "Triggered" : "Clear"}
                </b>
              </span>
            ))}
          </div>
        </div>
      ) : (
        <div className="rule basis">
          <span>
            {!f.current
              ? "No comparable next period"
              : rate
                ? "Change on the issuer’s basis"
                : "Growth on the issuer’s basis"}
          </span>
          <b>{result(1)}</b>
        </div>
      )}
    </section>
  );
}

function Note({
  f,
  inspect,
  review,
  edit,
  historical,
  calc,
}: {
  f: Finding;
  inspect: Inspect;
  review?: Review;
  edit: () => void;
  historical: boolean;
  calc: () => void;
}) {
  const rate = f.metric === "rate",
    hasBoth = f.bridge.length === 2,
    supplemental = hasAnnex(f) && !historical,
    overlap = feeState(f) === "overlap",
    known = f.cause === "issuer_confirmed";
  const span = f.bridge.map((v) => Number(v.estimate));
  const low = Math.min(...f.bridge.map((v) => Number(v.low))),
    high = Math.max(...f.bridge.map((v) => Number(v.high)));
  const pos = (x: number) => ((x - low) / (high - low)) * 100 + "%";
  const amount = format({
    ...f.later,
    value: String(Math.abs(Number(f.revision))),
  });
  const hasScope = f.evidence.some((x) => x.scope?.includes("Hepsiburada"));
  return (
    <div className="reading">
      <div className="insight">
        <div>
          <div className="eyebrow">
            {rate ? "Pricing power" : "Reporting scope"}
          </div>
          <h3>
            {rate
              ? hasBoth
                ? "Did the underlying fees change?"
                : "What drove the lower rate?"
              : known
                ? "Which payments count?"
                : "What changed in the definition?"}
          </h3>
          <p>
            {rate && hasBoth ? (
              supplemental ? (
                <>
                  Kaspi attributes the <b>2 bp annual decline</b> to product
                  mix. That leaves a separate question. Why did its figure for
                  the same quarter change by <b>6 bp</b>?
                </>
              ) : overlap ? (
                "The estimated fee ranges overlap. The filings leave the effect of merchant pricing open."
              ) : (
                "The estimated fee ranges do not overlap. Review the scope and definition of fees in each period."
              )
            ) : known ? (
              "MercadoLibre excluded peer-to-peer transfers. That removed " +
              amount +
              " from the " +
              period(f.period) +
              " comparison. The revision alone says nothing about lost sales."
            ) : (
              f.takeaway
            )}
          </p>
          {hasScope && !hasBoth && (
            <p>
              The annual report includes two definitions of payment volume. The
              later quarter’s comparable volume is missing.
            </p>
          )}
          <button className="inline" onClick={calc}>
            Check the math <ArrowRight />
          </button>
        </div>
        {hasBoth && high > low ? (
          <div className="ranges">
            <div className="flex spread">
              <b>Fees implied by the rate</b>
              <span>KZT billions</span>
            </div>
            {f.bridge.map((v, i) => (
              <button
                key={i}
                onClick={() => inspect(v.volume)}
                aria-label={
                  "Inspect " +
                  v.volume.raw +
                  " payment volume · Implied fees " +
                  v.estimate +
                  " billion tenge"
                }
                className={"fee fee" + i}
              >
                <span>{i ? "Revised" : "Original"}</span>
                <span className="bar">
                  <span
                    style={{
                      left: pos(Number(v.low)),
                      right: pos(low + high - Number(v.high)),
                    }}
                  />
                  <i style={{ left: pos(span[i]) }} />
                </span>
                <b>{v.estimate}</b>
              </button>
            ))}
            <small>Ranges reflect rounding in the reported inputs.</small>
          </div>
        ) : (
          <div className="excerpt">
            <div className="flex spread">
              <b>{known ? "Definition change" : "From the filing"}</b>
              <span>{f.later.source_id}</span>
            </div>
            <p>“{f.later.definition || f.later.quote}”</p>
            <button className="inline" onClick={() => inspect(f.later)}>
              View passage <ArrowUpRight />
            </button>
          </div>
        )}
      </div>
      {supplemental && <Annex f={f} />}
      {review && (
        <div className="reviewed">
          <b>Your review · {review.disposition}</b>
          <p>{review.reason}</p>
        </div>
      )}
      <div className="nextquestion">
        <MessageSquareText />
        <div>
          <b>Next question</b>
          <p>
            {supplemental
              ? "Which fees and payment volumes did Kaspi include in each version of Q3 2025?"
              : f.question}
          </p>
        </div>
        {!historical && (
          <button className="outline" onClick={edit}>
            <NotebookPen />
            {review ? "Edit review" : "Add review"}
          </button>
        )}
      </div>
    </div>
  );
}
function Ledger({ f }: { f: Finding }) {
  const rate = f.metric === "rate";
  const rows = [f.original, f.later];
  return (
    <div className="textbody">
      <h3>Reconstruct the comparison</h3>
      {rows.map((r, i) => (
        <div key={i} id={"formula-" + i} className="calc" tabIndex={-1}>
          <small>
            {i ? "Issuer comparison" : "Mixed basis · illustrative only"}
          </small>
          <strong>
            {f.current
              ? (rate
                  ? f.current.value + " bp − " + r.value + " bp"
                  : "(" + f.current.value + " ÷ " + r.value + " − 1) × 100") +
                " = " +
                signed(i ? f.consistent : f.mixed, f.unit)
              : "Unavailable"}
          </strong>
          <small>{ref(r)}</small>
        </div>
      ))}
      <p className="sub">
        {rate
          ? "One basis point (bp) is 0.01 percentage points. The alert rule is an example you can adjust."
          : "Amounts are in " +
            (f.original.unit === "USD m"
              ? "millions of US dollars"
              : "millions of tenge") +
            ". Both growth rates use the same current period."}
      </p>
      {f.bridge.length > 0 && (
        <>
          <h3>What might explain the gap?</h3>
          <p>
            Multiply payment volume by the reported rate. The implied fees give
            a check on how much the denominator could matter.
          </p>
          {f.bridge.map((v, i) => (
            <div className="calc" key={i}>
              <strong>
                {Number(v.volume.value) / 1e6}tn ×{" "}
                {format(
                  rows.find((x) => x.family === v.volume.family) ?? rows[i],
                )}{" "}
                ≈ ₸{v.estimate}bn
              </strong>
              <small>
                Rounding range · ₸{v.low}–{v.high}bn
              </small>
            </div>
          ))}
          <p>
            The ranges assume each input was rounded to its nearest displayed
            increment.{" "}
            {f.bridge.length === 1
              ? "Only one matching volume is available, so the other estimate is unknown."
              : feeState(f) === "overlap"
                ? "The ranges overlap. That allows for similar amounts without proving they are identical."
                : "The two ranges do not overlap."}
          </p>
        </>
      )}
      {f.evidence.some((e) => e.scope?.includes("Hepsiburada")) && (
        <p>
          The annual filing shows totals with and without Hepsiburada.
          Confirming the cause here requires a quarterly breakdown.
        </p>
      )}
      {!rate && f.later.definition && (
        <p>
          The linked footnote explains the change. The historical figure{" "}
          {Number(f.revision) < 0 ? "fell" : "rose"} by{" "}
          {format({ ...f.later, value: String(Math.abs(Number(f.revision))) })}{" "}
          on paper. That difference reflects which payments count.
        </p>
      )}
    </div>
  );
}
function Evidence({ f, focusId }: { f: Finding; focusId?: string }) {
  const selected = f.evidence.find((x) => x.id === focusId);
  const evidence = selected
    ? [selected, ...f.evidence.filter((x) => x.id !== focusId)]
    : f.evidence;
  return (
    <div className="evidence">
      <p className="sub">
        {name(f.issuer)} · {metric(f.metric)} · {period(f.period)}
      </p>
      {evidence.map((x) => {
        const role =
          x.id === f.original.id
            ? "Original filing"
            : x.id === f.later.id
              ? "Revised baseline"
              : x.id === f.current?.id
                ? "Current figure"
                : "Context";
        const [before, hit, after] = emphasized(x.quote, x.raw);
        return (
          <article
            key={x.id}
            className={"passage " + (x.id === focusId ? "target" : "")}
          >
            <div className="flex spread">
              <small>
                {role} · {x.source_id}
              </small>
              <a
                href={x.url}
                target="_blank"
                rel="noreferrer"
                aria-label={
                  "Open original · " +
                  name(x.issuer) +
                  " " +
                  x.title +
                  " · " +
                  period(x.period) +
                  " " +
                  role +
                  " " +
                  x.raw
                }
              >
                Open original <ArrowUpRight />
              </a>
            </div>
            <h3>
              {format(x)} <span>{x.title}</span>
            </h3>
            <blockquote>
              {before}
              {hit && <mark>{hit}</mark>}
              {after}
              {x.definition && !x.quote.includes(x.definition) && (
                <>
                  <br />… {x.definition}
                </>
              )}
            </blockquote>
            {x.id === f.later.id &&
              f.later.sha256 ===
                "56e8a584a6a119f257b7ec0f1b8796aae0a8946b3201e57c115a977343394dd1" && (
                <p className="sub">
                  The next sentence attributes the annual change to product mix.
                  It gives no bridge between the two historical rates.
                </p>
              )}
            <p className="sub">{x.locator}</p>
            <details>
              <summary>
                {date(x.available)} · {x.method}
              </summary>
              <p className="sub">
                {timestamp(x.available)}
                <br />
                {x.scope || "Scope unknown"} · Reported as {x.raw} · Display
                increment {x.precision} {x.unit}
              </p>
              <code>{x.sha256}</code>
            </details>
          </article>
        );
      })}
    </div>
  );
}

type Entry = Pick<Review, "thesis" | "reason" | "disposition">;
function ReviewForm({
  r,
  submit,
  portable,
  onEntry,
  saving,
  discard,
  dirty,
}: {
  r?: Entry;
  onEntry: (next: Entry) => void;
  saving: boolean;
  discard: () => void;
  dirty: boolean;
  submit: (e: React.FormEvent<HTMLFormElement>) => void;
  portable: boolean;
}) {
  return (
    <form
      onSubmit={submit}
      onChange={(e) => {
        const data = new FormData(e.currentTarget);
        onEntry({
          thesis: String(data.get("thesis")),
          disposition: String(data.get("disposition")),
          reason: String(data.get("reason")),
        });
      }}
    >
      <fieldset className="formset" disabled={saving}>
        <p className="sub">
          {portable
            ? "Your assessment stays in this tab until you reload it. Export a private copy to keep it."
            : "Assess the evidence against your thesis. Notes stay in the local database."}
        </p>
        <label>
          Investment thesis
          <textarea
            name="thesis"
            maxLength={1000}
            rows={4}
            required
            defaultValue={r?.thesis}
            placeholder="What do you believe about this business?"
          />
        </label>
        <label>
          Effect on the thesis
          <select
            name="disposition"
            defaultValue={r?.disposition || "inconclusive"}
          >
            <option value="inconclusive">Inconclusive</option>
            <option value="weakens">Weakens</option>
            <option value="supports">Supports</option>
          </select>
        </label>
        <label>
          Reason for your assessment
          <textarea
            name="reason"
            rows={5}
            required
            maxLength={2000}
            defaultValue={r?.reason}
            placeholder="What would change your view?"
          />
        </label>
        <button className="solid" type="submit">
          <Check size={17} /> {saving ? "Saving…" : "Save assessment"}
        </button>
        {dirty && (
          <>
            <button type="button" className="discard" onClick={discard}>
              Discard edits
            </button>
            <p className="sub">
              Unsaved edits stay in this tab until you reload. Exports use saved
              assessments only.
            </p>
          </>
        )}
      </fieldset>
    </form>
  );
}
function Dialog({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const e = ref.current!;
    e.showModal();
    return () => e.close();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
      aria-label={title}
    >
      <div className="drawer">
        <div className="flex spread panelhead">
          <h2>{title}</h2>
          <button className="icon" onClick={close} aria-label="Close">
            <X size={21} />
          </button>
        </div>
        <div className="content">{children}</div>
      </div>
    </dialog>
  );
}
export default function Desk({
  bundle,
}: {
  bundle?: Record<string, Snapshot>;
}) {
  const [snap, setSnap] = useState<Snapshot | undefined>(bundle?.latest);
  const [which, setWhich] = useState(""),
    [panel, setPanel] = useState<Panel>(""),
    [tab, setTab] = useState("Reading");
  const [filter, selectFilter] = useState("All"),
    [error, fail] = useState(""),
    [toast, tell] = useState("");
  const [dateIndex, setDateIndex] = useState(-1),
    [dates, setDates] = useState<string[]>(
      bundle ? Object.keys(bundle).filter((x) => x !== "latest") : [],
    );
  const [drafts, setDrafts] = useState<Record<string, Review>>({});
  const [ai, setAI] = useState<Analysis>(),
    [scan, progress] = useState(false),
    [busy, load] = useState(false);
  const [query, search] = useState(""),
    requestId = useRef(0);
  const historical = dateIndex >= 0;
  const [watch, setWatch] = useState(["KSPI", "MELI"]);
  const included = snap?.findings.filter((x) => watch.includes(x.issuer)) ?? [];
  const shown = included.filter((x) => filter === "All" || x.issuer === filter);
  const f = selectAt(shown, which, historical);
  const [scanner, openScanner] = useState(false);
  const [tables, openTables] = useState(false);
  function showScanner(on: boolean) {
    setPanel("");
    fail("");
    tell("");
    openScanner(on);
    window.scrollTo(0, 0);
    if (!on)
      requestAnimationFrame(() => document.getElementById("scan-nav")?.focus());
  }
  const [sampleEpoch, resetSample] = useState(0);
  function switchView(active: boolean) {
    setPanel("");
    tell("");
    fail("");
    openTables(active);
    window.scrollTo(0, 0);
    if (!active)
      requestAnimationFrame(() =>
        document.getElementById("compare-nav")?.focus(),
      );
  }
  function editReview() {
    if (scan) {
      tell("Wait for the refresh to finish before reviewing.");
      return;
    }
    setPanel("Review");
  }
  const [threshold, setThreshold] = useState(5);
  const [focused, setFocused] = useState<string>();
  const [pending, setPending] = useState<Record<string, Entry>>({});
  const [saving, setSaving] = useState(false);
  const [formEpoch, resetForm] = useState(0);
  function showFormula(i: number) {
    setTab("Calculations");
    requestAnimationFrame(() => {
      const target = document.getElementById("formula-" + i);
      target?.focus({ preventScroll: true });
      target?.scrollIntoView({ block: "center" });
    });
  }
  const previous = useRef({ which: "", filter: "All", tab: "Reading" });
  const locked = useRef(false);
  const hasDraft = !!(f && !historical && pending[draftId(f)]);
  function inspect(fact?: Fact) {
    setFocused(fact?.id);
    setPanel("Evidence");
  }
  function clearDraft(key: string) {
    setPending((old) => {
      const next = { ...old };
      delete next[key];
      return next;
    });
    resetForm((n) => n + 1);
  }

  function toggleIssuer(symbol: string) {
    setWatch(
      watch.includes(symbol)
        ? watch.filter((x) => x !== symbol)
        : [...watch, symbol],
    );
    selectFilter("All");
    setWhich("");
    setTab("Reading");
    setAI(undefined);
  }
  const review = f
    ? historical
      ? f.review
      : drafts[f.id] || f.review
    : undefined;
  const reviewed = !!review && !f?.reopened;
  const api = useRef(0);
  async function read(index = -1) {
    const id = ++requestId.current;
    load(true);
    fail("");
    try {
      const cutoff = dates[index];
      const s: Snapshot = bundle
        ? bundle[cutoff || "latest"]
        : await request(
            "findings" +
              (cutoff ? "?cutoff=" + encodeURIComponent(cutoff) : ""),
          );
      if (id !== requestId.current) return;
      if (!cutoff)
        setDates(
          Array.from(new Set(s.documents.map((d) => d.available))).sort(),
        );
      setSnap(s);
      setDateIndex(index);
      return true;
    } catch (e) {
      fail(String(e));
      return false;
    } finally {
      if (id === requestId.current) load(false);
    }
  }
  useEffect(() => {
    if (!bundle) void read();
  }, []);
  useEffect(() => {
    if (toast) {
      const t = setTimeout(() => tell(""), 3200);
      return () => clearTimeout(t);
    }
  }, [toast]);
  function choose(id: string) {
    setWhich(id);
    setPanel("");
    setTab("Reading");
    setAI(undefined);
    window.scrollTo(0, 0);
  }
  function showFilter(t: string) {
    selectFilter(t);
    window.scrollTo(0, 0);
    if (t === "All" && !f) setWhich("");
    if (t !== "All" && f?.issuer !== t) {
      const x = snap?.findings.find((x) => x.issuer === t);
      if (x) {
        setWhich(x.id);
        setTab("Reading");
      }
    }
  }
  async function move(i: number) {
    ++api.current;
    tell("");
    setPanel("");
    setAI(undefined);
    if (!historical && i >= 0) previous.current = { which, filter, tab };
    const loaded = await read(i);
    if (loaded && i < 0) {
      const last = previous.current;
      setWhich(last.which);
      selectFilter(last.filter);
      setTab(last.tab);
    }
  }
  function close() {
    if (locked.current) return;
    api.current++;
    setPanel("");
    fail("");
    search("");
    setFocused(undefined);
  }
  async function investigate(mode: "local" | "recorded") {
    if (!f || historical || scan) return;
    const id = ++api.current;
    setPanel("Investigation");
    fail("");
    setAI(undefined);
    try {
      const out = bundle
        ? f.analysis
        : await request("investigations", {
            finding_id: f.id,
            version: f.version,
            mode,
          });
      if (id === api.current)
        setAI(
          out ?? {
            status: "unavailable",
            mode: "offline",
            reason: "No saved result was found for this evidence.",
          },
        );
    } catch (e) {
      if (id === api.current) {
        setAI({
          status: "unavailable",
          mode,
          reason: "No result available. You can try again.",
        });
        fail(String(e));
      }
    }
  }
  async function assess(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!f || historical || scan) return;
    const form = new FormData(e.currentTarget);
    const body = {
      thesis: String(form.get("thesis")).trim(),
      reason: String(form.get("reason")).trim(),
      disposition: String(form.get("disposition")),
      finding_id: f.id,
      version: f.version,
      previous_id: f.review?.id || null,
    };
    if (!body.reason || !body.thesis) {
      fail("Add a thesis and a reason.");
      return;
    }
    if (locked.current) return;
    locked.current = true;
    setSaving(true);
    fail("");
    try {
      if (bundle)
        setDrafts({
          ...drafts,
          [f.id]: { ...body, id: f.id, created_at: new Date().toISOString() },
        });
      else {
        await request("reviews", body);
        if (!(await read())) {
          fail(
            "Saved, but the latest record could not load. Reopen the page before editing again.",
          );
          return;
        }
      }
      clearDraft(draftId(f));
      locked.current = false;
      close();
      tell(
        bundle
          ? "Assessment saved for this session"
          : "Assessment saved privately",
      );
    } catch (e) {
      fail(String(e));
    } finally {
      locked.current = false;
      setSaving(false);
    }
  }
  async function download(priv = false) {
    if (!f || (priv && (!reviewed || historical))) return;
    try {
      let markdown = f.markdown || "";
      if (bundle && priv && review)
        markdown +=
          "\n## Private review\n\n" +
          [review.thesis, review.disposition, review.reason]
            .map(
              (t) => "    " + t.replaceAll("\r", "").replaceAll("\n", "\n    "),
            )
            .join("\n\n");
      if (!bundle) {
        const result = await fetch(
          "/v1/notes/" +
            f.id +
            "?include_private=" +
            priv +
            "&version=" +
            encodeURIComponent(f.version) +
            (priv && review
              ? "&review_id=" + encodeURIComponent(review.id)
              : "") +
            (historical
              ? "&cutoff=" + encodeURIComponent(dates[dateIndex])
              : ""),
        );
        if (result.status === 409)
          throw Error("The record changed. Reload before exporting.");
        if (!result.ok) throw Error("Export failed");
        markdown = await result.text();
      }
      if (!historical && hasAnnex(f)) markdown += annexText();
      save(markdown, f.issuer + "-" + f.period + (priv ? "-private" : ""));
      tell(
        "Note exported" +
          (priv ? " with assessment" : " without private notes"),
      );
    } catch (e) {
      fail(String(e));
    }
  }
  async function refresh() {
    progress(true);
    fail("");
    try {
      const ticket = await request("refresh", {
        issuers: watch,
        idempotency_key: crypto.randomUUID(),
      });
      for (let k = 0; k < 220; k++) {
        await new Promise((r) => setTimeout(r, 1200));
        const r = await request("runs/" + ticket.id);
        if (r.state !== "queued") {
          if (!(await read())) return;
          tell(
            r.state === "partial"
              ? "Refresh incomplete · review sources"
              : "Refresh complete",
          );
          return;
        }
      }
      fail("Refresh has not finished. Check the run log.");
    } catch (e) {
      fail(String(e));
    } finally {
      progress(false);
    }
  }
  if (!snap)
    return (
      <div className="loading" role="status">
        {error || "Opening research desk…"}
        {error && <button onClick={() => read()}>Reconnect</button>}
      </div>
    );
  const s = { ...snap, findings: included };
  const menu = (
    <CaseList
      s={s}
      active={f?.id || ""}
      choose={choose}
      filter={filter}
      setFilter={showFilter}
      watch={watch}
      reviewed={historical ? {} : drafts}
    />
  );
  const chosenDocs = findDocs(s.documents, s.observations, query);
  const promo = !historical && (
    <button
      className="wbPromo"
      onClick={() => {
        resetSample((x) => x + 1);
        switchView(true);
      }}
    >
      <i className="msftMark" aria-hidden /> Microsoft <ArrowRight />
      <small>See how a segment change turns a decline into growth.</small>
    </button>
  );
  return (
    <>
      {f && !tables && !scanner && (
        <a
          className="skip"
          href="#comparison"
          onClick={(e) => {
            e.preventDefault();
            document
              .querySelector<HTMLButtonElement>(".charthead .link")
              ?.focus();
          }}
        >
          Skip to evidence
        </a>
      )}
      <header>
        <div className="top">
          <div className="brand">
            <svg viewBox="0 0 36 36" aria-hidden="true">
              <path fill="#789afe" d="M1 11 20 1l15 7-19 10Z" />
              <path fill="#dce5ff" d="m1 17 5-2.5 10 5L30 12l5 2.6L16 25z" />
              <path fill="#a7bcff" d="m1 24 5-2.6 10 5L30 19l5 2.7L16 32z" />
            </svg>
            Palimpsest{" "}
            <span>
              {tables
                ? "Table comparison"
                : scanner
                  ? "Annual reports"
                  : "Filing research"}
            </span>
          </div>
          {tables || scanner ? (
            <nav>
              <button
                className="replay"
                onClick={() =>
                  scanner ? showScanner(false) : switchView(false)
                }
              >
                <ChevronLeft /> Back to desk
              </button>
            </nav>
          ) : (
            <nav aria-label="Research tools">
              {!historical && (
                <button
                  className="fsNav"
                  id="scan-nav"
                  onClick={() => showScanner(true)}
                  title="Browse 12 issuers or open your own SEC file"
                  aria-label="Scan filings"
                >
                  <Grid3X3 />
                  <span>Scan filings</span>
                </button>
              )}
              {!historical && (
                <button
                  className="wbNav"
                  id="compare-nav"
                  aria-label="Compare tables"
                  title="Compare Microsoft or your own tables"
                  onClick={() => switchView(true)}
                >
                  <Table2 />
                  <span>Compare tables</span>
                </button>
              )}
              <button
                aria-label="Sources"
                title="Browse sources and watchlist"
                onClick={() => setPanel("Sources")}
              >
                <Files />
                <span>Sources</span>
                <b>{s.coverage.documents}</b>
              </button>
              <button
                aria-label="Method"
                title="How it works"
                onClick={() => setPanel("Method")}
              >
                <BookOpen />
                <span>Method</span>
              </button>
              <button
                className={"replay " + (historical ? "on" : "")}
                disabled={
                  !dates.length || scan || (!historical && !watch.length)
                }
                onClick={() => move(historical ? -1 : dates.length - 1)}
              >
                <History />
                {historical ? "Exit replay" : "Replay"}
              </button>
            </nav>
          )}
        </div>
      </header>
      <Workbench active={tables} resetSample={sampleEpoch} save={save} />
      {scanner && <FilingScan save={save} />}
      {!tables && !scanner && (
        <>
          {historical && (
            <div className="timeline">
              <div className="top">
                <div>
                  <small>Historical replay · UTC</small>
                  <b>{timestamp(dates[dateIndex])}</b>
                </div>
                <div className="flex">
                  <button
                    className="outline"
                    aria-label="Previous disclosure"
                    disabled={!dateIndex}
                    onClick={() => move(dateIndex - 1)}
                  >
                    <ChevronLeft />
                  </button>
                  <input
                    type="range"
                    min={0}
                    max={dates.length - 1}
                    step={1}
                    value={dateIndex}
                    aria-label="Disclosure cutoff"
                    aria-valuetext={timestamp(dates[dateIndex])}
                    onChange={(e) => move(Number(e.target.value))}
                  />
                  <button
                    className="outline"
                    aria-label="Next disclosure"
                    disabled={dateIndex === dates.length - 1}
                    onClick={() => move(dateIndex + 1)}
                  >
                    <ChevronRight />
                  </button>
                </div>
                <span className="sub">
                  {busy
                    ? "Checking…"
                    : s.coverage.documents +
                      (s.coverage.documents === 1
                        ? " document available"
                        : " documents available")}
                </span>
              </div>
            </div>
          )}
          <div className="workspace">
            <aside>
              {menu}
              {promo}
              <div className="byline">
                <span>YS</span>
                <div>
                  <b>Yessimkhan Seidikarim</b>
                  <small>
                    {bundle
                      ? "Offline research sample"
                      : "Private research desk"}
                  </small>
                </div>
              </div>
              <button
                className="sourcelink"
                onClick={() => setPanel("Sources")}
              >
                <Files size={17} />
                {s.coverage.documents} files · {s.coverage.observations} facts
                <ChevronRight size={15} />
              </button>
            </aside>
            <main>
              <div className="mobilebar">
                <button
                  className="mobilemenu"
                  onClick={() => setPanel("Cases")}
                >
                  <Menu size={19} /> Findings · {s.findings.length}
                  <ChevronDown size={15} />
                </button>
                {f && (
                  <span
                    className={
                      "badge " + (f.cause === "unresolved" ? "pending" : "")
                    }
                  >
                    <i />
                    {f.cause === "unresolved"
                      ? "Unresolved"
                      : "Issuer explained"}
                  </span>
                )}
              </div>
              {s.coverage.issues.length > 0 && (
                <button className="warn" onClick={() => setPanel("Sources")}>
                  Incomplete coverage · {s.coverage.issues.length} issues.
                  Review sources →
                </button>
              )}
              {!f ? (
                <div className="empty">
                  <History size={32} />
                  <h2>
                    {!watch.length
                      ? "Your watchlist is empty"
                      : s.coverage.issues.length
                        ? "Coverage needs review"
                        : historical && which && shown.length
                          ? "Selection unavailable at this date"
                          : "No changes to compare"}
                  </h2>
                  <p>
                    {!watch.length
                      ? "Select a company in Sources to see its findings. Your saved evidence stays in the collection."
                      : s.coverage.issues.length
                        ? "Some inputs are missing or incompatible. Check the source list before drawing a conclusion."
                        : "There are no qualifying historical revisions for this selection in the loaded sources."}
                  </p>
                  {historical && which && included.length > 0 && (
                    <button
                      className="solid"
                      onClick={() => {
                        setWhich("");
                        selectFilter("All");
                        setTab("Reading");
                      }}
                    >
                      Show available findings
                    </button>
                  )}
                  <button
                    className="outline"
                    onClick={() => setPanel("Sources")}
                  >
                    {watch.length
                      ? "Inspect available sources"
                      : "Choose companies"}
                  </button>
                </div>
              ) : (
                <React.Fragment key={f.id}>
                  <div className="row titleline">
                    <div className="flex company">
                      <Mark issuer={f.issuer} />
                      <b>{name(f.issuer)}</b>
                      <ChevronRight />
                      <span>{period(f.period)}</span>
                      <span
                        className={
                          "badge " + (f.cause === "unresolved" ? "pending" : "")
                        }
                      >
                        <i />
                        {f.cause === "unresolved"
                          ? "Unresolved"
                          : "Issuer explained"}
                      </span>
                    </div>
                    <div className="flex actions">
                      <button
                        className="outline export"
                        aria-label="Export note"
                        title="Export public evidence as Markdown"
                        onClick={() => download()}
                      >
                        <Download />
                        <span>Export note</span>
                      </button>
                      {!historical && (
                        <button
                          className="solid"
                          aria-label={
                            hasDraft
                              ? "Review · Resume"
                              : reviewed
                                ? "Review · Reviewed"
                                : f.reopened
                                  ? "Review · Reassess"
                                  : "Review"
                          }
                          disabled={scan}
                          title={
                            scan ? "Waiting for refresh" : "Review finding"
                          }
                          onClick={editReview}
                        >
                          {reviewed ? <Check /> : <NotebookPen />}
                          {hasDraft
                            ? "Resume"
                            : reviewed
                              ? "Reviewed"
                              : f.reopened
                                ? "Reassess"
                                : "Review"}
                        </button>
                      )}
                    </div>
                  </div>
                  <div className="headline">
                    <h1>{headline(f)}</h1>
                    <p>
                      {name(f.issuer)} reported <b>{format(f.original)}</b> for{" "}
                      {period(f.period)}. Its {f.later.title} used{" "}
                      <b>{format(f.later)}</b> for the same period.
                    </p>
                  </div>
                  <Compare
                    f={f}
                    inspect={inspect}
                    threshold={threshold}
                    showFormula={showFormula}
                    change={setThreshold}
                  />
                  <div className="tabstrip">
                    {["Reading", "Calculations", "Sources"].map((t) => (
                      <button
                        key={t}
                        aria-pressed={tab === t}
                        onClick={() => setTab(t)}
                      >
                        {t === "Reading"
                          ? "Research note"
                          : t === "Sources"
                            ? "Source trail"
                            : t}
                      </button>
                    ))}
                    {!historical && (
                      <button
                        disabled={scan}
                        aria-label="Investigate"
                        title="Investigate a possible explanation"
                        className="aiBtn"
                        onClick={() => investigate("recorded")}
                      >
                        <Compass />
                        <span>Investigate</span>
                      </button>
                    )}
                  </div>
                  <section className="details" aria-label={tab}>
                    {tab === "Reading" && (
                      <Note
                        f={f}
                        inspect={inspect}
                        review={reviewed ? review : undefined}
                        edit={editReview}
                        historical={historical}
                        calc={() => showFormula(1)}
                      />
                    )}
                    {tab === "Calculations" && <Ledger f={f} />}
                    {tab === "Sources" && <Evidence f={f} />}
                  </section>
                  <div className="dateline">
                    Filed {date(f.later.available)} · {f.later.source_id} ·{" "}
                    {f.evidence.length} linked observations
                  </div>
                </React.Fragment>
              )}
            </main>
          </div>
        </>
      )}
      <footer>
        <div className="top">
          <span>Palimpsest &nbsp; / &nbsp; Yessimkhan Seidikarim</span>
          <span>
            {scanner
              ? "Annual comparisons · local to this tab"
              : tables
                ? "Table comparison · local to this tab"
                : historical
                  ? "Reconstruction · selected public sources"
                  : bundle
                    ? "Offline sample · fixed disclosures"
                    : "Private workspace · loaded disclosures only"}
          </span>
        </div>
      </footer>
      {panel && (
        <Dialog
          title={panel === "Cases" ? "Choose a finding" : panel}
          close={close}
        >
          {panel === "Cases" && (
            <>
              {menu}
              {promo}
            </>
          )}
          {panel === "Sources" && (
            <>
              <div className="row">
                <b>{s.coverage.documents} documents</b>
                {!historical && !bundle && s.can_refresh && (
                  <button
                    className="outline"
                    disabled={scan || !watch.length}
                    onClick={refresh}
                  >
                    <RefreshCw />
                    {scan ? "Refreshing…" : "Refresh EDGAR"}
                  </button>
                )}
              </div>
              <p className="sub">
                {bundle && !historical
                  ? "Offline collection. The full application can import original documents and refresh from EDGAR."
                  : historical
                    ? "Only sources eligible at this time are shown."
                    : s.can_refresh
                      ? "Refresh checks a limited number of recent EDGAR results."
                      : "Local collection. Set SEC_USER_AGENT to enable EDGAR refresh."}
              </p>
              {!historical && (
                <fieldset className="watch">
                  <legend>Watchlist</legend>
                  {["KSPI", "MELI"].map((ticker) => (
                    <label key={ticker}>
                      <input
                        type="checkbox"
                        checked={watch.includes(ticker)}
                        disabled={scan}
                        onChange={() => toggleIssuer(ticker)}
                      />{" "}
                      {name(ticker)}
                    </label>
                  ))}
                  <p className="sub">
                    This session’s selection filters findings and refreshes. The
                    source list covers the whole collection.
                  </p>
                </fieldset>
              )}
              {s.coverage.refresh &&
                Object.entries(s.coverage.refresh).map(
                  ([k, v]) =>
                    v.last_attempt && (
                      <p className="sub" key={k}>
                        {k} · last success{" "}
                        {v.last_success ? timestamp(v.last_success) : "none"} ·
                        attempted {timestamp(v.last_attempt)}
                      </p>
                    ),
                )}
              {s.coverage.issues.map((x, i) => (
                <p key={i} className="warn">
                  {x.id.length < 30 ? x.id + " · " : ""}
                  {x.reason} · Cached evidence may be stale
                </p>
              ))}
              <input
                className="search"
                type="search"
                placeholder="Search by company, period or figure…"
                value={query}
                aria-label="Find a source"
                onChange={(e) => search(e.target.value)}
              />
              {chosenDocs
                .slice()
                .reverse()
                .map((d) => (
                  <article key={d.id} className="passage">
                    <small>
                      {d.issuer} · {d.id}
                    </small>
                    <h3>{d.title}</h3>
                    <small>{timestamp(d.available)}</small>
                    <p>{d.locator}</p>
                    <a
                      href={d.url}
                      target="_blank"
                      rel="noreferrer"
                      aria-label={
                        "Open original · " + name(d.issuer) + " " + d.title
                      }
                    >
                      Open original <ArrowUpRight size={15} />
                    </a>
                    <details>
                      <summary>Extracted facts</summary>
                      {s.observations
                        .filter((x) => x.source_id === d.id)
                        .map((x) => (
                          <p className="sub" key={x.id}>
                            {period(x.period)} · {x.scope} · {format(x)}
                          </p>
                        ))}
                      <code>{d.sha256}</code>
                    </details>
                  </article>
                ))}
              {!chosenDocs.length && <p>No matching documents.</p>}
            </>
          )}
          {panel === "Evidence" && f && <Evidence f={f} focusId={focused} />}
          {panel === "Review" && f && (
            <>
              {f.reopened && (
                <p className="warn">
                  The evidence changed. This case needs a new assessment.
                  Previous assessments remain in your local journal.
                </p>
              )}
              <ReviewForm
                key={draftId(f) + formEpoch}
                r={pending[draftId(f)] || (reviewed ? review : undefined)}
                saving={saving}
                dirty={hasDraft}
                discard={() => clearDraft(draftId(f))}
                onEntry={(entry) =>
                  setPending((p) => ({ ...p, [draftId(f)]: entry }))
                }
                submit={assess}
                portable={!!bundle}
              />
              {reviewed && (
                <button
                  className="outline private"
                  onClick={() => download(true)}
                >
                  <LockKeyhole /> Export with saved assessment
                </button>
              )}
            </>
          )}
          {panel === "Investigation" && f && (
            <>
              <span className="badge">
                {ai?.mode === "local" ? "Local model" : "Recorded analysis"}
              </span>
              {!ai ? (
                <p role="status">
                  {error
                    ? "Evidence check interrupted. Close and retry."
                    : "Checking evidence…"}
                </p>
              ) : ai.status === "validated" ? (
                <>
                  <h3>Alternative to test</h3>
                  <p>{ai.hypothesis}</p>
                  <h3>How to challenge it</h3>
                  <p>{ai.question}</p>
                  <p className="sub">
                    A local model selected a hypothesis and a test from a fixed
                    set. The cited filings provide context. The hypothesis still
                    needs review.
                  </p>
                  <button className="outline" onClick={() => inspect()}>
                    <ScanText /> Inspect {ai.citations?.join(", ")}
                  </button>
                  <p className="sub">
                    {ai.model} · {ai.generated_at && timestamp(ai.generated_at)}
                  </p>
                </>
              ) : (
                <p>
                  {ai.reason ||
                    "No saved investigation for this set of sources."}
                </p>
              )}
              {s.can_ask && (
                <button
                  className="solid"
                  disabled={!ai}
                  onClick={() => investigate("local")}
                >
                  Ask local model
                </button>
              )}
              {!s.can_ask && (
                <p className="sub">
                  Live inference is off. The full local application supports a
                  separately configured model.
                </p>
              )}
            </>
          )}
          {panel === "Method" && (
            <div className="method">
              <h3>Read the same period twice.</h3>
              <p>
                Palimpsest looks for a figure that appears in two disclosures
                for the same fiscal period. First it checks units, precision,
                scope and dates. Then it rebuilds the comparison using each
                baseline.
              </p>
              <h3>How do I read the chart?</h3>
              <p>
                The dashed amber line mixes the earlier filing with the new
                figure. The solid blue line uses the issuer’s later baseline.
                Both end at the same current figure. Select a value to read the
                source or a change to see its formula. One basis point is 0.01
                percentage points.
              </p>
              <h3>What gets flagged?</h3>
              <p>
                A movement of at least 3 basis points in a historical rate, 1%
                in a historical amount, or a documented change in definition.
                The adjustable alert illustrates a separate research rule. It
                sends no notifications.
              </p>
              <h3>What does replay show?</h3>
              <p>
                The desk reconstructs what was available at a cutoff. SEC
                acceptance is a proxy for publication. A day-only chart appears
                after the source day ends. Different documents may represent the
                same release. Multiple periods can share a single definition
                change.
              </p>
              <h3>What can the model do?</h3>
              <p>
                It selects a research question and alternative explanation from
                bounded choices using public evidence. Code calculates the
                figures. You decide whether the finding affects your thesis.
              </p>
              {!historical && (
                <>
                  <h3>How was this checked?</h3>
                  <p>
                    The filing desk was checked against ten original documents.
                    The two versions produced the same 32 observations. A
                    separate pilot on 15 MercadoLibre comparisons recovered both
                    figures in every pair. It left five unchanged periods for
                    review. A simple footnote search caught the same five
                    changes, all from one reporting decision.
                  </p>
                  <p>
                    Microsoft is a separate worked example with three filings.
                    The two additional Kaspi interim statements are linked from
                    the Q3 research note. These supplements stay outside the
                    watchlist and historical replay.
                  </p>
                  <p className="sub">
                    The pilot used normalized excerpts and AI-assisted review.
                    The source package includes the evaluation and its limits.
                  </p>
                </>
              )}
              <p className="sub">
                Independent research sample by Yessimkhan Seidikarim. Built with
                AI assistance. The sample covers selected public disclosures
                only.
              </p>
            </div>
          )}
          {error && (
            <p role="alert" className="warn">
              {error}
            </p>
          )}
        </Dialog>
      )}
      {(toast || (error && !panel)) && (
        <div className="toast" role="status">
          {toast || error}
        </div>
      )}
    </>
  );
}
