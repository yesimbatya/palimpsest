"use client";
import { useRef, useState, useEffect, useMemo } from "react";
import {
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  Check,
  ChevronRight,
  Download,
  Info,
  LockKeyhole,
  RotateCcw,
  Upload,
  X,
} from "lucide-react";
import {
  labels,
  filing,
  scan,
  parseCompany,
  type ScanRow,
  type ScanResult,
} from "./scan";
import {
  bridge,
  inspect,
  panel,
  groupRows,
  study,
  sources,
  unpackPanel,
  writeNote,
  dateLabel,
  type Mode,
} from "./annual";
import { handoffs, type Handoff } from "./handoffs";

const modes: [Mode, string][] = [
  ["all", "All metrics"],
  ["usd", "Dollar amounts"],
  ["shares", "EPS & shares"],
];
const external = { target: "_blank", rel: "noreferrer noopener" };
const join = (r: ScanRow) => r.ticker + "|" + r.next_accn + "|" + r.concept;
const fmt = (v: number) => v.toLocaleString("en-US");
const dollars = (v: number) =>
  (v < 0 ? "−" : v > 0 ? "+" : "") + "$" + fmt(Math.abs(v)) + "m";
function exact(x: string) {
  const [s, d] = x.split(".");
  return (
    (s.startsWith("-") ? "−" : "") +
    BigInt(s.replace("-", "")).toLocaleString("en-US") +
    (d ? "." + d : "")
  );
}
function amount(x: string, unit: string) {
  const [s, d] = x.split(".");
  const a = s.replace("-", "");
  if (d || a.length < 7 || unit === "USD/shares") return exact(x);
  const shift = a.length >= 10 ? 9 : 6;
  const part = a.slice(-shift).replace(/0+$/, "");
  if (part.length > 3) return exact(x);
  return (
    (s.startsWith("-") ? "−" : "") +
    exact(a.slice(0, -shift)) +
    (part ? "." + part : "") +
    (shift === 9 ? "bn" : "m")
  );
}
function anchor(url: string, title: string) {
  return (
    <a {...external} href={url}>
      {title} <ArrowUpRight aria-hidden />
    </a>
  );
}
type Save = (text: string, title: string) => void;
type Imported = { d: ScanResult; gaps: Handoff[] };
function Growth({ r }: { r: ScanRow }) {
  const sides = [r.mixed, r.revised];
  const vals = sides.map((x) =>
    x ? Number.parseFloat(x.replace("−", "-")) : 0,
  );
  const w = Math.max(...vals.map(Math.abs), 0.01);
  return (
    <div className="fsGrowth" aria-label="Growth compared with each baseline">
      {sides.map((v, i) => (
        <div key={i}>
          <span>{i ? "Later basis" : "Original basis"}</span>
          <div className="fsTrack" aria-hidden>
            <i
              style={{
                [vals[i] < 0 ? "right" : "left"]: "50%",
                width: (Math.abs(vals[i]) * 49) / w + "%",
              }}
            />
          </div>
          <b title={v || "Growth requires a positive baseline"}>{v || "N/A"}</b>
        </div>
      ))}
      {sides.includes(null) && (
        <small>Growth is unavailable for a zero or negative base.</small>
      )}
    </div>
  );
}

