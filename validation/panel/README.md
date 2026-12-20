# Reference panel · annual filing comparisons

This evaluation asks a narrow question. When the same annual amount appears in two consecutive Form 10-K filings, did the value in the SEC Companyfacts series change? Each reference row carries the two accession numbers and three values needed to reproduce the comparison.

## Protocol established before inspecting results

| Rule | Given | Expected behavior |
|---|---|---|
| E1 · Identity | A named issuer's Companyfacts JSON | Check the CIK and record the SHA-256 digest of the input. A missing file or wrong issuer blocks the run. |
| E2 · Annual periods | A duration fact in the selected US GAAP set | Accept exact 10-K entries, 350–380 days inclusive, filed on or after the period end by June 30, 2026. Determine each accession's latest eligible fiscal end and include current periods ending in 2014–2025. Retain the exact start date, end date, unit and concept. |
| E3 · Pairing | A current fact from the earlier annual filing | Look only at the immediately following distinct current fiscal end. Require unique annual accessions for both periods, strictly increasing filing dates, ends 350–380 days apart, and a subsequent period starting the day after the earlier period ended. |
| E4 · Evidence | Two adjacent filings | Require an original value, the second filing's comparator for the identical earlier interval, and the second filing's new value in that same concept and unit. Count an identical duplicate once. Exclude conflicting observations. Preserve reasons for exclusion. |
| E5 · Arithmetic | Three exact decimals | A changed value means the original and comparator differ. A reversal requires two positive baselines and a current value strictly between them. Equality with either baseline does not count as reversal. Growth rates on zero or negative baselines are left unclassified. |
| E6 · Evaluation | The fixed panel, including equal amounts | Keep every eligible observation even when values recur across periods. Separate development and holdout results. Never report one corporate action as multiple independent economic events. |

The development issuers are JNJ, IBM, GE, PFE, T, MMM, AAPL and TSLA. The reserved issuers are AMZN, MSFT, GOOGL and NVDA. The holdout designation applies to this comparison implementation only. Microsoft also appears in a separate, earlier segment exercise.

## Interpretation

The sample was selected deliberately. A single event such as a stock split can affect several tags at once. Multiple observations may share both filings, and one year's later filing may serve as the next year's original. The counts describe tagged comparisons on this panel. The scanner's agreement with the reference cannot estimate population precision or how often companies revise results. Exact numeric differences include small changes without a materiality judgment. A concept change, a segment-specific disclosure or the disappearance of a metric can leave a pair unscored.

The reference and candidate use common SEC data. Reference logic was written separately, from the comparison contract, without consulting the product implementation. It reads full Companyfacts files, loads annual observations into an in-memory SQLite database, then derives filing pairs and matched values using relational joins. This controls for implementation errors but cannot detect an error already present in SEC data. No claim of independent human adjudication or issuer-confirmed cause follows from matching the reference.

## Reproduce

From the project root, with the full original Companyfacts JSON files named `CIK##########.json` in a sibling folder, run

```sh
python -m unittest discover -s validation/panel -p 'test_reference.py' -v
python validation/panel/reference.py ../universe --out /tmp/panel-check
diff -u validation/panel/reference.csv /tmp/panel-check/reference.csv
diff -u validation/panel/coverage.csv /tmp/panel-check/coverage.csv
```

Fresh SEC snapshots may differ from the frozen inputs. Compare the SHA-256 values in the coverage file before interpreting a discrepancy. The two CSV files are evaluation fixtures. Neither belongs in an interactive comparison or its inputs.

## Coverage ledger

The CIK pins and exact tag set live in `reference.py`. Restrict facts to the US GAAP namespace and the units `USD`, `USD/shares` and `shares`. Decimal normalization treats 10.00 and 10 as equal. No currency conversion, split adjustment or substitution across tags is permitted. Matching uses actual start and end dates instead of the fiscal year tag attached to the later filing. An accession may contain older comparative amounts. Determining its current date before trimming the evaluation window prevents a January 2026 annual report's 2025 comparative from masquerading as a 2025 original.

The ledger begins with duration facts matching the selected tags, units, form, length and filing cutoff. The selected count includes facts outside the fiscal-year window used to determine each accession's true end. Identical raw repeats are measured before the window filter. `current_observations` counts distinct accession, concept, unit, start and end combinations current in the selected years. One mutually exclusive outcome is assigned per such combination, in this order.

