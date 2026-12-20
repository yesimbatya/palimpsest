# What the scanner caught and missed

**Dover was the miss.** The scanner recovered seven of eight sales revisions from a separate set of issuer statements. It found four of five changes in growth direction. An exact tag match works well when the issuer keeps the same tag. It can fail when the label changes.

## Eight additional issuers

Each company contributed one sales comparison. The [selection](../validation/external/protocol.md) deliberately favored companies with changes in business mix. The [matching rule](../validation/external/matching.md) accepts one USD sales candidate with the correct CIK, dates, accessions and three exact amounts. The program regenerated the [saved predictions](../validation/external/predictions.json) before scoring the [statement readings](../validation/external/reading.md).

| Outcome | True positives | False positives | Misses | True negatives | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| Sales revision | 7 | 0 | 1 | 0 | 7/7 (64.6–100.0%) | 7/8 (52.9–97.8%) |
| Direction reversal | 4 | 0 | 1 | 3 | 4/4 (51.0–100.0%) | 4/5 (37.6–96.4%) |

Dover moved from `SalesRevenueNet` to `Revenues`. No single tag supported all three values. The scanner abstained, missing both the revision and the reversal. A separate review warning added after scoring earns no credit. All eight sales baselines changed, so this sample cannot estimate a false-alarm rate for unchanged sales.

## Twelve-issuer annual panel

The [independent calculation](../validation/panel/README.md) and scanner use the same SEC Companyfacts records. Of 1,118 current observations across 143 filings, 100 lacked a following year in the window and 28 lacked a matching prior-year comparator. These 128 exclusions remain outside the same-tag accuracy denominator. All 990 eligible rows matched on issuer, both periods, accessions, filing dates, tag, unit and all 2,970 decimal amounts. Growth signs were checked before rounding. Nonpositive baselines suppress the corresponding percentage.

| Issuers | Eligible | TP | FP | FN | TN | Reversals | Changed / all filing pairs | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Development · 8 | 668 | 85 | 0 | 0 | 583 | 21 | 24/88 | 85/85 (95.7–100.0%) | 85/85 (95.7–100.0%) |
| Reserved · 4 | 322 | 26 | 0 | 0 | 296 | 6 | 8/43 | 26/26 (87.1–100.0%) | 26/26 (87.1–100.0%) |
| All · 12 | 990 | 111 | 0 | 0 | 879 | 27 | 32/131 | 111/111 (96.7–100.0%) | 111/111 (96.7–100.0%) |

A positive means the earlier amount changed. TP and TN count correctly flagged and correctly unchanged rows. FP and FN count false alarms and misses. A simple baseline that retains only the latest filing has no earlier version to compare. Always calling the baseline unchanged gives 879 true negatives, 111 misses, 0 false alarms, undefined precision and 0/111 (0.0–3.3%) recall.

The 27 reversals span 14 accession pairs. Fourteen involve USD amounts. All six reserved reversals involve EPS or shares. This gap motivated the separate sales challenge above.

## Original filing checks

A [second extraction](../validation/filings/README.md) checked 238 of the 990 rows against 54 original 10-Ks and five linked exhibits. All 63 changed and 175 unchanged comparisons matched, including source identities and the three amounts per row. The 714 checks cover 671 distinct facts. The changes span 18 of 30 filing pairs. This selected subset overlaps the panel and adds no new trials to it.

Parentheses show descriptive 95% Wilson intervals. Rows share issuers, documents and economic events. Even different filing pairs can reflect one decision. These intervals assume independent trials for scale only. Neither test establishes population accuracy, economic materiality or human review.

Run `python scripts/score.py` from the project root after installing frontend dependencies. The runner checks frozen inputs and recomputes the results with the application scanner. To re-extract values from the original filings, follow the two linked evidence reports.
