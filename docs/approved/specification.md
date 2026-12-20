# Product specification  /  0.1

**State — proposed.** The acceptance annex is part of this contract. All behaviors below describe future work.

## User and job

A partner at a small, concentrated investment firm already has a view on a business. A new disclosure arrives. Before changing the underwriting, the partner needs to decide whether a key metric moved, its definition changed, or both. The costliest failure is a confident comparison between incompatible figures.

**The first question to answer** is whether Kaspi's latest Payments take rate establishes a deterioration in merchant pricing power. The second case, MercadoLibre, tests whether the same machinery can recognize a change the issuer explicitly explains.

## Review experience

The default screen shows a dated inbox with one row per material reporting change, a separate queue for missing evidence and a coverage count. A partner selects Kaspi and sees both versions of Q3 2025, alongside Q3 2026. Selecting a value opens the relevant passage, table or chart with its date, unit, definition and original link. A comparison shows the alternative arithmetic and identifies the issuer's current baseline.

Moving the cutoff back before the later disclosure removes all later observations, reasons, review decisions and even counts. Moving it forward restores the evidence. The analyst records a disposition and downloads a note that another person can check independently. No setup is required to replay the bundled public examples.

## R1 requirements

| ID | User story and required result |
|---|---|
| R01 | As a partner, I can refresh a two-company watchlist or import a saved source package. I see source coverage, failures and last successful refresh per issuer. A duplicate refresh creates no duplicate observations. |
| R02 | As a researcher, I can inspect the original and every later value for the same period. Each value retains source location, release time, units, precision, definition and scope, including unknown scope. |
| R03 | As an analyst, I can distinguish a changed historical value from an ordinary new quarter. The tool checks period, scale, sign, currency, segment and definition. It flags incompatible data even when the headline labels match. |
| R04 | As a partner, I see the reported and alternative calculations side by side. The latest issuer comparator is labeled. Mixed-basis arithmetic carries a warning and cannot become the default growth series. Show the economic consequence before technical detail. |
| R05 | As a skeptical reader, I can distinguish observed facts, computed implications, issuer explanations and hypotheses. Each finding states the strongest alternative and one piece of missing evidence that could resolve it. The model can abstain. |
| R06 | As a reviewer, I can replay only the information available at a selected instant in the covered corpus. Returning to the same cutoff and source set reproduces the same evidence and math. |
| R07 | As an investor, I can save a thesis question, link a finding and assess it as supporting, weakening or inconclusive with a reason. No automated thesis change. A later revision reopens review without deleting earlier notes. |
| R08 | As a partner, I can export a dated Markdown note with original links, excerpts or locators, calculations, qualified conclusion, uncertainty, coverage limitations and next question. Private notes are excluded unless deliberately included. |
| R09 | As a time-constrained user, I can open a source in two actions from the inbox, operate the replay by keyboard, read it on a phone and distinguish states without color. A fresh demo of public filings must run from a saved evidence set with no API key. |
| R10 | As a technical reviewer, I can rerun a documented evaluation that reports misses, false alarms, coverage, source accuracy and timing. The report separates design examples, unseen sources and synthetic failures. |

## First-release source scope

Cover Kaspi Payments take rate and total payment value, and MercadoLibre total payment volume. Begin with K1–K4 and M1–M2 in evidence.md. For the pilot, extend the same metrics across available reporting periods. Cross-company values never substitute for one another. Other metrics and unrecognized layouts enter a review queue.

## Clarification record

These proposed defaults are part of the approval decision. They resolve the following ambiguities without claiming to know a particular investor's internal practices.

| Question | Proposed answer |
|---|---|
| What is material? | Retain all differences. Surface an inbox finding for a changed historical rate of at least 3 bp, a relative change of at least 1% in an amount, or a documented definition or scope change of any size. Group related observations by disclosure, metric family and reporting change. These are adjustable triage rules. |
| Which comparisons count? | Match issuer, metric family and exact fiscal period first. Record all basis differences. Never silently merge different durations, segments, currencies or consolidation scopes. Compare a recast against a new period only when the issuer presents that comparator or an analyst documents a supported bridge. |
| What if the same value looks different? | Normalize compatible units. Treat differences consistent with displayed rounding as possible rounding. Disclose precision and suppress a high-priority numeric alert unless an independent definition change is documented. |
| What if data are missing? | A missing metric is a coverage question. A missing document is a source failure. An unsupported format needs review. None proves a discontinued KPI, zero value, or economic deterioration. |
| What time controls replay? | Use the verified public availability of each source in UTC. A date-only release appears after the end of that date in its verified source timezone. Unknown availability stays out of historical replay. The system can only describe the documents covered. |
| What if two documents disagree? | Preserve both. Show document-specific provenance. Do not assume the later release is an error correction. An explicit issuer reconciliation resolves the cause only for the periods and scope it covers. |
| What if the model fails? | The analysis and provenance views remain usable. Mark agent output unavailable or rejected. Never pass a canned interpretation off as a live response. |
| What is enough AI? | R1 includes an evidence-bound investigation assistant. It must be demonstrated on a real model before claiming live AI operation. An offline replay of a captured response is labeled. Mock responses are restricted to tests. |
| What if no news arrives? | Show a dated, complete scan with no qualifying changes only when every required source and supported metric was checked successfully. Show an empty watchlist separately. |
| What is the deliverable? | A private, runnable research tool, reviewable source, evidence manifest, benchmark report and short demonstration. Public release, external accounts and sending an application remain separate decisions. |

## Sequencing beyond R1

- **R2, wider coverage.** Expand to at least 50 independently checked historical change events across 8–12 issuers, with additional unchanged periods. Add disappearing metrics and revisions to definitions, guidance and accounting assumptions. Evaluate held-out issuers separately.
- **R3, investment process.** Track management commitments with dated horizons, compare them with outcomes, and ingest competitor and regulatory evidence. Add multiple competing thesis hypotheses, each with a disconfirming observation. Require an explicit analyst review for any update.
- **Excluded throughout.** Trade signals, portfolio execution, unsupported accusations, unauthorized transcript redistribution and claims of knowing an investor's holdings.

## Approval scope

Approve R1 as a private build. R2 and R3 remain planned extensions with their own specification and validation work. The approved baseline must identify any edits to these defaults before implementation begins.