| Outcome | Meaning |
|---|---|
| no_next_period | No later annual report in the window. Treat this as right censoring. |
| ambiguous_accession | Multiple qualifying filings have the same current fiscal end. |
| date_conflict | The filing dates in either accession disagree, or the later filing did not follow the original filing. |
| nonconsecutive | Fiscal ends fall outside the permitted annual gap. |
| missing_prior | No matching comparator for the exact earlier period. |
| missing_current | No matching current value for the exact adjacent period. |
| interval_conflict | A matched concept and unit have more than one current interval at either filing. |
| amount_conflict | A required cell carries incompatible amounts in one filing. |
| matched | All three inputs are available and unambiguous. These rows constitute the scored reference. |

`up` and `down` refer to changes in the historical baseline. `reversals` counts cases where choosing the other baseline changes the sign of growth. `matched_filing_pairs` and `changed_filing_pairs` count unique original and later accession pairs, collapsing across tags. Even distinct pairs may relate to a single policy change spread over multiple years. The retained observations cannot measure how often a missing or excluded amount would have changed.

## Pre-comparison commitments

After the synthetic cases passed, running the reference implementation on the fixed inputs established these SHA-256 digests. Only the hashes were inspected at this stage. They permit checking that labels were not revised in response to the candidate output.

```text
f18121672af837114935a206794fdc3775cf3175733a73493a1751522e553315  reference.py
68b52924e85e92e71e5db3bb32c68b6cd575bbc14cb6cc9a9967b028c1d2caf2  reference.csv
4d0099a04a6e51ab0c4c8ae1e4981e84410981420ff3fa33d1285ecec0177eb4  coverage.csv
```

These digests document reproducibility. The evaluation is an internal software check. The holdout issuers were specified up front and no external party supervised the test.

Use `python validation/panel/check_panel.py` to verify the frozen file digests, paired calendar, uniqueness, labels and issuer totals without fetching any data.

## Reference population after unsealing

The candidate digest supplied at the time the reference was released was `bb3f196e0a8af9ef2d2f262793ae0458fb5098b50de1919da341ab6690392d8d`. The tables below describe the reference alone. Changing the candidate after release makes subsequent checks regression tests on known examples.

| Reference outcome | Eight development issuers | Four reserved issuers | Combined |
|---|---:|---:|---:|
| Annual accessions with current periods inside the window | 96 | 47 | 143 |
| Current observations | 752 | 366 | 1,118 |
| No following year inside the window | 66 | 34 | 100 |
| Missing same-tag historical comparator | 18 | 10 | 28 |
| Scorable triples | 668 | 322 | 990 |
| Unchanged prior amount | 583 | 296 | 879 |
| Changed prior amount | 85 | 26 | 111 |
| Strict reversal of growth direction | 21 | 6 | 27 |
| Distinct filing pairs with comparisons | 88 | 43 | 131 |
| Distinct filing pairs with a changed amount | 24 | 8 | 32 |
| Distinct filing pairs with a reversal | 11 | 3 | 14 |

| Unit | Matched | Changed | Reversals |
|---|---:|---:|---:|
| USD | 625 | 71 | 14 |
| USD per share and shares combined | 365 | 40 | 13 |

Of the 27 direction changes, 8 were earnings per share and 5 were share counts. All six direction changes in the reserved group were in these two categories. The reserved group tests 208 matched USD values, including 12 numerical revisions, but supplies no example of a USD growth direction reversal. The 14 USD reversals come from the development group. Seven relate to revenue, three to gross profit, two to cost of revenue and two to research and development.

To reconstruct these summaries, group `coverage.csv` by split, summing its integer columns. Count unique pairs of `accn` and `next_accn` among rows in `reference.csv` with `reversal=1`. Grouping that file by `unit` and summing `changed` and `reversal` gives the second table.

## Which way did the comparison move?

The prior amount rose in 46 of the 111 revisions and fell in 65. Reading growth first against the original amount and then against the later comparator gives the following outcomes.

| Growth direction | Unchanged comparator | Changed comparator |
|---|---:|---:|
| Growth on both | 530 | 37 |
| Decline on both | 297 | 31 |
| Flat on both | 2 | 0 |
| Decline to growth | 0 | 23 |
| Growth to decline | 0 | 4 |
| Decline to flat | 0 | 1 |
| Unclassified due to a nonpositive baseline | 50 | 15 |

Compare each current amount with both baselines at full precision. The check excludes 65 rows from growth interpretation while preserving their valid numerical revision labels. A negative prior income and a positive prior income may convey a significant change even when a percentage comparison is inappropriate.
