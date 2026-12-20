import React, { useState, useRef, useEffect } from "react";
import {
  ArrowUpRight,
  CheckCircle2,
  ClipboardPaste,
  Download,
  TriangleAlert,
  LockKeyhole,
  BookOpen,
  ArrowRight,
  SquarePen,
  Trash2,
} from "lucide-react";
import {
  compare,
  example,
  report,
  totalText,
  margins,
  fmt,
  type Result,
  type Comparison,
} from "./tables";
import msft from "../../data/msft.json";
type Mode = "income" | "revenue" | "custom";
const measures = {
  income: "Operating income",
  revenue: "Revenue",
  custom: "Private comparison",
};
const columns = ["FY24 original", "FY24 recast", "FY25 current"];
export type Citation = (typeof msft.sources)[number];
export function Sources({ sources }: { sources: Citation[] }) {
  return (
    <div className="wbSources">
      {sources.map((s) => (
        <a key={s.id} href={s.url} target="_blank" rel="noreferrer">
          <span>
            <b>{s.title}</b>{" "}
            <small>
              {s.locator} · {s.available.slice(0, 10)}
            </small>
          </span>
          <ArrowUpRight />
        </a>
      ))}
    </div>
  );
}
const sample = {
  income: compare(...example("income")),
  revenue: compare(...example("revenue")),
};
function msftNote(i: number) {
  const x = margins(i);
  return (
    "On the recast basis, operating margin " +
    (x.change === 0n ? "held steady" : x.change > 0n ? "rose" : "fell") +
    " from " +
    x.base +
    " to " +
    x.latest +
    "."
  );
}
function Chart({ row, sampleMode }: { row: Comparison; sampleMode: boolean }) {
  const mx = Math.max(1, ...row.rates.map((n) => Math.abs(Number(n))));
  return (
    <div className="wbChart">
      {row.rates.map((v, i) => {
        const width = (Math.abs(Number(v)) / mx) * 48;
        return (
          <div className={"wbBar b" + i} key={i}>
            <div>
              <b>
                {i
                  ? sampleMode
                    ? "Recast basis"
                    : "Later basis"
                  : "Mixed basis"}
              </b>
              <small>
                {row.cells[2]?.text || "Missing"} ÷{" "}
                {row.cells[i]?.text || "missing"} − 1
              </small>
            </div>
            <div aria-hidden className="wbTrack">
              {v !== null && (
                <i
                  style={{
                    left: (v < 0n ? 50 - width : 50) + "%",
                    width: width + "%",
                  }}
                />
              )}
            </div>
            <strong>{(i ? row.revised : row.mixed) ?? "N/A"}</strong>
          </div>
        );
      })}
      {row.rates.some((v) => v === null) && (
        <p className="sub">
          Growth needs a positive baseline and a current amount. Unavailable
          percentages are marked N/A.
        </p>
      )}
      {row.state === "Possible rounding" && (
        <p className="sub">
          The displayed rounding ranges overlap. Verify the unrounded amounts
          before treating this as a revision.
        </p>
      )}
    </div>
  );
}
function Highlight({
  row,
  r,
  mode,
  idx,
}: {
  row: Comparison;
  r: Result;
  mode: Mode;
  idx: number;
}) {
  const group = row.label === "Total",
    sampleMode = mode !== "custom";
  return (
    <div className="wbSummary">
      <section className="wbCard">
        <div className="flex spread wbCardTop">
          <b>{row.label}</b>
          <span
            className={
              "wbTag " + (row.state === "Direction flips" ? "flip" : "")
            }
          >
            {row.state}
          </span>
        </div>
        <Chart row={row} sampleMode={sampleMode} />
      </section>
      <section className="wbContext">
        <div className="eyebrow">
          {sampleMode ? "Investor question" : "Check the comparison"}
        </div>
        {sampleMode ? (
          <>
            <h3>
              {group
                ? "Did the company total change?"
                : idx === 0
                  ? "What happened to margins?"
                  : "Did the economics change?"}
            </h3>
            <p>
              {msftNote(idx)}{" "}
              {group
                ? "Microsoft moved activities between segments. The FY24 group total stayed the same."
                : idx === 0
                  ? "Can higher utilization of AI infrastructure help the segment recover those 127 basis points?"
                  : "Which activities moved into or out of this segment?"}
            </p>
            <details>
              <summary>Show margin calculation</summary>
              <p className="sub">
                Operating income ÷ revenue, using the later filing for both
                periods.
              </p>
              {[1, 2].map((j, i) => (
                <div className="wbMono" key={j}>
                  FY{24 + i} ·{" "}
                  {msft.rows[idx].income[j].toLocaleString("en-US")} ÷{" "}
                  {msft.rows[idx].revenue[j].toLocaleString("en-US")} ={" "}
                  {i ? margins(idx).latest : margins(idx).base}
                </div>
              ))}
              {idx === 0 && (
                <>
                  <div className="bridgeLine">
                    <span>Cost of revenue</span>
                    <strong>−394.8 bp</strong>
                  </div>
                  <div className="bridgeLine">
                    <span>Operating expenses</span>
                    <strong>+267.5 bp</strong>
                  </div>
                  <p className="sub">
                    Cost of revenue rose from $29,611m to $40,171m. Operating
                    expenses rose from $20,040m to $21,505m, more slowly than
                    revenue. Each effect equals the old cost share less the new
                    share.
                  </p>
                  <a
                    className="link"
                    href={msft.sources[1].url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    FY 2025 · Item 7, p. 40 and Note 18 <ArrowUpRight />
                  </a>
                </>
              )}
            </details>
          </>
        ) : (
          <>
            <h3>
              {row.move === null
                ? "Check row coverage"
                : row.move === 0n
                  ? "Same printed baseline"
                  : "What changed in the baseline?"}
            </h3>
            <p>
              {row.move === null ? (
                "This label is present in just one table. Check for a renamed row before comparing."
              ) : (
                <>
                  The printed difference is <b>{fmt(row.move)}</b> in your input
                  units.{" "}
                  {row.state === "Direction flips"
                    ? "The baseline changes the direction of growth. "
                    : ""}
                  Check the units, period and definition in both sources.
                </>
              )}
            </p>
            <small>
              {r.rows.filter((x) => x.state === "Missing row").length} unmatched
              · {r.rows.filter((x) => x.state === "Possible rounding").length}{" "}
              possible rounding
            </small>
          </>
        )}
      </section>
    </div>
  );
}
function Maker({
  input,
  setInput,
  cancel,
  run,
  clear,
}: {
  input: string[];
  setInput: (a: string[]) => void;
  cancel: () => void;
  run: (r: Result) => void;
  clear: () => void;
}) {
  const [error, setError] = useState(""),
    [confirmed, confirm] = useState(false);
  const one = useRef<HTMLTextAreaElement>(null);
  const submit = () => {
    try {
      const result = compare(input[0], input[1]);
      if (!confirmed) {
        setError("Confirm the periods and units below before comparing.");
        return;
      }
      run(result);
    } catch (e) {
      setError((e as Error).message);
    }
  };
  function change(a: string[]) {
    setError("");
    confirm(false);
    setInput(a);
  }
  return (
    <div className="wbEditor">
      <div className="wbIntro">
        <div className="headline">
          <h1>Compare your tables</h1>
          <p>
            Copy two ranges from a spreadsheet. Match the same metric by row
            label, even if the rows moved.
          </p>
        </div>
      </div>
      <div className="wbPaste">
        {[0, 1].map((i) => (
          <label key={i}>
            <b>{i ? "2   Later report" : "1   Earlier report"}</b>
            <span>
              {i
                ? "Label, same period as reported later, current period"
                : "Label, amount originally reported"}
            </span>
            <textarea
              ref={i === 0 ? one : null}
              aria-label={i ? "Later report" : "Earlier report"}
              value={input[i]}
              spellCheck={false}
              autoComplete="off"
              autoCapitalize="off"
              placeholder={
                i
                  ? "label,prior,current\nServices,80,95\nProducts,70,76"
                  : "label,original\nServices,100\nProducts,50"
              }
              onChange={(e) => {
                const a = input.slice();
                a[i] = e.currentTarget.value;
                change(a);
              }}
            />
          </label>
        ))}
      </div>
      <div className="wbHints">
        <button
          className="link"
          onClick={() => {
            change(example("income"));
            one.current?.focus();
          }}
          disabled={!!(input[0] || input[1])}
        >
          Fill Microsoft example
        </button>
        <button
          className="link"
          onClick={() => {
            change(["", ""]);
            clear();
            one.current?.focus();
          }}
        >
          <Trash2 /> Clear data
        </button>
        <details>
          <summary>Input format</summary>
          <p>
            Paste tab-separated columns or CSV. Omit headers or use the exact
            headers in the example. Use a decimal point and up to six decimal
            places. Remove currency and percent symbols. Quote grouped numbers
            in CSV. Accounting parentheses are accepted. Each table can have up
            to 250 rows and 100,000 characters.
          </p>
          <p>
            Rows match by name, ignoring case and repeated spaces. Make labels
            unique. A row named Total checks each column against all other rows.
            Include it only for additive measures in the same units. Percent
            growth is inappropriate for ratios such as take rates.
          </p>
        </details>
      </div>
      <label className="wbCheck">
        <input
          type="checkbox"
          checked={confirmed}
          onChange={(e) => {
            confirm(e.target.checked);
            setError("");
          }}
        />{" "}
        The first two amounts in each matched row cover the same period. All
        three amounts use the same unit and scale.
      </label>
      {error && (
        <p className="wbError" role="alert">
          {error}
        </p>
      )}
      <div className="wbBottom">
        <button className="solid" onClick={submit}>
          Compare rows <ArrowRight />
        </button>
        <button className="outline" onClick={cancel}>
          Cancel
        </button>
        <span className="sub">
          <LockKeyhole /> Stays in this tab. Reload or clear to remove.
        </span>
      </div>
    </div>
  );
}
export default function Workbench({
  active,
  resetSample,
  save,
}: {
  active: boolean;
  resetSample: number;
  save: (s: string, t: string) => void;
}) {
  const [mode, setMode] = useState<Mode>("income"),
    [idx, choose] = useState(0),
    [editing, edit] = useState(false);
  const [own, setOwn] = useState<Result>(),
    [input, setInput] = useState<string[]>(["", ""]);
  const [detail, showDetail] = useState(false),
    [notice, setNotice] = useState("");
  const title = useRef<HTMLDivElement>(null);
  const chart = useRef<HTMLDivElement>(null);
  const saved = useRef<string[]>(["", ""]);
  useEffect(() => {
    if (resetSample) select("income");
  }, [resetSample]);
  const r = mode === "custom" ? own! : sample[mode],
    demo = mode !== "custom";
  const row = r?.rows[idx];
  const label = measures[mode];
  const flips = r.rows.filter((x) => x.state === "Direction flips").length;
  const selectedTitle =
    idx === 0
      ? mode === "income"
        ? "Did Intelligent Cloud profit fall or grow?"
        : "How fast did Intelligent Cloud revenue grow?"
      : row.label === "Total"
        ? "Did the reorganization change the total?"
        : "How did the recast affect growth?";
  const totals = (
    <div className={"wbSum " + r.total}>
      {r.total === "balanced" ? (
        <CheckCircle2 />
      ) : r.total === "none" ? null : (
        <TriangleAlert />
      )}
      {totalText(r)}
    </div>
  );
  const cols = demo ? columns : ["Original", "Revised", "Current"];
  const refs = [msft.sources[0], msft.sources[2], msft.sources[1]];
  useEffect(() => {
    if (active) {
      window.scrollTo(0, 0);
      title.current?.focus({ preventScroll: true });
    }
    setNotice("");
  }, [active, editing]);
  function select(m: Mode, i = 0) {
    choose(i);
    setMode(m);
    edit(false);
    showDetail(false);
    setNotice("");
  }
  function output() {
    let text = report(
      r,
      demo
        ? "Microsoft · " + label + " · FY 2025 vs FY 2024 · USD millions"
        : "Analyst-supplied tables · Unverified",
    );
    if (demo)
      text +=
        "\n## Research note\n\nMicrosoft changed its segment boundaries. The FY 2024 group total stayed the same. " +
        row.label +
        " · " +
        msftNote(idx) +
        (idx === 0
          ? " The increase in cost of revenue as a share of sales reduced operating margin by 394.8 bp. Lower relative operating expenses offset 267.5 bp. See FY 2025, Note 18. The segment includes businesses beyond Azure."
          : "") +
        "\n\n" +
        refs
          .map(
            (s) =>
              "- [" +
              s.title +
              "](" +
              s.url +
              ") · " +
              s.locator +
              " · " +
              s.available,
          )
          .join("\n") +
        "\n";
    else
      text +=
        "\nUser-supplied data. Verify definitions, periods, labels and units against the original reports.\n";
    save(text, demo ? "MSFT-" + mode : "Private-comparison");
    setNotice(demo ? "Note exported" : "Private comparison exported");
  }
  useEffect(() => {
    if (!notice) return;
    const timer = setTimeout(() => setNotice(""), 2600);
    return () => clearTimeout(timer);
  }, [notice]);
  if (!active) return null;
  return (
    <main className="wbPage">
      <div className="wbToolbar">
        <span className="wbCaption">
          <LockKeyhole /> {editing ? "Private input" : "Local comparison"}
        </span>
        {!editing && (
          <div>
            <button className="outline" onClick={output}>
              <Download />
              {demo ? "Export note" : "Export private copy"}
            </button>
            <button className="solid" onClick={() => edit(true)}>
              {demo ? <ClipboardPaste /> : <SquarePen />}
              {demo ? "Paste tables" : "Edit tables"}
            </button>
          </div>
        )}
      </div>
      <div tabIndex={-1} ref={title} className="wbBody">
        {editing ? (
          <Maker
            input={input}
            setInput={setInput}
            cancel={() => {
              setInput(saved.current);
              edit(false);
            }}
            run={(v) => {
              saved.current = input;
              setOwn(v);
              select(
                "custom",
                Math.max(
                  0,
                  v.rows.findIndex((x) => x.state === "Direction flips"),
                ),
              );
            }}
            clear={() => {
              saved.current = ["", ""];
              setOwn(undefined);
              setMode("income");
              choose(0);
            }}
          />
        ) : (
          <>
            <div className="wbTabs">
              {(["income", "revenue", "custom"] as const).map((m) =>
                m === "custom" && !own ? null : (
                  <button
                    key={m}
                    aria-pressed={mode === m}
                    onClick={() => select(m, m === "custom" || !demo ? 0 : idx)}
                  >
                    {m === "custom" ? "My tables" : measures[m]}
                  </button>
                ),
              )}
            </div>
            <div className="headline">
              <h1>{demo ? selectedTitle : "Your comparison"}</h1>
              <p>
                {demo ? (
                  <>
                    Microsoft regrouped its businesses. FY 2024{" "}
                    {mode === "income" ? "operating income" : "revenue"} still
                    totaled{" "}
                    <b>{mode === "income" ? "$109.433bn" : "$245.122bn"}</b>{" "}
                    across all three segments.
                  </>
                ) : (
                  <>
                    You supplied these figures. They stay in this tab until you
                    clear them or reload.
                  </>
                )}
              </p>
            </div>
            <div className="wbIndic">
              {demo ? (
                <>
                  <span>
                    <i className="msftMark" aria-hidden /> Microsoft · FY 2025{" "}
                    <small>USD millions</small>
                  </span>
                  <button
                    className="link"
                    aria-expanded={detail}
                    onClick={() => showDetail(!detail)}
                  >
                    <BookOpen />
                    {detail ? "Hide evidence" : "View filings"}
                  </button>
                </>
              ) : (
                <>
                  <span>
                    {r.rows.length} {r.rows.length === 1 ? "row" : "rows"} ·{" "}
                    {flips}{" "}
                    {flips === 1 ? "direction change" : "direction changes"}
                  </span>
                  <button
                    className="link"
                    onClick={() => {
                      saved.current = ["", ""];
                      setInput(["", ""]);
                      setOwn(undefined);
                      select("income");
                    }}
                  >
                    <Trash2 />
                    Clear data
                  </button>
                </>
              )}
            </div>
            {demo && detail && (
              <section className="wbProof">
                <h3>Same name, different segment</h3>
                <p>
                  Microsoft grouped commercial Microsoft 365 activities in
                  Productivity and Business Processes. The December 2024 filing
                  already shows the revised figures. The FY 2025 annual report
                  uses them alongside the new year.
                </p>
                <Sources sources={refs} />
              </section>
            )}
            {!demo && totals}
            <div
              aria-live="polite"
              ref={chart}
              tabIndex={-1}
              className="wbFocus"
            >
              <Highlight
                key={mode + idx}
                row={row}
                r={r}
                mode={mode}
                idx={idx}
              />
            </div>
            <div className="wbSheet">
              <div className="wbHead wbGrid">
                <span>{demo ? "Segment" : "Row label"}</span>
                {cols.map((c) => (
                  <span key={c}>{c}</span>
                ))}
                <span>Mixed</span>
                <span>{demo ? "Recast" : "Later basis"}</span>
              </div>
              {r.rows.map((v, i) => (
                <button
                  key={v.label}
                  className="wbGrid wbLine"
                  aria-pressed={idx === i}
                  onClick={() => {
                    choose(i);
                    const el = chart.current;
                    if (el && el.getBoundingClientRect().top < -20) {
                      el.focus({ preventScroll: true });
                      el.scrollIntoView({ block: "start" });
                    }
                  }}
                >
                  <b>{v.label}</b>
                  {v.cells.map((n, j) => (
                    <span key={j}>
                      <small>{cols[j]}</small>
                      {n?.text ?? "Missing"}
                    </span>
                  ))}
                  <span className="wbMixed">
                    <small>Mixed</small>
                    {v.mixed ?? "N/A"}
                  </span>
                  <span className="wbRevised">
                    <small>{demo ? "Recast" : "Later basis"}</small>
                    {v.revised ?? "N/A"}
                  </span>
                  {!demo && <em>{v.state}</em>}
                </button>
              ))}
            </div>
            {demo && totals}
            <p className="sub">
              Select a row to inspect its calculation. Mixed growth uses the
              original figure. The second calculation uses the baseline in the
              later report. Both use the same current amount.
            </p>
            {demo && (
              <p className="sub">
                This example uses three fixed Microsoft disclosures, separate
                from the two-company filing desk. You can paste new tables to
                test the same calculation.
              </p>
            )}
            <div role="status" className="wbNotice">
              {notice}
            </div>
          </>
        )}
      </div>
    </main>
  );
}
