import React from "react";
import { ChevronDown, BookOpen } from "lucide-react";
import annex from "../../data/kaspi-annex.json";
import { Sources } from "./Workbench";
import type { Finding } from "./Desk";
const [s] = annex.sources;
const bn = (x: number) => (x / 1000).toFixed(3);
export function annexText() {
  return [
    "",
    "## Supplement · 12 November 2026 · outside the replay collection",
    "Both interim statements show ₸" +
      bn(s.fees) +
      "bn in Q3 2025 Payments fee revenue. The transaction and membership components sum to that total. The accounting line is broader than the numerator implied by either take rate.",
    "Holding the first implied numerator fixed, ₸126.44bn ÷ ₸12,300bn rounds to 1.03%. A larger denominator could reproduce the later figure. This does not establish what caused the change.",
    "Question for management — Which fees and payment volumes were included in each version of the quarter?",
    ...annex.sources.map(
      (x) =>
        "[" +
        x.id +
        " · " +
        x.title +
        "](" +
        x.url +
        ") · " +
        x.locator +
        " · " +
        x.available,
    ),
    "",
  ].join("\n\n");
}
export function Annex({ f }: { f: Finding }) {
  return (
    <details className="annex">
      <summary>
        <BookOpen /> Check against ₸{bn(s.fees)}bn in reported fees{" "}
        <ChevronDown />
      </summary>
      <div>
        <div className="eyebrow">
          Accounting check · 12 Nov 2026 · outside replay
        </div>
        <p>
          Both sets of interim statements show the same Q3 2025 Payments fee
          revenue. That broader accounting line sits above both estimates, even
          allowing for rounding.
        </p>
        <div className="wbMono">
          ₸{bn(s.transaction)}bn transaction + ₸{bn(s.membership)}bn membership
          = ₸{bn(s.fees)}bn
        </div>
        <p>
          <b>Could the denominator explain the revision?</b> Hold the first
          implied amount fixed and divide it by the later volume. ₸126.44bn ÷
          ₸12,300bn rounds to 1.03%. That reproduces the printed rate, but does
          not prove the cause.
        </p>
        <p>
          The{" "}
          <a
            href={f.evidence.find((x) => x.source_id === "K2")?.url}
            target="_blank"
            rel="noreferrer"
          >
            annual report, p. 91, note 4
          </a>{" "}
          specifies which fees count. A quarterly breakdown would show whether
          the eligible fees changed too.
        </p>
        <Sources sources={annex.sources} />
      </div>
    </details>
  );
}
