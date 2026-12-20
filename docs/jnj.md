# Johnson & Johnson · Who replaced the lost STELARA sales?

**Research cutoff · 30 June 2026.** The Kenvue separation explains the apparent fall in J&J sales. It leaves a better question. Can the remaining medicines business replace the sales it loses when a major drug faces competition?

**A close call in 2025.** Excluding DARZALEX and newly acquired CAPLYTA, the other medicines gained $4,339m before accounting for a $4,283m loss on STELARA. That left just **$56m**. Currency helped enough to change the sign. In the next quarter, the same test turned positive even after estimating currency effects. TREMFYA alone accounted for more than that improvement.

## First reconcile the company

| Source | Fiscal period | Sales to customers, USD m |
|---|---|---:|
| [FY 2022 10-K](https://www.sec.gov/Archives/edgar/data/200406/000020040623000016/jnj-20230101.htm), p. 41 | 3 Jan 2022 – 1 Jan 2023 | 94,943 |
| [FY 2023 10-K](https://www.sec.gov/Archives/edgar/data/200406/000020040624000013/jnj-20231231.htm), p. 45 | 3 Jan 2022 – 1 Jan 2023 | 79,990 |
| Same filing, p. 45 | 2 Jan – 31 Dec 2023 | 85,159 |

Dividing 85,159 by the original 94,943 implies a **10.31% decline**. J&J stopped consolidating Kenvue on 23 August 2023. Note 21 on p. 103 moves 14,953 of FY 2022 Consumer Health sales into discontinued operations. The amount matches the earlier segment disclosure in Note 17 on p. 75. Subtracting it gives 79,990 and **6.46% growth** on the continuing basis. Both historical sales figures use the same US GAAP revenue tag for the very same dates. A correct tag match alone would miss the change in scope.

## Then isolate the medicines portfolio

The following bridge covers worldwide **Innovative Medicine** only. It excludes MedTech. Each cell is the change from the same period one year earlier in USD millions.

| Sales contribution | FY 2024 | FY 2025 | Q1 2026 |
|---|---:|---:|---:|
| DARZALEX | +1,926 | +2,681 | +727 |
| CAPLYTA | 0 | +700 | +270 |
| STELARA | −497 | −4,283 | −969 |
| TREMFYA | +523 | +1,485 | +652 |
| All other products, by subtraction | +253 | +2,854 | +873 |
| **Segment change** | **+2,205** | **+3,437** | **+1,553** |
| **Excluding DARZALEX and CAPLYTA** | **+279** | **+56** | **+556** |
| Share of net increase from the two products | 87.3% | 98.4% | 64.2% |

J&J attributes STELARA weakness to factors including biosimilar competition. Even after excluding DARZALEX and CAPLYTA, the other products together covered the entire STELARA loss in reported dollars. The 98.4% statistic measures concentration **after** offsetting declines. It says little about how many products grew.

J&J acquired Intra-Cellular Therapies on 2 April 2025. CAPLYTA had no sales on J&J's books in FY 2024 or Q1 2025. The 700 covers the post-acquisition part of FY 2025. Comparing Q1 2026 with Q1 2025 adds 270 against another zero base. The earlier zeros are explicit filing values and say nothing about the seller's sales before closing. In later quarters subtract the **change** in CAPLYTA, since both periods may include sales.

### Did currency make the difference?

J&J discloses operating growth excluding currency translation. Apply each rounded rate to its own prior sales base and remove the change in CAPLYTA, which was entirely in the US. The figures below are estimates. J&J does not publish this combined measure.

| Period | Segment less DARZALEX and CAPLYTA, USD m | Estimated result | Excluding TREMFYA growth too |
|---|---|---:|---:|
| FY 2025 | 56,964 × 5.3% − 11,670 × 22.0% − 700 | −248 | −1,709 |
| Q1 2026 | 13,873 × 7.4% − 3,237 × 17.8% − 270 | +180 | −430 |

The last column also deducts 3,670 × 39.8% or 956 × 63.8%, respectively. Moving the segment and DARZALEX rates by half the published 0.1 percentage point increment in opposite directions moves the middle result by at most $35m or $9m, holding displayed sales fixed. Both signs survive that test. The calculation still includes other acquisitions, price, volume and mix.

### What would change the view?

The later quarter provides a check on the FY 2025 observation. In Q1 2026, the remaining business supplied 35.8% of the reported sales increase, up from 1.6% for FY 2025. That is below the majority threshold in J3. Removing TREMFYA as well leaves a **$96m reported decline** in that quarter. One quarter of improvement gives insufficient evidence of broad, durable growth.

I would revisit the concentration concern if the other products contributed more than half of positive segment growth over a full year and still grew after removing TREMFYA and currency effects. A follow-up should compare profit and cash generation with the cost of replacing sales. J&J paid $14.5bn for Intra-Cellular. Its acquisition-date accounting assigned $8.3bn to in-process research and $5.2bn to the marketed intangible asset. Evaluating returns requires the subsequent cash flows from both. Sales alone cannot establish a return on the deal.

## Audit trail

- [FY 2024 10-K](https://www.sec.gov/Archives/edgar/data/200406/000020040625000038/jnj-20241229.htm), p. 25 and Note 17, pp. 82–85. Cross-check FY 2023 and FY 2024 against the same years in the next filing.
- [FY 2025 10-K](https://www.sec.gov/Archives/edgar/data/200406/000020040626000016/jnj-20251228.htm), pp. 25–26 and Note 17, pp. 83–86. The three-year product rows supply the annual bridge. Note 18, pp. 92–93, covers purchase pricing and the initial accounting. Part of the research asset was reclassified in Q4 2025.
- [Q1 2026 10-Q](https://www.sec.gov/Archives/edgar/data/200406/000020040626000087/jnj-20260329.htm), pp. 28–29 and Notes 9–10. Compare the 13 weeks ended 29 March 2026 with the 13 weeks ended 30 March 2025.
- [Exact inputs and SEC metadata](../data/jnj.json) · [Reproduction checks](../tests/test_jnj.py). Everything uses reported worldwide USD millions. The operational rates are stored in tenths of one percentage point. The annual panel detects the sales change. This supplementary analysis uses selected product disclosures outside that panel.

From the project root, run `python -m unittest tests.test_jnj -v`. To verify the original filings too, save the five unmodified SEC HTML documents using their original filenames and the [submission history](https://data.sec.gov/submissions/CIK0000200406.json) as `CIK0000200406.json` in one folder. Run `PAL_JNJ_ORIGINALS=/path/to/folder python -m unittest tests.test_jnj -v`. It checks filing metadata, hashes, exact contexts, segment and product dimensions, amounts, rate rows and acquisition timing.

## Evidence contract · 20 December 2026

This retrospective case uses a fixed cutoff of 30 June 2026. The two products were selected after reviewing the annual results. The rule for the following quarter was set before inspecting that quarter’s figures. This is a historical follow-up, with no claim of a live prediction or independent investment validation.

| ID | Input and action | Result to verify |
|---|---|---|
| J1 | Compare both FY 2022 baselines with FY 2023 sales. Inspect FY 2023 Note 21. | Dates, tags and units agree. The difference equals the discontinued Consumer Health sales. Show both growth rates. |
| J2 | Reconstruct worldwide sales changes for FY 2024 and FY 2025. | Subtract changes in DARZALEX and CAPLYTA. Account for STELARA, TREMFYA and all other products. Keep acquisition timing explicit. |
| J3 | Repeat the same test for Q1 2026 versus Q1 2025. | Flag a shift away from dependence on the two products if the residual exceeds half of positive segment growth. Recheck at disclosed operational growth rates, using incremental CAPLYTA sales. Mark missing inputs as a coverage gap. |
| J4 | Inspect the evidence and rerun local checks. | Match source dates, locations, values and formulas. Keep issuer measures separate from analyst calculations. |
