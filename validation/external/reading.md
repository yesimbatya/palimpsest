# Outside issuers · reading the published sales totals

The [preselected scope](protocol.md) contains eight pairs of annual filings. A separate reader identified the sales line in each consolidated income statement before seeing any scanner predictions. Companyfacts was excluded from the reference process. Each cell below links to the source through its annual page number. Amounts are in USD millions. Growth uses the same target year amount divided by each earlier amount, minus one.

| Issuer | Target year | Original | Comparative | Target | Growth vs original | Growth vs comparative | Earlier filing | Later filing |
|---|---:|---:|---:|---:|---:|---:|---|---|
| BAX | 2024 | 14,813 | 10,360 | 10,636 | -28.20% | +2.66% | [p. 66](https://www.sec.gov/Archives/edgar/data/10456/000162828024003932/bax-20231231.htm) | [p. 65](https://www.sec.gov/Archives/edgar/data/10456/000162828025007201/bax-20241231.htm) |
| DHR | 2023 | 31,471 | 26,643 | 23,890 | -24.09% | -10.33% | [p. 64](https://www.sec.gov/Archives/edgar/data/313616/000031361623000087/dhr-20221231.htm) | [p. 60](https://www.sec.gov/Archives/edgar/data/313616/000031361624000052/dhr-20231231.htm) |
| BDX | 2022 | 20,248 | 19,131 | 18,870 | -6.81% | -1.36% | [p. 55](https://www.sec.gov/Archives/edgar/data/10795/000001079521000091/bdx-20210930.htm) | [p. 57](https://www.sec.gov/Archives/edgar/data/10795/000162828022030686/bdx-20220930.htm) |
| RTX | 2020 | 77,046 | 45,349 | 56,587 | -26.55% | +24.78% | [p. 33](https://www.sec.gov/Archives/edgar/data/101829/000010182920000013/utx-20191231.htm) | [p. 70](https://www.sec.gov/Archives/edgar/data/101829/000010182921000008/rtx-20201231.htm) |
| DD | 2025 | 12,386 | 6,719 | 6,849 | -44.70% | +1.93% | [p. F-6](https://www.sec.gov/Archives/edgar/data/1666700/000166670025000005/dd-20241231.htm) | [p. F-6](https://www.sec.gov/Archives/edgar/data/1666700/000166670026000013/dd-20251231.htm) |
| K | 2023 | 15,315 | 12,653 | 13,122 | -14.32% | +3.71% | [p. 54](https://www.sec.gov/Archives/edgar/data/55067/000162828023004299/k-20221231.htm) | [p. 56](https://www.sec.gov/Archives/edgar/data/55067/000162828024005583/k-20231230.htm) |
| DOV | 2018 | 7,830.436 | 6,820.886 | 6,992.118 | -10.71% | +2.51% | [p. 54](https://www.sec.gov/Archives/edgar/data/29905/000002990518000013/a2017123110-k.htm) | [p. 57](https://www.sec.gov/Archives/edgar/data/29905/000002990519000019/wfx-20181231.htm) |
| FBIN | 2022 | 7,656.1 | 4,801.1 | 4,723 | -38.31% | -1.63% | [p. 41](https://www.sec.gov/Archives/edgar/data/1519751/000095017022002294/fbhs-20211231.htm) | [p. 47](https://www.sec.gov/Archives/edgar/data/1519751/000095017023005127/fbhs-20221231.htm) |

Five annual comparisons move from decline to growth. Three remain declines. All eight historical sales lines change. No unchanged sales controls emerged from these preselected companies. The design therefore offers limited evidence about false alarms and no estimate of how frequently a randomly chosen issuer changes historical revenue.

For United Technologies, the [2019 Form 10-K](https://www.sec.gov/Archives/edgar/data/101829/000010182920000013/utx-20191231_d2.htm) incorporates the linked annual statements in Exhibit 13. The unlabeled sales total immediately follows product and service sales. Their sum provides a second check. The later annual filing is under Raytheon Technologies. That difficult transition illustrates a limit on interpretation. The result measures the effect of choosing a comparison base. It cannot separate acquisitions, divestitures, currency movements and operating growth. The other name changes here are Kellogg Company to Kellanova and Fortune Brands Home & Security to Fortune Brands Innovations.

## Verification

The [reference CSV](reference.csv) stores dollar amounts, fiscal intervals, accessions, links and exact page locators. The [manifest](statements.csv) gives source filenames, dates, zero-based HTML table positions, row names, scales and raw SHA-256 hashes. Dover reports thousands of dollars. Fortune Brands reports millions with one decimal. Dollar normalization uses decimal arithmetic without intermediate rounding.

For a local audit, save the SEC HTML response bytes under the listed filenames. The verifier takes the directory as its only argument and needs no network access. With the project dependencies installed, run this command from the project root.

```sh
python validation/external/verify_statements.py ../outside-10k
```

The verifier matched all 17 document hashes, 16 consolidated statement titles and page locators, and all 24 amounts. It also checked that the United Technologies cover links to the correct exhibit and that the printed product and service totals reconcile. These checks reproduce the recorded readings. The case selection and interpretation still require human review before any investment use.
