# Kaspi · Check the fee numerator

**18 December 2026 · supplemental review.** Two interim statements carry the same Q3 2025 Payments fee revenue even though the headline take rate for that quarter changed. The two disclosures repeat the company's figure. They are not independent observations of underlying cash flows.

| Q3 2025, KZT million | [K5 · Nov 2025 filing](https://www.sec.gov/Archives/edgar/data/1985487/000119312525278844/kspi-ex99_1.htm) | [K6 · Nov 2026 filing](https://www.sec.gov/Archives/edgar/data/1985487/000198548726000032/kspi-ex99_1.htm) |
|---|---:|---:|
| Transaction revenue · Note 4, p. 13 | 123,521 | 123,521 |
| Membership revenue · Note 4, p. 13 | 9,118 | 9,118 |
| Payments fee revenue · Note 4, p. 12 | **132,639** | **132,639** |

Read the three months ended September 30, 2025. That column moves from fourth to third among the four amount columns. The first two columns cover nine months. K5 and K6 are unaudited exhibits to Forms 6-K. The [manifest](../data/kaspi-annex.json) gives the exact source URLs, locators and file hashes. Availability uses the UTC acceptance times in [SEC submissions](https://data.sec.gov/submissions/CIK0001985487.json) as proxies. K6 became available on November 12, after the November 9 results. This is a separate review outside the historical replay.

## Why the distinction matters

The [FY 2025 annual report](https://www.sec.gov/Archives/edgar/data/1985487/000198548726000008/kspi-20251231.htm) defines the rate on p. 91, note 4 of the operating metrics table. It measures specified B2B, card, QR and membership fees against payment volume. The broader accounting line also covers other activities. See Item 5, *Components of Our Results of Operations*, under Payments fee revenue. The interim statements do not isolate each component of the KPI numerator.

[The two rate and volume pairs](notes/KSPI-2025Q3.md) imply **₸126.44bn** and **₸126.69bn** of fees in the take-rate calculation. Relative to the broader **₸132.639bn** line, the respective gaps are ₸6.199bn and ₸5.949bn. Even the estimated upper limits after rounding, ₸127.5675bn and ₸127.8225bn, remain below the accounting line. Neither gap can be assigned to a country or product from these inputs.

**Could a change in volume alone reproduce the reported rate?** Keep the first implied numerator fixed and divide by the later volume. ₸126.44bn ÷ ₸12.3tn gives 1.02797%, which rounds to 1.03%. This scenario fits the published precision. The actual numerator could also have moved.

[Kaspi’s original release](https://www.sec.gov/Archives/edgar/data/1985487/000119312525273215/kspi-ex99_1.htm) excludes Türkiye by default in its opening highlights. The annual report gives two annual volumes, one including Hepsiburada. Those annual figures do not reconcile the quarter. [The later release](https://www.sec.gov/Archives/edgar/data/1985487/000198548726000030/kspi-ex99_1.htm) attributes the **two-basis-point annual decline** to product mix on p. 16. The **six-basis-point change in the prior-year comparison** remains unreconciled in this evidence set.

**Question for management.** For Q3 2025, can you bridge the ₸132.639bn Payments fee line to the fees used in each reported take rate, and identify the payment volumes added or removed by geography and product? This could distinguish a change in denominator alone from a change in numerator scope too.

## What happened next?

Read the final three-month column of K6. In Q3 2026, transaction revenue of ₸128,184m plus membership revenue of ₸9,462m gives Payments fee revenue of **₸137,646m**. The ₸5,007m increase from Q3 2025 comprises ₸4,663m from transactions and ₸344m from membership. Total growth was **3.77%**. This is the reported accounting line. The take-rate numerator is narrower. To isolate pricing, I would want fees from the same merchants, products and geographies in both periods.

## Verification contract

| Check | Input and action | Required result |
|---|---|---|
| K01 | Add transaction and membership amounts in each statement | Both equal the stated fee line. Keep the arithmetic in KZT millions. |
| K02 | Select the Q3 2025 single quarter in both table layouts | Use the duration, day, month and year together. Reject missing or duplicate columns and rows. |
| K03 | Supply altered bytes, a wrong unit, or an unmatched table | Refuse verification. Never fill a missing cell from the manifest. |
| K04 | Compare the reported total against the implied KPI ranges | The two upper bounds are below the reported line. Holding the original estimated numerator constant reproduces 1.03% within rounding. The actual numerator remains unknown. |

Run from the project directory with dependencies installed. The first command needs only the bundled data and synthetic fixtures. The second checks both raw filings offline. Save the original response bytes at the linked URLs as K5.htm and K6.htm in the named folder, subject to SEC fair access rules. Never use a browser's saved rendering. An unexpected hash needs human review.

```sh
python -m unittest tests.test_kaspi_annex tests.test_note -v
python scripts/verify_kaspi.py ../k-audit
```

The checker reads the duration, date and year from three stacked header rows in these specific exhibits. It verifies two files and nine amount cells. It has no network path or database writes. Its scope is limited to these pinned documents.