function Reading({
  r,
  custom,
  open,
  save,
}: {
  r: ScanRow;
  custom: boolean;
  open: () => void;
  save: Save;
}) {
  const { original, later, checked, additional } = sources(r, custom);
  const keycase = inspect(r, custom);
  const perShare = r.unit !== "USD";
  const kind = r.reversal
    ? "Direction reversed"
    : r.changed
      ? "Baseline changed"
      : "Same baseline";
  return (
    <>
      <div className="fsGrowthWrap">
        <div className="fsContext">
          <b>{kind}</b>
          <span>Year over year</span>
        </div>
        <Growth r={r} />
      </div>
      <div className="fsNumbers">
        {[
          [r.original, "Original", r.end],
          [r.prior, "Later filing", r.end],
          [r.current, "New amount", r.next_end],
        ].map(([n, k, d]) => (
          <div key={k}>
            <span>{k}</span>
            <strong title={exact(n)}>{amount(n, r.unit)}</strong>
            <small title={"Period ended " + d}>
              {keycase ? (d === r.end ? "FY 2022" : "FY 2023") : d}
            </small>
          </div>
        ))}
      </div>
      <div className="fsExplain">
        {keycase ? (
          <>
            <p>
              J&amp;J moved <b>$14.953bn</b> of Consumer Health sales out of
              continuing operations after separating Kenvue. The same FY 2022
              now has two starting figures.
            </p>
            <button className="solid" onClick={open}>
              Investigate medicine growth <ArrowRight />
            </button>
          </>
        ) : (
          <p>
            {!r.changed
              ? "Both filings show the same amount for the earlier period. Changes in definitions can still matter."
              : perShare
                ? "Check the share count and any split adjustment before interpreting this difference. The figures alone cannot identify its cause."
                : "Check for discontinued operations, reclassification and changes in reporting scope. Matching tags alone cannot explain this difference."}
          </p>
        )}
      </div>
      <details className="fsDisclosure">
        <summary>
          Figures &amp; calculation <ChevronRight />
        </summary>
        <p>
          US GAAP · {r.concept} · {r.unit}
        </p>
        <p>
          From {r.start} to {r.end}
          <br />
          Then {r.next_start} to {r.next_end}
        </p>
        {[r.original, r.prior].map((v, i) => (
          <p key={i}>
            {i ? "Later" : "Original"} basis
            <br />
            {[r.mixed, r.revised][i]
              ? exact(r.current) +
                " ÷ " +
                exact(v) +
                " − 1 = " +
                [r.mixed, r.revised][i]
              : "Percentage unavailable"}
          </p>
        ))}
        <p>
          Exact changes can include rounding or tagging differences. Read both
          statements before changing an assumption.
        </p>
      </details>
      <div className="fsSourceLine">
        {checked ? (
          <>
            <Check /> All three figures matched the filed statements
          </>
        ) : custom ? (
          "Your file · verify against the SEC indexes"
        ) : (
          "SEC Companyfacts · check the original reports"
        )}
      </div>
      <div className="fsSourceLinks">
        {anchor(original, dateLabel(r.filed))}
        {anchor(later, dateLabel(r.next_filed))}
        {additional && anchor(additional, "Exhibit")}
        <button
          className="link"
          onClick={() =>
            save(
              writeNote(r, custom),
              r.ticker + "-" + r.next_end + "-" + r.concept,
            )
          }
        >
          {" "}
          <Download /> Export note
        </button>
      </div>
    </>
  );
}

