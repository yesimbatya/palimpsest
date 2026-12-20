# Annual filing panel · specification · 20 December 2026

An analyst wants a reproducible cross-company sample to inspect changes between reported versions. The unit of evidence is a tagged number as published in SEC Companyfacts. Inferences about the underlying business require separate checks in the filing.

| Test | Given and action | Expected observable result |
|---|---|---|
| U1 | Run the offline builder over the fixed panel | Read JNJ, IBM, GE, PFE, T, MMM, AAPL, TSLA, AMZN, MSFT, GOOGL and NVDA in this order. Reject a missing file or conflicting CIK. |
| U2 | Select annual observations | Keep only the twelve specified US GAAP concepts, USD, USD/shares and shares, 10-K filings through June 30, 2026 and periods of 350–380 days ending in 2014–2025. Include boundary dates, exclude amendments. |
| U3 | Inspect a selected value | Preserve original facts in source order, including duplicates and conflicts. Carry decimal strings, accession, filing date, reporting period, unit and concept. Do not infer a zero or a change label. |
| U4 | Run verification with recorded inputs | Rebuild the same projection. Any change in raw file bytes, projected data or provenance fails the check. Report which files differ. |

Build a Python standard-library projector with a source manifest. Run fixtures for boundaries, issuer swaps and numerical precision, then check the originals. The raw SEC responses stay outside the application. The public sample is selected and cannot estimate population frequency or establish independent accounting verification.

### U2a · Bound the reporting year before dropping comparison columns

Count both the start and end date in the 350–380 day duration. For each accession, take its latest qualifying annual end over all selected concepts and units before enforcing the year range. If that end falls outside 2014–2025, omit the entire accession. Otherwise keep its qualifying observations ending within 2014–2025. An annual report for January 2026 cannot enter through a 2025 comparative. Use the June 30, 2026 filing cutoff throughout. The filing day is distinct from the period end. The panel cannot determine intraday availability.

Annual concepts, in source projection order, are `Revenues`, `RevenueFromContractWithCustomerExcludingAssessedTax`, `SalesRevenueNet`, `NetIncomeLoss`, `OperatingIncomeLoss`, `IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest`, `GrossProfit`, `EarningsPerShareDiluted`, `EarningsPerShareBasic`, `WeightedAverageNumberOfDilutedSharesOutstanding`, `ResearchAndDevelopmentExpense` and `CostOfRevenue`.

### U2b · Exclude forward estimates

Use only the specified concepts to establish a reporting year. Two AT&T annual reports in the raw inputs, accessions 0000732717-16-000147 and 0000732717-17-000021, also contain annual PensionContributions facts ending after the filing date. Using the latest annual period across every tag can misidentify the reporting year. The projector ignores tags outside the selected list. For a selected annual fact, a reporting period ending after the filing date fails validation.

## Pinned inputs and reproduction

The [SEC Companyfacts service](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) aggregates standardized, entity-level XBRL facts. The [source manifest](../data/panel-sources.json) records one URL, CIK, byte count, raw SHA-256 and projected SHA-256 for each issuer. The annual panel is a retrospective selection from files retrieved on 20 December 2026. A later Companyfacts refresh may correct or add facts, including older periods. The cutoff restricts included filing dates. It cannot recreate a historical EDGAR API response.

| Ticker | Annual reports | Observations |
|---|---:|---:|
| JNJ | 12 | 214 |
| IBM | 12 | 291 |
| GE | 12 | 234 |
| PFE | 12 | 192 |
| T | 12 | 223 |
| MMM | 12 | 305 |
| AAPL | 12 | 297 |
| TSLA | 12 | 322 |
| AMZN | 12 | 198 |
| MSFT | 12 | 285 |
| GOOGL | 11 | 237 |
| NVDA | 12 | 303 |
| **Total** | **143** | **3,101** |

The raw responses total 55,768,080 bytes. The [projection](../data/universe.json) occupies 395,159 bytes. These counts include repeated historical presentations. They do not count distinct economic events. Alphabet's CIK has no 2014 annual report in this panel. No Google predecessor CIK was joined.

From the extracted project root, check the packaged data and run the projector tests without a network connection.

```sh
python scripts/universe.py
python -m unittest tests.test_universe -v
```

For a byte-level source check, place the raw JSON responses identified by the manifest in a separate directory such as `../universe`, retaining names such as `CIK0000200406.json`. A live download must observe [SEC access guidelines](https://www.sec.gov/about/developer-resources) and use an identifying user agent. Preserve the JSON response bytes before parsing or pretty-printing. The following commands check all hashes and independently rebuild the projection from those inputs.

```sh
python scripts/universe.py ../universe
PAL_PANEL_ORIGINALS=../universe python -m unittest tests.test_universe -v
```

A revised raw hash blocks verification even if only an unrelated observation changed. To inspect newly downloaded files separately, run `python scripts/universe.py ../new-originals --output ../candidate-panel` with a new output directory. This operation leaves the release files and their tests untouched. Each projected issuer digest covers its compact UTF-8 JSON in stored key order followed by a newline. Each observation value is a base-ten string, constructed without binary floating-point conversion.
