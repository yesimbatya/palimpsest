# Annual filing review from a local folder

An analyst has saved one SEC Companyfacts JSON file per issuer. After the next 10-K, they want a short list of historical figures to check before updating their model. For example, a prior-year value of 100 that reappears as 80 makes the new value of 95 look like either a 5% decline or 18.75% growth. That pair should lead the review.

## Run a review

Use Node 24 on macOS or Linux. From the extracted project directory, install the locked frontend dependencies once with `(cd web && npm ci)`. The installation needs a package source. The scanner itself reads local files and uses no API key or network connection.

Prepare a private folder containing one original, UTF-8 SEC Companyfacts JSON response per issuer. See [source URLs and hashes](../data/panel-sources.json) for examples. The bundled panel projection contains multiple issuers in one file and belongs in the web demo. The CLI accepts individual Companyfacts objects.

```sh
node scripts/run-scan.mjs --input ./companyfacts --output ./review.md --since 2025-01-01
```

Choose a fresh report name on each run. The optional date includes a pair when the **later** filing date falls on or after that day. It does not truncate source history or limit earlier filing dates. Omit the flag for the entire history in these files. A rerun on the same sorted inputs, software version and cutoff produces the same Markdown.

Start with the direction reversals and open both SEC indexes to examine the filing notes. A tag that changed is a lead. A visible difference can reflect a change in scope, a split, rounding or tagging. No automatic explanation, financial judgment or model update is made.

## Read the result

| Exit | Meaning | Next action |
|---|---|---|
| 0 | Report written. Every file contributed an eligible comparison before filtering, with no conflicting groups. | Check ignored and skipped counts even if there are no changes. |
| 2 | Partial report written. A file was excluded, no pair was eligible in a file, or a conflict was found. | Inspect Coverage, correct inputs, and rerun with a new name. |
| 1 | Setup, arguments, filesystem or output error. An empty input folder is also an error. | Check your folder and choose a fresh Markdown destination. |

- **Comparison.** The [scanner](../web/app/scan.ts) matches supported US GAAP tags by issuer, unit and exact period in adjacent 10-Ks. Both prior versions and the next year's amount must exist. Growth is unavailable for nonpositive bases. The CLI accepts historical years outside the [fixed panel](universe.md).
- **Priority.** A strict growth sign reversal leads. Within each group, zero originals come first for manual review. The remaining sort key is `abs(later − original) / abs(original)`, compared as exact integer ratios. It describes the size of a numerical revision. It does not measure investment materiality.
- **Coverage.** Compared and changed counts use the cutoff. Source counts include the full files. Ignored observations include quarterly reports, invalid rows and unsupported units in the selected tags. Skipped counts include unpaired transitions and incomplete comparisons. Conflicts identify ambiguous filed dates, accessions or observations. A 0 exit cannot establish completeness.
- **File handling.** The scan reads the top directory only, including case-insensitive `.json` suffixes, up to 25 MiB per file. Duplicate CIKs are excluded together. Names are omitted from the output and file numbers follow JavaScript filename sort order. SHA-256 identifies readable input bytes. Issuer names outside a conservative character set are omitted. A CIK and filing link alone cannot establish authenticity.
- **Storage.** Keep input and output in private folders that no other process is modifying. Use physical paths without symbolic links. Linked files are rejected. A new report is written with owner-only permissions and installed via an exclusive hard link in its destination directory. This requires a filesystem supporting hard links. The tool has no access requirement for saved reviews, model weights or database credentials.

## Checks performed

`node --test scripts/check-daily.mjs` passed 12 tests, including eleven synthetic checks and a regression using the public Dover [projection](../validation/external/inputs.json). A second run over the same 12 raw files listed in the [manifest](../data/panel-sources.json) produced byte-identical reports with the 2025-01-01 cutoff. Those files yielded 198 comparisons, 13 changed amounts and five direction reversals, grouped into four changed filing pairs. A separate revenue tag warning prompted a manual review of Alphabet’s 2024 comparator. This hint adds nothing to the measured totals. Across the full files without a cutoff, the scan found 1,352 comparisons and 146 changed amounts in 48 changed filing pairs.

These are reproducibility checks on a specific raw snapshot. The independent panel assessment uses another reporting window and different denominators. Neither of the CLI runs establishes labeling accuracy or the number of economic events.

## Acceptance plan

| ID | Given and action | Observable result |
|---|---|---|
| D1 | Run the same local files twice from different directories | Identical Markdown, SHA-256 for each readable file, coverage by file, and both original and later SEC links for priority items. No timestamp, file paths, journal writes or downloads. |
| D2 | Set a date equal to the second filing date | Include that comparison even if the first filing predates the boundary. Advancing the cutoff by one day removes it from results but preserves file coverage. |
| D3 | Supply unchanged, sign-changing and other revised values | Count every in-window comparison. Rank sign reversals first, then the largest relative historical revisions within each group. A zero base stays visible for review. Never impute growth. |
| D4 | Mix usable data with damaged, duplicate or unsupported files | Reject all copies of each repeated issuer. Report exclusions, preserve other results, distinguish zero eligible rows from zero changes, and return a distinct partial exit code. |
| D5 | Try a linked path, oversized file, hostile label, invalid option, or existing destination | Reject unsafe inputs, never interpolate untrusted Markdown or overwrite an existing report. Emit bounded diagnostics. |
| D6 | Supply more than eight changes | Show the highest-ranked eight in detail. Keep a compact register of every other change, and show per-file counts. |

First exercise these cases with synthetic reports, then use the same TypeScript scanner and SEC link builder as the browser. Keep the batch wrapper independent of scanner arithmetic. Record failures and unsupported inputs separately from measured changes.

### D7 · Preserve related evidence without double-counting it

The first real run surfaced several related tags in the same two filings. Group the queue by issuer and accession pair so one pair cannot occupy multiple priority slots. Show both the changed amount count and the number of distinct filing pairs containing them. These counts do not measure distinct economic causes. D6's eight detailed entries are now eight ranked filing pairs, each with all of its changed tags. Rank pairs by the highest-priority change they contain, preserving D3 within each pair. Show exact unscaled values with digit grouping. An unsafe issuer name must disappear entirely. A valid CIK remains visible for lookup.

### D8 · Review revenue labels manually

A check on Dover's 2018 report exposed a blind spot in exact-tag matching. The old net sales tag disappeared even though the later report included a revenue comparison for the identical year. Show a separate reading queue only when the original filing has a single eligible USD revenue tag, and both the comparison and the current year in the next annual filing have the same distinct replacement tag. The three supported tags are `SalesRevenueNet`, `Revenues` and `RevenueFromContractWithCustomerExcludingAssessedTax`. Require unique accessions, unambiguous observations, identical prior dates, adjacent annual periods and valid SEC identifiers. Ambiguity suppresses the hint.

Display the tag names, dates and links only. Include hints even for files with no measurable pair. Apply the same inclusive later filing cutoff, excluding duplicate issuers. Never merge amounts, calculate growth across tags, or change measured comparison totals. The rule was added after seeing Dover. It is outside the frozen evaluation and cannot retroactively turn a miss into a hit.