function Thesis({
  back,
  r,
  save,
}: {
  back: () => void;
  r: ScanRow;
  save: Save;
}) {
  const [ex, setEx] = useState(false),
    [fx, setFx] = useState(false);
  const periods = [bridge(false, fx, ex), bridge(true, fx, ex)];
  useEffect(() => {
    window.scrollTo(0, 0);
    document.getElementById("jnjHeadline")?.focus({ preventScroll: true });
  }, []);
  const note = () =>
    save(
      writeNote(r, false) +
        "## Selected scenario\n\n" +
        (fx ? "Estimated at operating growth rates" : "Reported dollars") +
        (ex
          ? " without DARZALEX, CAPLYTA and TREMFYA"
          : " without DARZALEX and CAPLYTA") +
        ". Amounts in USD millions.\n\n" +
        periods
          .map(
            (v, i) =>
              (i ? "Q1 2026" : "FY 2025") +
              " · " +
              v.formula +
              " ≈ " +
              v.residual,
          )
          .join("\n\n"),
      "JNJ-research-note",
    );
  return (
    <section className="fsThesis">
      <div className="fsFlex">
        <button className="link" onClick={back}>
          <ArrowLeft /> Back to scan
        </button>
        <button className="outline" onClick={note}>
          <Download /> Export analysis
        </button>
      </div>
      <div className="fsKicker">
        Johnson &amp; Johnson &nbsp; / &nbsp; Research note &nbsp; · &nbsp; 30
        June 2026
      </div>
      <h1 tabIndex={-1} id="jnjHeadline">
        What replaced lost STELARA sales?
      </h1>
      <p className="fsLead">
        The Kenvue separation explains the apparent decline in company sales.
        The next question is whether J&amp;J can replace lost drug sales as
        competition increases.
      </p>
      <div className="fsPaper">
        <div className="fsLeftNote">
          <h2>Test the rest of the portfolio</h2>
          <p>
            In 2025, sales of Innovative Medicine rose $3,437m. Growth from
            DARZALEX and newly acquired CAPLYTA accounted for{" "}
            <strong>98.4%</strong> of that net increase.
          </p>
          <p>
            Other medicines added $4,339m before a $4,283m drop in STELARA. The
            difference was just <b>$56m</b>.
          </p>
          <div className="fsControls">
            <label>
              <input
                type="checkbox"
                checked={fx}
                onChange={(e) => setFx(e.target.checked)}
              />{" "}
              Remove currency effects <small>Estimate</small>
            </label>
            <label>
              <input
                type="checkbox"
                checked={ex}
                onChange={(e) => setEx(e.target.checked)}
              />{" "}
              Also exclude TREMFYA growth
            </label>
          </div>
          <small>
            All figures compare sales with the same period a year earlier.
            CAPLYTA joined J&amp;J on 2 April 2025, so both prior periods have
            zero J&amp;J sales for that drug.
          </small>
        </div>
        <div className="fsBridge" aria-live="polite">
          <h2>Remaining sales growth</h2>
          <p>
            {fx ? "Estimated at operating growth rates" : "Reported change"} ·
            USD millions
          </p>
          <div className="fsTotals">
            {periods.map((v, i) => (
              <div key={i}>
                <span>{i ? "Q1 2026" : "FY 2025"}</span>
                <strong className={v.residual < 0 ? "down" : ""}>
                  {dollars(v.residual)}
                </strong>
              </div>
            ))}
          </div>
          <div className="fsMath">
            <div className="fsMathHead">
              <span>USD m</span>
              <b>FY 2025</b>
              <b>Q1 2026</b>
            </div>
            {(
              [
                ["Innovative Medicine", "total"],
                ["Less DARZALEX", "darzalex"],
                ["Less CAPLYTA", "caplyta"],
                ...(ex ? [["Less TREMFYA", "tremfya"]] : []),
                ["Remaining growth", "residual"],
              ] as [
                string,
                "total" | "darzalex" | "caplyta" | "tremfya" | "residual",
              ][]
            ).map(([name, k]) => (
              <div key={k}>
                <span>{name}</span>
                {periods.map((v, i) => (
                  <b key={i}>
                    {fmt(v[k] * (name.startsWith("Less") ? -1 : 1)).replace(
                      "-",
                      "−",
                    )}
                  </b>
                ))}
              </div>
            ))}
          </div>
          <details className="fsDisclosure">
            <summary>
              Show calculation <ChevronRight />
            </summary>
            {periods.map((v, i) => (
              <p key={i}>
                {i ? "Q1 2026" : "FY 2025"} · {v.formula} ≈ {fmt(v.residual)}
              </p>
            ))}
            {fx && (
              <p>
                Prior-year sales times the issuer’s rounded operating growth
                rates. CAPLYTA uses US sales. Components round separately.
              </p>
            )}
          </details>
        </div>
      </div>
      <div className="fsJudgment" aria-live="polite">
        <h2>
          {ex
            ? "Without TREMFYA, both periods decline."
            : fx
              ? "Currency changes the answer in 2025."
              : "Growth broadened in the next quarter."}
        </h2>
        <p>
          {ex
            ? "One product more than explains the positive result outside DARZALEX and CAPLYTA in the later quarter."
            : fx
              ? "The 2025 residual turns negative. The first quarter of 2026 remains positive even after the estimated currency benefit is removed."
              : "The rest of the portfolio contributed 35.8% of net growth in the first quarter, up from 1.6% for the full year. One quarter is a limited test."}{" "}
          I would reconsider concentration risk if the rest supplied a majority
          of a full year’s increase and still grew without TREMFYA and currency
          effects.
        </p>
        <p>{study.limit}</p>
      </div>
      <div className="fsRefs">
        <h2>Evidence</h2>
        {[...study.sources, study.quarter.source].map((s, i) => (
          <div key={s.accn}>
            {anchor(s.url, i === 4 ? "Q1 2026 10-Q" : "FY " + s.year + " 10-K")}
            <span>{s.locator}</span>
          </div>
        ))}
      </div>
    </section>
  );
}
function initial(data: ScanResult[], mode: Mode) {
  const rows = groupRows(data, mode).flatMap((g) =>
    Object.values(g.years).flat(),
  );
  return (
    rows.find((r) => inspect(r, false)) ??
    rows.find((r) => r.reversal) ??
    rows.find((r) => r.changed) ??
    rows[0]
  );
}
export default function Annual({ save }: { save: Save }) {
  const [custom, customize] = useState<Imported | null>(null);
  const [mode, setMode] = useState<Mode>("all");
  const [pick, setPick] = useState<ScanRow | undefined>(() =>
    initial(panel, "all"),
  );
  const [problem, setProblem] = useState(""),
    [expanded, setExpanded] = useState(false),
    [reading, setReading] = useState(false),
    [showGuide, guide] = useState(false);
  const input = useRef<HTMLInputElement>(null),
    ticket = useRef(0);
  const data = useMemo(() => (custom ? [custom.d] : panel), [custom]);
  const groups = useMemo(() => groupRows(data, mode), [data, mode]);
  const years = Array.from(
    new Set(groups.flatMap((g) => Object.keys(g.years))),
  ).sort();
  const rows = groups.flatMap((g) => Object.values(g.years).flat());
  const matches = rows.filter((r) => r.changed),
    flips = matches.filter((r) => r.reversal);
  const selected =
    (pick && rows.find((r) => join(r) === join(pick))) || rows[0];
  const year = selected?.next_filed.slice(0, 4);
  const possible =
    groups.find((g) => g.ticker === selected?.ticker)?.years[year ?? ""] ?? [];
  const [active, setActive] = useState(false);
  const gaps = useMemo(
    () =>
      custom
        ? [{ name: custom.d.ticker, cik: custom.d.cik, items: custom.gaps }]
        : unpackPanel().map((v) => ({
            name: v.ticker,
            cik: v.cik,
            items: handoffs(v),
          })),
    [custom],
  );
  const count = gaps.reduce((n, g) => n + g.items.length, 0);
  const cursor = selected ? flips.indexOf(selected) : -1;
  function moveFlip(by: number) {
    const i = cursor < 0 && by < 0 ? 0 : cursor;
    setPick(flips[(i + by + flips.length) % flips.length]);
  }
  const grid = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const node = grid.current?.querySelector<HTMLButtonElement>(
      'button[aria-pressed="true"]',
    );
    const rail = grid.current?.parentElement;
    if (node && rail) {
      const cell = node.getBoundingClientRect(),
        rect = rail.getBoundingClientRect();
      if (cell.left < rect.left + 52 || cell.right > rect.right - 4)
        rail.scrollLeft += cell.left - rect.left - rail.clientWidth / 2;
    }
  }, [selected, expanded]);
  function navigate(
    e: React.KeyboardEvent<HTMLButtonElement>,
    g: number,
    y: number,
  ) {
    const delta: Record<string, number[]> = {
      ArrowUp: [-1, 0],
      ArrowDown: [1, 0],
      ArrowLeft: [0, -1],
      ArrowRight: [0, 1],
    };
    if (!Object.hasOwn(delta, e.key)) return;
    e.preventDefault();
    const [dx, dy] = delta[e.key];
    for (
      let i = g + dx, j = y + dy;
      i >= 0 && i < groups.length && j >= 0 && j < years.length;
      i += dx, j += dy
    ) {
      const rows = groups[i].years[years[j]];
      if (!rows) continue;
      setPick(rows[0]);
      document.getElementById("cell-" + i + "-" + j)?.focus();
      return;
    }
  }
  const focus = (id: string) =>
    requestAnimationFrame(() => {
      const el = document.getElementById(id);
      el?.focus({ preventScroll: true });
      if (window.innerWidth < 1010) el?.scrollIntoView({ block: "start" });
    });
  useEffect(() => {
    document.getElementById("scan-title")?.focus({ preventScroll: true });
    return () => {
      ticket.current++;
    };
  }, []);
  function choose(row: ScanRow) {
    setPick(row);
    if (window.innerWidth < 1010) focus("selected-pair");
  }
  function switchMode(m: Mode) {
    setMode(m);
    setPick(initial(data, m));
  }
  function replace(item: Imported | null) {
    customize(item);
    setProblem("");
    setMode("all");
    setPick(initial(item ? [item.d] : panel, "all"));
    guide(false);
  }
  async function loadFile(file?: File) {
    if (!file) return;
    const id = ++ticket.current;
    setReading(true);
    setProblem("");
    try {
      if (file.size > 25 * 1024 * 1024)
        throw Error("Choose a JSON file up to 25 MiB.");
      const text = await file.text();
      if (id !== ticket.current) return;
      const source = parseCompany(text);
      const d = scan(source);
      replace({ d, gaps: handoffs(source) });
    } catch (e) {
      if (id === ticket.current)
        setProblem(
          e instanceof Error ? e.message : "Unable to read this file.",
        );
    } finally {
      if (id === ticket.current) setReading(false);
    }
  }
  if (expanded && selected && !custom && inspect(selected, false))
    return (
      <main className="fsRoot">
        <Thesis
          r={selected}
          save={save}
          back={() => {
            setExpanded(false);
            window.scrollTo(0, 0);
            focus("selected-pair");
          }}
        />
      </main>
    );
  return (
    <main
      className={"fsRoot" + (active ? " drag" : "")}
      onDragOver={(e) => {
        e.preventDefault();
        setActive(true);
      }}
      onDragLeave={(e) => {
        if (
          !(e.relatedTarget instanceof Node) ||
          !e.currentTarget.contains(e.relatedTarget)
        )
          setActive(false);
      }}
      onDrop={(e) => {
        e.preventDefault();
        setActive(false);
        if (e.dataTransfer.files.length !== 1)
          setProblem("Drop one Companyfacts JSON file at a time.");
        else void loadFile(e.dataTransfer.files[0]);
      }}
    >
      <div className="fsTop">
        <div>
          <div className="fsKicker">
            {custom
              ? "Local file · unverified"
              : "SEC Companyfacts   /   Annual reports"}
          </div>
          <h1 id="scan-title" tabIndex={-1}>
            {custom ? custom.d.entityName : "Filing scanner"}
          </h1>
          <p>
            {custom
              ? "This file stays in this view. Returning to the desk clears it."
              : "Find where a later 10-K changed the prior year’s numbers."}
          </p>
        </div>
        <div className="fsButtons">
          <input
            ref={input}
            type="file"
            hidden
            accept=".json,application/json"
            aria-label="Companyfacts JSON"
            onChange={(e) => {
              void loadFile(e.target.files?.[0]);
              e.target.value = "";
            }}
          />
          {custom ? (
            <button
              className="outline"
              onClick={() => {
                ticket.current++;
                setReading(false);
                replace(null);
              }}
            >
              <RotateCcw /> Clear file
            </button>
          ) : (
            <button
              className="outline"
              aria-expanded={showGuide}
              onClick={() => guide((v) => !v)}
            >
              <Info /> How it works
            </button>
          )}
          <button
            className="solid"
            disabled={reading}
            onClick={() => input.current?.click()}
          >
            <Upload />
            {reading ? "Reading…" : "Open SEC file"}
          </button>
        </div>
      </div>
      {problem && (
        <div role="alert" className="fsError">
          {problem} The previous results are still shown.
          <button
            className="icon"
            aria-label="Dismiss"
            onClick={() => setProblem("")}
          >
            <X />
          </button>
        </div>
      )}
      {showGuide && (
        <div className="fsGuide">
          <h2>How to read the scan</h2>
          <p>
            Each cell groups comparisons by the year the later 10-K was{" "}
            <b>filed</b>. Both reports must contain the same US GAAP tag, unit
            and fiscal period. Select a cell and then a metric to inspect the
            two baselines. Differences can reflect scope, splits, tagging or
            rounding.
          </p>
          <p>
            To try another issuer, save its{" "}
            {anchor(
              "https://data.sec.gov/api/xbrl/companyfacts/CIK0000200406.json",
              "Companyfacts JSON",
            )}{" "}
            with its own ten-digit CIK. Choose <b>Open SEC file</b> or drag a
            single JSON file here. The example opens J&amp;J. The file stays in
            this tab. Raw uploads use the full available history.
          </p>
          <p>
            Supported scope · Annual US GAAP 10-Ks, 12 tags, 350–380 day
            periods, USD, shares and USD per share. No quarterly forms, issuer
            extensions or amended reports. A blank cell does not establish that
            figures stayed the same.
          </p>
        </div>
      )}
      <div className="fsLayout">
        <section className="fsMap">
          <div className="fsFilter" role="group" aria-label="Metric family">
            {modes.map(([m, label]) => (
              <button
                key={m}
                aria-pressed={m === mode}
                onClick={() => switchMode(m)}
              >
                {label}
              </button>
            ))}
          </div>
          <div className="fsStats" aria-live="polite">
            {[
              [rows.length, "Compared"],
              [matches.length, "Changed"],
              [flips.length, "Direction flips"],
            ].map(([n, label]) => (
              <div key={label}>
                <b>{n}</b>
                <span>{label}</span>
              </div>
            ))}
          </div>
          {years.length > 0 ? (
            <>
              <div className="fsGridHead">
                <h2>Changes by filing year</h2>
                <small>
                  {custom
                    ? "CIK " + custom.d.cik
                    : "12 companies · 143 filings"}
                </small>
              </div>
              <div className="fsScroll">
                <div
                  className="fsMatrix"
                  ref={grid}
                  role="group"
                  aria-label="Filing years. Use arrow keys to explore."
                  style={{
                    ["--ny" as string]: years.length,
                    gridTemplateColumns:
                      "minmax(54px,1.8fr) repeat(" +
                      years.length +
                      ",minmax(24px,1fr))",
                  }}
                >
                  <span />
                  {years.map((y) => (
                    <span key={y} className="fsYear">
                      ’{y.slice(-2)}
                    </span>
                  ))}
                  {groups.map((g, i) => (
                    <div className="fsGridRow" key={g.cik}>
                      <span
                        title={g.entityName}
                        className={
                          selected?.ticker === g.ticker ? "chosen" : ""
                        }
                      >
                        {custom ? "File" : g.ticker}
                      </span>
                      {years.map((y, j) => {
                        const entries = g.years[y];
                        if (!entries?.length)
                          return (
                            <span
                              key={y}
                              className="noData"
                              aria-label="No matching data"
                            >
                              –
                            </span>
                          );
                        const changes = entries.filter((r) => r.changed).length,
                          flip = entries.filter((r) => r.reversal).length;
                        const desc =
                          g.ticker +
                          " · " +
                          y +
                          " · " +
                          changes +
                          " changed of " +
                          entries.length +
                          " · " +
                          flip +
                          " direction flips";
                        return (
                          <button
                            key={y}
                            className={
                              flip ? "flipped" : changes ? "changed" : ""
                            }
                            id={"cell-" + i + "-" + j}
                            tabIndex={
                              selected?.ticker === g.ticker && y === year
                                ? 0
                                : -1
                            }
                            onKeyDown={(e) => navigate(e, i, j)}
                            aria-label={desc}
                            title={desc}
                            aria-pressed={
                              selected?.ticker === g.ticker && y === year
                            }
                            onClick={() => choose(entries[0])}
                          >
                            {changes || <span className="fsDot" />}
                          </button>
                        );
                      })}
                    </div>
                  ))}
                </div>
              </div>
              <div className="fsLegend">
                <span>
                  <i className="flipped" />
                  Includes a flip
                </span>
                <span>
                  <i className="changed" />
                  Changed
                </span>
                <span>
                  <i />
                  Unchanged
                </span>
                <span>– &nbsp; No match</span>
              </div>
              <small className="fsHint">
                Numbers count changed metrics. Select a cell or use the arrow
                keys.
              </small>
            </>
          ) : (
            <div className="fsEmpty">
              <b>No comparable rows in this view</b>
              <p>
                Check the selected units and filing coverage. Missing
                comparisons do not mean the figures stayed the same.
              </p>
            </div>
          )}
          <details className="fsDisclosure fsCoverage">
            <summary>
              Coverage &amp; limitations <ChevronRight />
            </summary>
            <p>
              {custom
                ? "All fiscal years available in your file. Identity and contents are unverified."
                : "FY ends in 2014–2025 and filings through 30 June 2026. The panel uses selected standardized disclosures from a later SEC feed."}{" "}
              Counts below include all metric families.
            </p>
            <p>
              {data.reduce((s, g) => s + g.filings, 0)} unique eligible filings
              · {data.reduce((s, g) => s + g.skipped, 0)} incomplete comparisons
              or transitions · {data.reduce((s, g) => s + g.conflicts, 0)}{" "}
              conflicts
              {custom
                ? " · " +
                  custom.d.ignored +
                  " ignored observations in selected tags"
                : ""}
              .
            </p>
            <p>
              Only annual 10-K pairs with the same tag, period and unit qualify.
              Missing metrics, changed names and rounding need review. A single
              corporate event can affect many rows.
            </p>
            {!custom && (
              <p>
                The 111 changed figures appear in 32 filing pairs. A separate
                check matched 238 comparisons to the original statements. This
                sample cannot establish a general success rate.
              </p>
            )}
          </details>
          {count > 0 && (
            <details
              className="fsDisclosure"
              key={custom?.d.cik || "sample"}
              open={!!custom}
            >
              <summary>
                Review {count} possible revenue tag{" "}
                {count === 1 ? "change" : "changes"} <ChevronRight />
              </summary>
              <p>
                These signals are separate from the numeric totals. Check both
                filings before treating different tags as the same measure.
              </p>
              {gaps.flatMap((g) =>
                g.items.map((v) => (
                  <p key={g.cik + v.next_accn}>
                    {g.name} · {v.end} · {anchor(filing(g.cik, v.accn), v.from)}{" "}
                    → {anchor(filing(g.cik, v.next_accn), v.to)}
                  </p>
                )),
              )}
            </details>
          )}
        </section>
        {selected && (
          <section className="fsInspector" id="selected-pair" tabIndex={-1}>
            <div className="fsFlex">
              <span className="fsTag">
                {custom ? "User file" : selected.ticker} <span>/</span> Filed{" "}
                {year}
              </span>
              {flips.length > 0 && (
                <div className="fsJump">
                  <button
                    aria-label="Previous reversal"
                    title="Previous reversal"
                    onClick={() => moveFlip(-1)}
                  >
                    <ArrowLeft />
                  </button>
                  <span>
                    {cursor < 0
                      ? flips.length + " flips"
                      : "Flip " + (cursor + 1) + " of " + flips.length}
                  </span>
                  <button
                    aria-label="Next reversal"
                    title="Next reversal"
                    onClick={() => moveFlip(1)}
                  >
                    <ArrowRight />
                  </button>
                </div>
              )}
            </div>
            <div className="fsFlex">
              <h2 aria-live="polite">
                {groups.find((g) => g.ticker === selected.ticker)?.entityName}
              </h2>
              <span className="fsUnit">
                {selected.unit === "USD/shares"
                  ? "USD per share"
                  : selected.unit}
              </span>
            </div>
            <select
              value={join(selected)}
              aria-label="Select metric"
              onChange={(e) =>
                setPick(possible.find((r) => join(r) === e.target.value))
              }
            >
              {possible.map((r) => (
                <option value={join(r)} key={join(r)}>
                  {labels[r.concept]}
                  {r.reversal
                    ? " · Flip"
                    : r.changed
                      ? " · Changed"
                      : " · Unchanged"}
                  {possible.some(
                    (item) => item !== r && item.concept === r.concept,
                  )
                    ? " · " + r.next_end
                    : ""}
                </option>
              ))}
            </select>
            <Reading
              key={join(selected)}
              r={selected}
              custom={!!custom}
              open={() => setExpanded(true)}
              save={save}
            />
            <button
              className="link fsBack"
              onClick={() =>
                document
                  .querySelector<HTMLButtonElement>(
                    ".fsMatrix button[aria-pressed=true]",
                  )
                  ?.focus()
              }
            >
              <ArrowLeft /> Back to grid
            </button>
          </section>
        )}
      </div>
      <div className="fsFoot">
        <span>
          <LockKeyhole /> Files stay in this tab
        </span>
        <span>
          {custom
            ? "User-supplied figures"
            : "Public filings through 30 Jun 2026"}
        </span>
      </div>
    </main>
  );
}
