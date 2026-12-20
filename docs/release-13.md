# R1.3 · Private release checks · 20 December 2026

**The desk is ready for a single analyst to try locally.** The offline page contains the public cases, the filing scanner and the table comparison. Use the local server for a persistent journal. See the [acceptance criteria](fieldwork.md) and [tour](tour.md).

## What the results support

The [evaluation](score.md) separates three questions. Does the scanner agree with a separately written calculation on the same feed? Can the selected numbers be found in original statements? Can it recover a comparison chosen by reading a different issuer’s sales statement?

- 990 eligible comparisons matched the reference calculation across 143 annual reports for 12 issuers. There were 111 numeric changes and 27 growth reversals across 14 filing pairs. A change can reflect a split or discontinued operations. Each row is a research lead.
- A second extraction checked 238 of those comparisons, covering 714 amounts from 54 original 10-Ks and five exhibits. The remaining rows have no such independent document check.
- In eight other sales examples, the scanner recovered seven revisions and four of five reversals. Dover changed its tag. A later warning asks the analyst to resolve potential tag changes. It cannot add a correct prediction to the frozen score. This small, deliberately selected sample contains no unchanged sales controls.

## Reproducing the checks

From the project root, create the Python 3.12 environment in the [setup guide](../README.md). Install Node 24 and run the following commands.

```sh
(cd web && npm ci)
sh scripts/check.sh
```

The [recorded run](checks-r13.txt) enabled the original files and local model. **222 tests passed, zero failed and one was skipped.** The app suite contributed 149 passes and one optional Playwright skip. The separate calculation and filing suites contributed 14 and 8 passes. The browser and command-line JavaScript modules contributed 51 passes. The runner also compared the evaluation and pilot with their saved reports, built the Next.js export, checked types and generated a 625,039-byte offline app. The isolated server served nine assets and returned five findings with an empty journal.

The archive omits source filing downloads, model weights, dependencies and private journal data. A default run will therefore skip more optional tests. These are the inputs for the extended run.

| Variable | Input |
|---|---|
| PALIMPSEST_ORIGINALS | [Ten original disclosures](raw-check.md) |
| PAL_KASPI_ANNEX and PAL_MSFT_ORIGINALS | [Two interim statements](kaspi-annex.md) and [Microsoft filings](msft.md) |
| PAL_PANEL_ORIGINALS and PAL_PANEL_FILINGS | [Companyfacts inputs](universe.md) and [original filings](../validation/filings/README.md) |
| PAL_JNJ_ORIGINALS | [J&J source checks](jnj.md) |
| PAL_OUTSIDE_ORIGINALS and PAL_OUTSIDE_FILINGS | [Additional Companyfacts inputs and selected sales statements](../validation/external/protocol.md) |
| RUN_LOCAL_EVIDENCE_CHECK=1 and PALIMPSEST_MODEL_PORT | [Local model service](model/README.md) |
| PAL_DESK_TEST=1 | Optional automated browser test, disabled in the recorded run |

## Separate Chromium review

- Checked the desk at widths of 320, 390, 768, 1024, 1280 and 1348 CSS pixels, including constrained frames. No page-level horizontal overflow appeared. On narrow screens the filing grid scrolls inside its container. These checks used a desktop browser.
- Followed Kaspi’s evidence, inspected the recorded model label, exported the MercadoLibre FY 2023 note, and moved through replay with Home and End. The scan stays out of historical replay.
- Used the arrow keys to move between J&J and IBM. Advanced to the next reversal and switched between 625 dollar comparisons and 365 share or per-share comparisons. Checked a downloaded note against the chosen row.
- In the [J&J analysis](jnj.md), the residual after excluding two products went from +$56m to an estimated −$248m after currency effects in FY 2025. The next quarter moved from +$556m to +$180m. Also excluding TREMFYA left estimated declines in both periods.
- Opened an original 4,994,645-byte Dover Companyfacts file. Its full history yielded 138 comparisons, 24 changes, 12 reversals and two potential tag transitions. The 2017 sales comparison still requires manual review. An invalid file left the current view intact. Clearing the import restored the panel.

The browser pass preceded a small adjustment to the narrow grid’s sticky label and an additional provenance check for imports. The full automated suite ran after those changes. The separate review did not run the optional Playwright test or cover physical phones.

## Operating limits

- The [annual panel](universe.md) uses fiscal periods ending in 2014–2025 and 10-Ks filed through 30 June 2026. Imported files have their own periods. The two-company watchlist has its own disclosure dates.
- The [example review](examples/annual-review.md) came from 12 original local files. The [optional fetch command](fetch.md) was tested with simulated responses. No live scheduled refresh is running.
- The [recovery exercise](recovery.md) covers a local, single-owner SQLite journal on the same release. Backups are plaintext. Keep them in private storage. No multi-user deployment or unattended operation was tested.
- The analyst still decides whether the signal changes a thesis. The recorded AI examples cannot verify causal explanations or rank investments.
