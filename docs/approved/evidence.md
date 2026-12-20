# Evidence register  /  Design examples

The two known examples specify behavior. They cannot establish general accuracy. These links are references for review. Source capture, exact release-time verification, passage indexing and benchmark adjudication would begin after approval.

## KSPI · The explanation stays open

| ID | Original source and locator | What it establishes |
|---|---|---|
| K1 | [Q3 2025 exhibit, Payments Platform, p. 12](https://www.sec.gov/Archives/edgar/data/1985487/000119312525273215/kspi-ex99_1.htm) | Q3 2025 take rate 1.09% and total payment value (TPV) of KZT 11.6 trillion. |
| K2 | [FY 2025 Form 20-F, Item 5, Payments operating metrics and note 4](https://www.sec.gov/Archives/edgar/data/1985487/000198548726000008/kspi-20251231.htm) | Annual TPV of KZT 44,219 billion and KZT 46,350 billion including Hepsiburada. The take-rate numerator covers several types of fees. |
| K3 | [Q3 2026 exhibit, Payments Platform, p. 16](https://www.sec.gov/Archives/edgar/data/1985487/000198548726000030/kspi-ex99_1.htm) | The issuer compares 1.01% with 1.03% for Q3 2025. It attributes the year-over-year decline to product mix. |
| K4 | [Q3 2026 results, TPV chart, p. 16](https://ir.kaspi.kz/media/3Q_2026_Results.pdf#page=16) | The later chart shows KZT 12.3 trillion for Q3 2025. This is another rendering of the same release as K3. |

**Calculations.** The historical reference value changed by −6 basis points. Comparing 101 bp with the original 109 bp yields −8 bp. Comparing 101 bp with the later 103 bp yields −2 bp. Only the latter follows the latest issuer comparison. A threshold of a 5 bp decline, used solely as a demonstration of a hypothetical partner rule, would trigger on the first calculation and stay quiet on the second. The tool must flag the baseline change either way.

**Diagnostic.** The displayed inputs imply roughly KZT 126.44 billion (11.6 trillion × 1.09%) and KZT 126.69 billion (12.3 trillion × 1.03%) of fees in the take-rate numerator. Both inputs are rounded. The products are estimates and cannot prove identical revenue. If both inputs were rounded to their nearest displayed increment, their possible product ranges overlap.

**Research conclusion.** The comparison is sensitive to the chosen baseline. K2 makes a scope change plausible. An annual table alone cannot explain a quarterly difference. Product mix addresses the subsequent year-over-year movement, a distinct question. Request or locate a quarter-specific bridge by geography, payment type and fee category. Keep merchant pricing power unresolved.

## MELI · The issuer explains the change

| ID | Original source and locator | What it establishes |
|---|---|---|
| M1 | [FY 2023 Form 10-K, key performance metrics, total payment volume, note 6](https://www.sec.gov/Archives/edgar/data/1099590/000109959024000008/meli-20231231.htm) | USD 182,821 million for FY 2023 as originally filed in this annual report. |
| M2 | [FY 2024 Form 10-K, same metric and note 6](https://www.sec.gov/Archives/edgar/data/1099590/000109959025000007/meli-20241231.htm) | USD 146,738 million for FY 2023 on the revised basis and USD 196,660 million for FY 2024. The company explains the exclusion of peer-to-peer transactions. |

**Calculations.** The FY 2023 comparator fell by USD 36,083 million between these filings. Combining different definitions gives 196,660 ÷ 182,821 − 1 ≈ 7.57%. The consistent comparison is 196,660 ÷ 146,738 − 1 ≈ 34.02%. The difference between the unrounded growth rates is approximately 26.45 percentage points.

**Research conclusion.** The gap describes a change in what the metric covers. It is not a USD 36 billion operating loss. M2 supports the explanation directly. Earlier quarterly communications may already have described the policy. The demo makes no claim to have found the first public notice.

## Boundaries and external references

Use [SEC submissions and XBRL APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) for discovery and structured context. Use the actual filing or exhibit for each cited observation. See [EDGAR access guidance](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) before live retrieval. The methodology reference is [Spec-Driven Development](https://specdriven.ai/).
