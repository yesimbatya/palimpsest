# Palimpsest R1.2 · 18 December 2026

**140 automated tests passed, 0 failed, 1 optional browser test skipped.** Python ran 116 cases including the skip. Node passed 25 of 25. The [test log](checks-r12.txt) includes the production build, TypeScript check and isolated server smoke test. The [requirements](workbench.md) record what each check is meant to establish.

## What changed for an analyst

- **Kaspi.** A 5 bp alert fires against the originally reported figure and stays quiet against the later baseline. The accounting check tests whether a different volume alone could produce the revised rate after rounding. It could. Reconciling the numerator still requires a bridge between the broader fee line and the narrower take-rate definition. The [two interim statements](kaspi-annex.md) leave the original question open.
- **Microsoft.** The [segment reconciliation](msft.md) corrects a misleading decline. Operating income rose 17.92% on the recast basis, while operating margin fell about 127 bp. The two cost ratios show how much of the gross margin pressure lower operating expenses as a share of revenue absorbed.
- **Your own spreadsheet.** The analyst controls the source ranges, unit and periods. The comparison flags changes, rounding ambiguity, unmatched rows and totals that do not add up. It cannot infer whether a business changed its accounting policy. The [Twitter exercise](../validation/twitter/README.md) includes a count that changed and an unchanged control.

## Verification record

| Requirement | Observed result |
|---|---|
| W1 · T30, T32 | Verified 24 Microsoft values plus 8 cross-checks from the recast exhibit. In Chromium, Intelligent Cloud operating income showed −10.07% and +17.92%. Switching to revenue showed +0.86% and +21.50%. The margin calculation showed 43.23% and 41.96%. |
| W2 · T31 | Pasted tables matched reordered labels and exposed opposite growth directions. The automated suite included 1,000 generated comparisons against separate rational arithmetic and a reversed 250-row table. |
| W3 · T31 | Duplicate labels blocked comparison. A broken total produced a warning. Twitter usage growth showed 15.08% and 15.89%, while GAAP revenue growth remained 15.92% under both comparisons. |
| W4 · T32 | Checked downloaded files for synthetic private values. Custom rows appeared only in their own report. The default filing note excluded the private review. Opting in included that review without the pasted data. Cancel preserved the previous result, clear reset it, and closing the review panel preserved the draft. |
| W5 · T30 | Matched both fee statements. Verified the November 12 supplement was absent from the November 9 replay export. The product mix explanation concerns the annual decline. The prior-year revision remains unresolved. |
| W6 · T32 | Chromium searches returned 8 Kaspi sources, 2 for Kaspi with 1.03% and 2 for MercadoLibre. Checked evidence, the 5 bp and 2 bp scenarios, keyboard timeline navigation, hidden reviews and return to the current view. Inspected layouts at 320, 375, 390, 768 and 1280 CSS pixels. Corrected an overlapping MercadoLibre label and an outdated Microsoft heading. |
| W7 · T33 | Decoded snapshots matched every source snapshot. Rebuilding twice produced identical standalone files. A clean server workspace served 9 assets with 5 findings and no saved assessments. A stale export request returned a conflict. |

The original-source check reproduced 32 observations and 5 findings in 10 watchlist documents, including 20 cutoff comparisons in two representations. The pilot output matched its saved version. The two Kaspi exhibits and three Microsoft filings are separate from these counts. The 15 pilot pairs share a small set of events. They cannot establish general accuracy or time savings.

The [standalone compression checks](portable.md) measured 502,222 bytes of snapshot data before encoding and 43,635 after encoding. The entire HTML file shrank from 919,106 to **494,860 bytes**, a 46.2% reduction from R1.1. Unavailable model results no longer receive an arbitrary build timestamp. Actual recorded runs keep their dates. See [server safeguards](server-qa.md) for the journal and cutoff rules.

## Reproduction and limits

Run the [engineering checks](../README.md#engineering-guide). Set the following optional variables before running them to include evidence checks.

| Variable | Input |
|---|---|
| `PALIMPSEST_ORIGINALS` | [Ten watchlist originals](raw-check.md) |
| `PAL_KASPI_ANNEX` | [Two supplementary exhibits](kaspi-annex.md) |
| `PAL_MSFT_ORIGINALS` | [Microsoft exhibits, filings and history](msft.md) |
| `RUN_LOCAL_EVIDENCE_CHECK=1` and `PALIMPSEST_MODEL_PORT` | [Local model service](model/README.md) |

The reported run enabled these inputs. Original files and model weights are separate downloads. The optional Python browser test requires Playwright and a URL in `PAL_DESK_TEST`. It was skipped. The interactive checks above were performed separately in Chromium on the portable interface. The server was checked through its API and compiled assets. No physical phone tests, fresh live EDGAR scan, or broad issuer benchmark are claimed. The offline investigation displays constrained model recordings where available. It cannot perform a new model run.

## Walkthrough

The transcript below describes the earlier R1.2 walkthrough. [Follow the current walkthrough](tour.md).

| Time | Caption |
|---|---|
| 0:00 | A 5 bp alert fires or stays quiet. It depends on which filing you use. |
| 0:05 | Kaspi first reported 1.09% for Q3 2025. A year later it used 1.03%. |
| 0:10 | Lower the threshold to 2 bp and both comparisons trigger. |
| 0:14 | The accounting line is broader. Which fees enter the take rate? |
| 0:20 | A recorded model run suggests how to challenge one explanation. |
| 0:24 | Using the old segment figures turns 17.92% growth into a decline. |
| 0:29 | One concern survives the correction. Operating margin fell 127 bp. |
| 0:34 | Paste two spreadsheet ranges. The comparison runs in your tab. |
| 0:38 | The old user count changed. The old revenue figure stayed the same. |
