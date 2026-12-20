# Microsoft · Did Intelligent Cloud operating income fall?

The original FY 2024 segment breakdown makes a decline look plausible. The comparable figures show growth. One operating question survives the correction. Why did the segment retain fewer cents of each revenue dollar?

## Follow the evidence

| Source | Accepted by the SEC, UTC | What to inspect |
|---|---|---|
| [S1 · FY 2024 10-K](https://www.sec.gov/Archives/edgar/data/789019/000095017024087843/msft-20240630.htm) | 30 Jul 2024, 20:06:22 | Note 19, p. 92. Read the FY 2024 column as originally presented. |
| [S3 · FY 2024 recast, 8-K exhibit 99.1](https://www.sec.gov/Archives/edgar/data/789019/000095017024132722/msft-ex99_1.htm) | 3 Dec 2024, 21:00:37 | Note 19, p. 60. The same fiscal year now has a new segment breakdown. |
| [S2 · FY 2025 10-K](https://www.sec.gov/Archives/edgar/data/789019/000095017025100235/msft-20250630.htm) | 30 Jul 2025, 20:11:40 | Note 18, p. 84. Read FY 2025 and FY 2024 on the same basis. Note 1 explains the reorganization. |

Microsoft brought commercial Microsoft 365 components together in Productivity and Business Processes as part of a broader segment realignment. The [December 8-K, Item 8.01](https://www.sec.gov/Archives/edgar/data/789019/000095017024132722/msft-20241203.htm) distinguishes this change of presentation from an accounting restatement. The dates above track the selected SEC documents. Management announced the change in August 2024. December is an independent check on the annual comparison and should not be treated as the first public announcement.

## Reconcile before interpreting

All amounts below are millions of US dollars for fiscal years ending June 30. The two FY 2024 columns describe the same fiscal year, grouped differently. The recast column agrees with S3 and S2 on all eight amounts.

| Operating income | FY 2024 original | FY 2024 recast | Reallocation | FY 2025 |
|---|---:|---:|---:|---:|
| Intelligent Cloud | 49,584 | 37,813 | −11,771 | 44,589 |
| Productivity and Business Processes | 40,540 | 59,661 | +19,121 | 69,773 |
| More Personal Computing | 19,309 | 11,959 | −7,350 | 14,166 |
| **Total** | **109,433** | **109,433** | **0** | **128,528** |

| Revenue | FY 2024 original | FY 2024 recast | Reallocation | FY 2025 |
|---|---:|---:|---:|---:|
| Intelligent Cloud | 105,362 | 87,464 | −17,898 | 106,265 |
| Productivity and Business Processes | 77,728 | 106,820 | +29,092 | 120,810 |
| More Personal Computing | 62,032 | 50,838 | −11,194 | 54,649 |
| **Total** | **245,122** | **245,122** | **0** | **281,724** |

Mixing the new numerator and the old segment perimeter gives 44,589 ÷ 49,584 − 1 = **−10.07%**. The issuer comparison gives 44,589 ÷ 37,813 − 1 = **+17.92%**. The growth rate changes sign without touching the current amount.

Comparable Intelligent Cloud revenue rose **21.50%**. The FY 2024 recast operating margin was 37,813 ÷ 87,464 = **43.23%**. FY 2025 was 44,589 ÷ 106,265 = **41.96%**, a decline of about **127 bp** using unrounded ratios. The segment contains several businesses, so these figures cannot isolate Azure profitability.

### What still warrants attention?

The [FY 2025 10-K](https://www.sec.gov/Archives/edgar/data/789019/000095017025100235/msft-20250630.htm) lets us separate the two forces behind the margin change. Note 18 supplies the segment costs, and Item 7, p. 40 supplies management’s explanation.

| Intelligent Cloud | FY 2024 recast | FY 2025 | Effect on operating margin |
|---|---:|---:|---:|
| Cost of revenue, $m | 29,611 | 40,171 | −394.8 bp |
| Operating expenses, $m | 20,040 | 21,505 | +267.5 bp |

Divide each cost by that year’s segment revenue, then subtract the new share from the old. Gross margin fell from 66.14% to 62.20%. Operating expenses rose in dollars, yet fell from 22.91% to 20.24% of revenue. That operating leverage offset about two thirds of the gross margin decline. Rounding the component effects separately accounts for small differences in their sum.

Management attributed gross margin pressure to expanding AI infrastructure and cited Azure efficiency as a partial offset. That explanation leaves a testable question. As new capacity fills, does gross margin recover before the benefit from slower expense growth fades? Future reports can test the direction of the two cost ratios. A change in either ratio alone would not establish the utilization of individual assets.

## Reproduce the comparison

The [stored case](../data/msft.json) is a separate three-document example. It tests whether the comparison method transfers to a different reporting problem. A dedicated Microsoft Inline XBRL reader handles these forms. This is a selected case, outside the historical pilot and its accuracy measures.

Install the project Python requirements. Save the three linked source documents, the [8-K cover](https://www.sec.gov/Archives/edgar/data/789019/000095017024132722/msft-20241203.htm) and the [SEC submission history](https://data.sec.gov/submissions/CIK0000789019.json) as original response bytes in a single folder. The filenames must be `msft-20240630.htm`, `msft-ex99_1.htm`, `msft-20250630.htm`, `msft-20241203.htm` and `CIK0000789019.json`. The 8-K cover supplies the exhibit’s XBRL contexts. Use the original HTML, since a browser’s resaved page can change the byte hashes. The verifier itself runs offline.

From the project root, replace the sample directory with the directory containing those files.

```sh
python scripts/verify_msft.py ../msft-originals
PAL_MSFT_ORIGINALS=../msft-originals python -m unittest tests.test_msft -v
```

The [verifier](../scripts/verify_msft.py) checks the three accession records, the four HTML hashes, the exhibit link, the cited segment notes and printed pages, and the FY 2025 recast explanation. It reads the two accounting concepts by issuer, fiscal period, business segment, unit and scale. It compares the 24 values in the case and rechecks eight FY 2024 comparators against the intermediate filing. It also checks the four cost amounts in the margin analysis and reconciles them to operating income. All six segment sums must match their respective group totals. Both sets of FY 2024 reallocations must net to zero.

An updated SEC history may eventually move older accessions into archived submissions. Missing records fail verification. Preserve the matching history snapshot when reproducing the checks. Running the unit tests without `PAL_MSFT_ORIGINALS` checks the stored case and synthetic parsing fixtures only.
