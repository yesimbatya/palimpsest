# Filing-level comparison checks · 20 December 2026

## Observed results

All **238 selected comparisons** matched the three amounts in the issuer filings. The 714 checks cover 671 distinct facts across 54 Form 10-Ks, including five annual report exhibits in the same accessions. A current value can also appear as the original value in a later test.

| Issuer | 10-Ks | Filing pairs | Changed values | Unchanged controls |
|---|---:|---:|---:|---:|
| Johnson & Johnson | 4 | 2 | 3 | 12 |
| IBM | 4 | 2 | 5 | 13 |
| GE | 6 | 4 | 16 | 12 |
| Pfizer | 6 | 4 | 8 | 16 |
| AT&T | 4 | 2 | 5 | 9 |
| 3M | 6 | 4 | 9 | 27 |
| Apple | 4 | 2 | 3 | 15 |
| Tesla | 6 | 3 | 6 | 25 |
| Amazon | 4 | 2 | 3 | 9 |
| Microsoft | 2 | 1 | 0 | 9 |
| Alphabet | 4 | 2 | 2 | 13 |
| NVIDIA | 4 | 2 | 3 | 15 |
| **Total** | **54** | **30** | **63** | **175** |

**18 filing pairs across 11 issuers** account for the 63 revised numbers. These pairs can reflect the same underlying event. There were no missing sources, ambiguous amounts or mismatches in this selected set. The check cannot detect errors outside the selected concepts or untagged information. A match means the selected input correctly reflects the filed amount. It does not establish a cause, validate a business conclusion or certify the issuer's accounts.

## Specification and selection

A 10-K comparison is useful only if the two versions of the earlier year and the subsequent actual figure can each be traced to the issuer's documents. Compare this test with the separate annual panel evaluation. This check uses the underlying issuer-filed documents as evidence for the normalized numbers in Companyfacts. It uses neither the application scanner nor its reference labels.

| ID | Input or action | Expected result |
|---|---|---|
| F1 | Select adjacent annual filings using Companyfacts | Require the same issuer, US GAAP concept and compatible unit, the same original period in both filings and one adjacent current period. Reject conflicting duplicates. |
| F2 | Build a review queue | Include every qualifying changed numeric pair whose original fiscal end is in 2019–2024. Include every qualifying control in those filing pairs. For each issuer add its most recent qualifying pair, regardless of whether any metric changed. Also include JNJ fiscal 2024 and its successor as a continuity check. |
| F3 | Retrieve the two originals | Match accession, form, filing date, report date and issuer via the SEC submissions feed. Pin hashes of original files. Preserve unresolved sources in the report. |
| F4 | Read tagged amounts | Independently resolve inline XBRL contexts, units, scale, transformation and sign. Omit segment, scenario, nil and ambiguous amounts. Match each value exactly, including three source locators. |
| F5 | Reproduce the report | Regenerate the same results from saved inputs offline. Report missing or unsupported records separately. Never count them as passes or as zeroes. |

Use the twelve issuers, twelve concepts and three units of the fixed panel. The annual population covers 10-Ks filed by June 30, 2026. Eligible duration facts span 350–380 days inclusive and end in 2014–2025. Identify an accession's fiscal end from its maximum eligible annual end. Require exactly one filing at each chosen end. An adjacent fiscal year starts on the day following the earlier end, with end dates 350–380 days apart. An amount differs if the exact normalized values differ. No causal or materiality classification is made.

The check targets inline XBRL era documents. The sample is enriched for revisions. One corporate event can affect several tagged amounts. The counts describe metric comparisons. They cannot establish how frequently the underlying events occur. Multiple claims from the same document are correlated. This is an automated second extraction from the original disclosure, without human adjudication.

## Follow a number

1. Find the row in [comparisons.csv](comparisons.csv). `original` and `prior` cover the same fiscal dates. `current` covers the following year. Units are normalized before comparison.
2. Use `originalAccession` for the original value and `laterAccession` for the other two. The corresponding keys in [sources.json](sources.json) give the issuer, date, SEC links, and SHA-256 digests.
3. The location code `1.233` means the first file of that filing and the 233rd `ix:nonFraction` in XML document order, counting from one, including tags in hidden sections. Part 2 designates a linked Annual Report exhibit incorporated into the filing. The number includes scale and sign. Filing face values may be printed in millions.
4. The check requires a single unambiguous amount across all occurrences with matching issuer, concept, unit and exact dates. Identical repeated values share a single locator. A differing value, a missing source or an unsupported number leaves the entire three-amount comparison unverified.

## Reproduce

Install the application's Python requirements. The checks run locally with lxml. The SEC documents remain external. Save each of the `documents.*.parts` URLs in [sources.json](sources.json) using its exact filename and original response body after transport decompression. Use a separate folder for Companyfacts because its filenames overlap with SEC submissions. Follow [SEC fair access guidance](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) if downloading.

From this folder run the following commands, substituting local paths to the saved sources.

```sh
python -m unittest test_filings
python replay.py /path/to/filings
```

This replay verifies the hashes of the 10-Ks and their referenced annual reports. It reads all selected numbers from those documents and compares the results with the stored observations and locators. It cannot independently regenerate selection without the next step.

To check selection, save every `feeds` URL with `/submissions/` in the filings folder and those with `/companyfacts/` in a second folder. Use the same input versions to reproduce the full results.

```sh
python verify.py /path/to/companyfacts /path/to/filings
```

[SEC submissions and Companyfacts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) change over time. Later responses can differ even if these filing amounts are unchanged. With new captures, use `--output /path/to/new-results` and compare the two reports before accepting any update. Save any historical submission fragments needed for the target accessions. The stricter default command checks both result files byte for byte. Files that match historical hashes establish reproducibility of the observations, while the accounting explanation still requires a separate reading of the issuer's notes.
