# PALIMPSEST · Private R1 engineering review

**17 December 2026 · For owner review.** The [approved brief](approved/specification.md) and [case definitions](approved/acceptance.yaml) are unedited snapshots of the design at approval. Their original pending labels refer to the review before implementation. The checks below describe this build. No human investment sign-off, public deployment or submission is implied.

## What to take away

The app found five relevant historical periods in the design corpus. Three Kaspi quarters share an unresolved question about pricing and scope. Two MercadoLibre years share a single disclosed change in definition. The observed revisions are auditable. A conclusion about competitive advantage requires further research.

- **Document check.** Nine original HTML filings or exhibits and one issuer PDF yielded the same 32 typed observations as the bundled passages. Twenty cutoff instants were tested. See [verification output](originals.txt), [method](raw-check.md) and the [sample exports](notes/KSPI-2025Q3.md).
- **Software checks.** [92 tests passed](tests.txt) in the run with original documents, browser and local model enabled. A separate [PostgreSQL run](storage.md) exercised six backend cases. The full suite was run with SQLite. Automated success says nothing about other issuers or future filing layouts.
- **Interface.** In [the recorded browser run](browser-check.jsonl), the 95th percentile across 30 warmed replay transitions was 35.59 ms locally and 10.83 ms in the standalone file. Tests used Linux x86-64, Xeon Platinum 8573C, Python 3.12 and Chromium 158.0.8127.0. The measurement runs from a Home or End keypress to the expected DOM state. It excludes cold startup, human reading, issuer page loads, inference and refresh time.
- **Evaluation.** The [15-pair pilot](../pilot/results.md) tested additional filing periods using normalized excerpts from twelve 10-Qs. Exact numeric citation checks cover 30 of 30 recovered values. Both comparison methods identified the five changed rows. The cross-filing method declined to clear five unchanged periods due to differences in scope wording. These are review costs. There was no demonstrated detection advantage. A human has not adjudicated the labels.
- **Verification effort.** From the active finding, one button opens evidence and a second activation opens an original. Keyboard navigation included nine Tab presses at 375 pixels and seventeen at 1280 pixels. In automated tests the external navigation was intercepted. No timed human comparison with a manual workflow was performed.

## Acceptance register

“Passed” means the named check worked in the circumstances shown. Tests using simulated responses validate behavior offline. “Untested” marks an outstanding part of a case even if a narrower test passed.

