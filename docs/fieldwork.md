# Private research release 1.3 · 20 December 2026

A partner receives an annual filing. Has the issuer changed the starting point for this year's growth? They need the old figure, the later comparator, the new amount and a way to check each one. In the synthetic example, a business reports 100, then shows 80 beside 95. The answer shifts from −5.00% to +18.75%. The tool should locate that discrepancy without a custom issuer parser. A real issuer may have changed its reporting perimeter, shares or classification. The numbers alone do not establish why.

The original [constitution](approved/constitution.md) remains in force. This is an independently usable step toward R2. The original R2 goal covers independently assessed events, disappearance, definitions, guidance and accounting assumptions. Multiple rows from one separation count as one economic event only if a reviewer establishes that link. Never count them as independent events by default.

## Acceptance before implementation

| ID | Starting state and action | Expected behavior | Check |
|---|---|---|---|
| F1 | Drop in a US SEC Companyfacts JSON with two 10-Ks and the three numbers above | Find the same-period change with no issuer-specific code, show both signed growth rates and drill through to both SEC accession indexes | Synthetic regression, exact numeric reference |
| F2 | Supply different dates, units, amendments, missing entries, ambiguous duplicates or invalid date order | Withhold the unsupported comparison and expose coverage. Repeat identical facts once. Keep negative/zero bases out of percentage growth. Never infer equivalence between two concept tags | Failure fixtures |
| F3 | Compare the frozen implementation with a separately written reference from real SEC inputs | Publish exact changes, controls, direction reversals, exclusions, misses, false alerts and a latest-document-only baseline. Keep four issuers out of tuning. Separate primary-document checks from agreement on the same source | Independent comparison, checksums, source audit |
| F4 | Open the offline desk, choose the annual scan, inspect a real row, filter and export | Show period, raw tag, units, filing dates, figures and linked sources. Keep imported data separate and local. Returning to the desk discards it. Date replay must hide this later evidence. Files are untrusted | Browser, source tests, download check |
| F5 | Open the J&J case and remove two growth contributions | Recalculate a residual from named products, link to evidence and give an observation that would weaken the thesis. Separate the issuer presentation from analyst scenarios | Arithmetic, source review, UI |
| F6 | Run a folder with valid and unreadable inputs | Produce an offline dated triage note with links and disclose partial work. Never overwrite or silently send | [Batch contract](daily.md) and CLI tests |
| F7 | Back up a journal, detect a bad archive and restore to a new directory | Preserve private decisions, prevent clobbering and fail closed on malformed or unsupported data | [Recovery contract](recovery.md) |
| F8 | Install a clean release and repeat the tests | Preserve the earlier desk, rebuild the exact offline file and reproduce the reported evaluation. Keep private data and raw originals outside the bundle | Automated runner, checksum and isolated startup |

## Tasks and study design

1. T34 (F1–F3) pin the 12-company panel and schema in [universe.md](universe.md). Preselect 8 development issuers and reserve AMZN, MSFT, GOOGL and NVDA as a whole-issuer check of this new algorithm. MSFT appeared in an earlier hand-built case. No claim that prior research was blind. Prepare the reference independently. Freeze the TypeScript scanner before opening results.
2. T35 (F1, F2, F6) write synthetic tests first. Read only twelve allowlisted US GAAP concepts in USD, shares or USD/shares. Keep exact decimal text, use integer arithmetic and reject invalid dates. Pair successive fiscal ends 350–380 days apart. Require 350–380 inclusive days per fiscal period, contiguous dates and increasing filing days. For each accession infer the current end from the latest qualifying annual fact before applying the reporting window. Require unique accession per fiscal end. Join on CIK, concept, unit, exact old start and end with the new period in the later accession. Exclude conflicting duplicates. Count exact numeric differences, even if small. This screen is deliberately more inclusive than the original watchlist's materiality rule.
3. T36 (F3, F5) score all numeric triplets for fiscal ends 2014–2025 filed through June 30, 2026. The current downloaded SEC feed is filtered by filed date. It is not an archived point-in-time feed. For other user-selected files use all available years. Compare a separate sample to the actual Inline XBRL statements. Tie disclosures to a concrete business question. Show both temporal scope and source limitations.
4. T37 (F4–F8) integrate the exact same scanner in the browser and folder tool. Package examples separately from user data. Validate the main research path, filters, import errors, clear, private exports, recoverability, earlier workflows and production artifacts. No hosting, messages, telemetry, public deployment or live trading.

### Extension after panel freeze

The held-out subset had only per-share and share-count reversals. Before checking another feed, select an external revenue-only challenge of eight separation years, with no replacements. Include an unresolved issuer in the denominator and score unsupported tag changes as abstentions. Do not modify the frozen scanner. Measure direction against independently read issuer sales, not solely another implementation of the same API. See [external study](../validation/external/).

F9 · On changing to the dollar filter, leave only USD comparisons. A year refers to the filing date of the later report. Empty cells, unchanged comparisons, numeric changes and actual reversals must be distinguishable. A coverage note explains missing data. T38 ties the typed engine to both the map and the exported row. Test that the packed map data round-trip, agree with the independent implementation and never leak private or stale records into the selected export.

### F10 · Read the fee line forward

When opening the one-page Kaspi note, an investor can distinguish the revised historical rate from the annual change in the accounting line. T39 extends the pinned K6 cell check to the three months ended September 30, 2026. Verify that the transaction and membership components sum separately in each year and that their differences explain the full increase. The broader accounting line must never substitute for the undisclosed fee numerator. In particular, avoid mixing reported currency and constant-currency volume growth.
