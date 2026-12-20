# Twitter · One counting error and one unchanged control

Compare [before.csv](before.csv) with [after.csv](after.csv). Each row uses the same label and unit in both files. The original and prior columns both concern Q1 2021. The current column concerns Q1 2022. This is a historical example using investor materials from when Twitter traded publicly.

**Expected result.** Flag the historical mDAU figure for review. Leave the historical revenue figure unchanged. A business can grow even when the two versions of the prior year agree.

| Metric | Original Q1 2021 | Later Q1 2021 | Q1 2022 | Growth vs original | Growth vs later |
|---|---:|---:|---:|---:|---:|
| Average global monetizable daily active usage, millions | 199 | 197.6 | 229.0 | +15.08% | +15.89% |
| Consolidated GAAP revenue, USD millions | 1,036.018 | 1,036.018 | 1,200.984 | +15.92% | +15.92% |

Both growth rates use `100 × (current ÷ baseline − 1)`, shown to two decimals. The second estimate for mDAU agrees with the issuer's 15.9% at its stated precision. An illustrative growth threshold of 15.5% would produce a different decision depending on which published baseline the analyst used.

## Why the correction looks different in three places

The original release rounded average global mDAU to a whole million. In the next year's release, Twitter explained that activity on a primary account had also counted linked accounts. Its Q1 2021 table contains three separately rounded numbers.

| Measurement | Millions | Interpretation |
|---|---:|---|
| Change across the two CSVs | −1.4 | 197.6 minus 199, the difference between printed figures |
| Change using the later table's more precise previous figure | −1.7 | 197.6 minus 199.3, still a difference of rounded figures |
| Difference Twitter reported | −1.6 | Q1 2021 Global row under Difference on page 2, subject to the rounding caveat in footnote 3 |

Keep the issuer's reported difference. The unrounded counts are unavailable here. A change from 199 to 199.3 alone would be consistent with extra precision. The original release also describes ad-supported access and the later one includes paid products in its definition. Treat the later growth rate as the company's comparison. These figures alone do not isolate organic user growth.

## Source trail

1. [Q1 2021 earnings release, Exhibit 99.2](https://www.sec.gov/Archives/edgar/data/1418091/000141809121000081/twtrq121ex992.htm) · [29 April 2021 filing](https://www.sec.gov/Archives/edgar/data/1418091/000141809121000081/0001418091-21-000081-index.htm). Page 1, average mDAU in Q1 highlights, global figure. Page 7, condensed consolidated statements of operations, Revenue row, quarter ended 31 March 2021.
2. [Q1 2022 earnings release, Exhibit 99.1](https://www.sec.gov/Archives/edgar/data/1418091/000141809122000072/twtrq122ex991.htm) · [28 April 2022 filing](https://www.sec.gov/Archives/edgar/data/1418091/000141809122000072/0001418091-22-000072-index.htm). Page 1, average mDAU and growth. Page 2, mDAU recast, Q1 2021 column and Global lines for recast, previously reported and difference. Page 8, condensed consolidated statements of income, Revenue row, quarters ended 31 March 2022 and 2021.

The income statements report thousands of dollars. Divide 1,036,018 and 1,200,984 by 1,000 to obtain USD millions. The separate MoPub-adjusted comparison on page 11 has a different scope. Substituting it would create a false historical GAAP revenue revision.

These normalized rows were prepared from the two exhibits to test the comparison layer outside the original case set. They test neither automatic document extraction nor accuracy across other issuers. This example was selected after reading the disclosures.