| Case | Status | Evidence and boundary |
|---|---|---|
| A01 | Passed | Two independent refresh jobs with the same real K1 bytes and simulated index produced one archived version. Reusing a single key also ran only once. |
| A02 | Passed | Removing the exhibit from the simulated feed produced a partial scan naming its accession. Prior observations and previous success survived. Failures are tracked separately by issuer. |
| A03 | Passed | K1 and K3 contain 109, 103 and 101 bp. The revision is −6 bp. The two year-over-year changes are −8 and −2 bp. |
| A04 | Passed | K1 and K3/K4 imply ₸126.44bn and ₸126.69bn under rounded inputs. No specific cause is asserted. K2's TPV rows refer to note 1. Its take-rate formula is in note 4. |
| A05 | Passed | M1 and M2 show a revision of −$36,083 million. The issuer footnote explains the exclusion. The two growth calculations are 7.57% and 34.02%. |
| A06 | Passed | Real parser on synthetic tables preserves 1.20 billion and 1,200 million as two representations of the same value, without an alert. |
| A07 | Passed | The duration test rejects a three-month and nine-month pair. Fiscal-period keys prevent that join. |
| A08 | Passed | Ambiguous labels or missing KZT units fail extraction. K4 has a pinned, visually checked chart on page 16. A different file requires review. Arbitrary chart reading is outside this scope. |
| A09 | Passed | Tests cover currency, zero baseline and unknown scope. Incompatible inputs are withheld. |
| A10 | Passed | Fabricated spans, unsupported amounts and mismatched IDs cannot enter the verified record. The assistant accepts only constrained selections, stores rejection state and contributes no free text to exports. |
| A11 | Passed | Embedded network instructions in test filings did not generate requests or access notes. URLs and document types are restricted. |
| A12 | Passed | Offline, timeout and recording-mismatch tests leave calculations available. A missing recording is labeled. |
| A13 | Passed | The API was read at the latest date and a private review was saved before comparing all 20 historical responses and their public exports to physically truncated input. Later direct detail, passage and note requests returned 404. |
| A14 | Passed | UTC equality, prior second, date-only local midnight and undated input tests passed. Filing acceptance remains a proxy for availability. |
| A15 | Passed | Historical requests reject new investigations and writes. The historical view omits contemporary model output. Recorded evidence is only offered in the latest view. |
| A16 | Passed | Appending a later source reopens a prior assessment. The journal retains earlier entries, rejects stale saves and excludes reviews from default downloads. |
| A17 | Passed | The [Kaspi export](notes/KSPI-2025Q3.md) includes the cutoff, scope limits, both calculations, source links and locations, the annual context and an open question. |
| A18 | Passed | Browser checks exercised both builds at eight widths, keyboard focus at 375 and 1280 px, two source activations, blocked external traffic and warm replay below two seconds. |
| A19 | Passed on pilot data | Both methods were scored with counts, Wilson intervals, abstentions and citation results. Two AI-assisted readings agreed. Independent human validation is untested. Replay leakage is checked on the separate design corpus. |
| A20 | Passed | Browser tests deselect and restore companies. Missing values produce a separate review state. A valid comparison with no material change produces no alert. The watchlist is session-specific. |
| A21 | Passed | Synthetic boundaries cover 2 and 3 bp, 0.99% and 1.00%, and a documented definition change with identical amounts. |
| A22 | Passed | A real local Qwen model selected an alternative and test from public M1/M2 input. The [recording](model/M1-run.json) includes model identity, prompt fingerprint and checked spans. No review is automated. |
| A23 | Passed | A changed hash in the same accession is separately archived and withheld until its publication time can be verified. |
| A24 | Passed | The rounding test suppresses 1.0% versus 1.04% and surfaces 1.00% versus 1.04%. |

## Scope and remaining checks

**Untested in this build.** A live EDGAR refresh from the running desk with a personally identified contact, Docker Compose startup, a human time study, human adjudication of the sample, and browsers other than Chromium. Indexed disclosure copies were acquired separately. The test suite drives the discovery path using controlled responses.

**Implementation choices.** The local launcher uses SQLite for a single owner. PostgreSQL is available. Evidence is stored as versioned source records and projected from eligible observations on demand. At this scale one response returns the complete selected window. The server does not implement cursor pagination, a separate search index or a durable worker pool. Browser search filters the loaded sources. A stopped in-process refresh may require a new scan. Source-specific checks handle the supported layouts and fiscal labels. Additional forms, arbitrary date ranges and new metric families require work.

**Pilot freeze.** The [original run](../pilot/first-run.json) includes hashes for the initial code and pilot data. Subsequent edits to the comparison module added application safeguards, projection details, note formatting and code formatting. The frozen extractor and pilot inputs were retained. A rerun of the scored logic reproduced [the original Markdown result](../pilot/results.md) byte for byte. A fresh sample would be necessary for further out-of-sample claims.

**Issue log.** The initial combined refresh status obscured success for one issuer when the other failed. It was split by issuer and regression tested. Checks for blank cutoffs, mixed data, unknown scope and partial payment rows were added. A transport initialization failure under a SOCKS proxy was addressed by locking the dependency. These were engineering fixes. The five pilot abstentions remain visible.

**Owner review.** Confirm the sample and attribution before sharing. Keep the local server private. The standalone HTML and clip contain public examples and recorded model work. The clip uses timed screen captures, captions and a pointer to show the workflow. It is not a latency test. No onward distribution is part of this release.
