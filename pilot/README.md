# Quarterly comparison pilot · MercadoLibre

**Purpose.** Check whether a period-matching and comparison system can recover changes to earlier figures on additional filings. This is a deliberately narrow evaluation of numerical comparisons on normalized extracts. It cannot measure performance on unseen issuers, document discovery, raw table reconstruction, or investment decisions.

## Selection and freeze

The sampling rule fixed the issuer, metric, consecutive years, covered forms and included durations before inspecting the numeric rows. All 12 Q1–Q3 Form 10-Q filings in 2022–2025 are included, with no exclusions or synthetic values. The original scope file had hash `0481eb589bb48358139c38816c98040fce0ef2203046c28effc94c731f209337`. The 2022 three filenames were corrected from the accession indexes. No issuer, period, filing accession or inclusion criterion changed. The final scope, extracts and labels have hashes in [SHA256SUMS](SHA256SUMS).

Each current-period figure is paired with the same fiscal interval in the following year's 10-Q. The first three quarters of each year supply five distinct periods, counting the half-year and nine-month totals separately. Q1 contributes only once. All 10-Q filings stay together in the pilot, including quarters sharing a source. No 10-K or Kaspi design source is part of it.

The 15 comparisons share 12 filings and represent nine year-over-year filing pairs. Three-month and cumulative periods overlap economically. All five changed observations stem from the same disclosed methodology change in 2024, the exclusion of peer-to-peer transactions. The other ten are controls. This same policy is present in the annual design case. The split tests new fiscal windows within a familiar reporting pattern. The five changed observations are **one underlying change**, not five independent discoveries. Any confidence intervals treating rows as independent are descriptive only. No prevalence, generalization or commercial accuracy estimate follows.

## What was measured

- [sources.json](sources.json) contains 20 single-duration extracts. Each has an issuer, fiscal interval, exact 10-Q link, accession, locator and the table's two reported figures in millions of US dollars. Extracts use the actual table values with normalized dates, header formatting, scale and footnote punctuation. They include a short policy excerpt where available. The same filing can yield two different duration records under one accession.
- [labels.json](labels.json) contains separately transcribed expected values and a changed flag. Compare exact decimal amounts in millions, leaving rounded amounts as reported. The extracts and initial labels were reconciled for all 15 pairs before testing. Keep labels out of the extractor, model, inbox and runtime. Freeze the analysis method before scoring. Once results are viewed, report changes to the method as development retries.
- `excerpt_sha256` hashes the UTF-8 text field, not original HTML bytes. The source is the filing. This package contains a normalized excerpt, so its data do not establish that any raw filing parser will succeed. No human adjudication is claimed.

## Source register

The 10-Q links lead to the key performance indicators table, row **Total payment volume**, and notes 5 (2022–23), 7 (2024) and 6 (2025). Columns for June and September give cumulative figures first, then quarterly figures. Avoid the separate acquiring volume and transaction counts. The 2024 comparatives specifically refer to the revised 2023 reporting basis.

Linked accession pages give EDGAR acceptance times interpreted as America/New_York including daylight savings. UTC conversion appears in the extracts. These times identify SEC receipt as a proxy for availability, not exact public dissemination time or evidence of the earliest issuer notice. The accession links below use the actual index paths consulted, including alternate index aliases.

| 10-Q | SEC index | Acceptance in Eastern time |
| --- | --- | --- |
| [2022Q1](https://www.sec.gov/Archives/edgar/data/1099590/000156276222000223/meli-20220331x10q.htm) | [0001562762-22-000223](https://www.sec.gov/Archives/edgar/data/1099590/0001562762-22-000223-index.htm) | 2022-05-06 16:01:22 |
| [2022Q2](https://www.sec.gov/Archives/edgar/data/1099590/000156276222000334/meli-20220630x10q.htm) | [0001562762-22-000334](https://www.sec.gov/Archives/edgar/data/1099590/000156276222000334/0001562762-22-000334-index.htm) | 2022-08-04 16:02:16 |
| [2022Q3](https://www.sec.gov/Archives/edgar/data/1099590/000156276222000430/meli-20220930x10q.htm) | [0001562762-22-000430](https://www.sec.gov/Archives/edgar/data/1099590/000156276222000430/0001562762-22-000430-index.htm) | 2022-11-04 16:13:40 |
| [2023Q1](https://www.sec.gov/Archives/edgar/data/1099590/000109959023000013/meli-20230331.htm) | [0001099590-23-000013](https://www.sec.gov/Archives/edgar/data/1099590/0001099590-23-000013-index.html) | 2023-05-04 17:00:06 |
| [2023Q2](https://www.sec.gov/Archives/edgar/data/1099590/000109959023000020/meli-20230630.htm) | [0001099590-23-000020](https://www.sec.gov/Archives/edgar/data/1099590/0001099590-23-000020-index.htm) | 2023-08-03 16:07:28 |
| [2023Q3](https://www.sec.gov/Archives/edgar/data/1099590/000109959023000033/meli-20230930.htm) | [0001099590-23-000033](https://www.sec.gov/Archives/edgar/data/1099590/0001099590-23-000033-index.htm) | 2023-11-02 16:21:27 |
| [2024Q1](https://www.sec.gov/Archives/edgar/data/1099590/000109959024000017/meli-20240331.htm) | [0001099590-24-000017](https://www.sec.gov/Archives/edgar/data/1099590/0001099590-24-000017-index.htm) | 2024-05-03 16:01:27 |
| [2024Q2](https://www.sec.gov/Archives/edgar/data/1099590/000109959024000026/meli-20240630.htm) | [0001099590-24-000026](https://www.sec.gov/Archives/edgar/data/1099590/000109959024000026/0001099590-24-000026-index.htm) | 2024-08-02 16:01:02 |
| [2024Q3](https://www.sec.gov/Archives/edgar/data/1099590/000109959024000042/meli-20240930.htm) | [0001099590-24-000042](https://www.sec.gov/Archives/edgar/data/1099590/0001099590-24-000042-index.htm) | 2024-11-07 16:01:08 |
| [2025Q1](https://www.sec.gov/Archives/edgar/data/1099590/000109959025000028/meli-20250331.htm) | [0001099590-25-000028](https://www.sec.gov/Archives/edgar/data/1099590/000109959025000028/0001099590-25-000028-index.htm) | 2025-05-08 16:00:59 |
| [2025Q2](https://www.sec.gov/Archives/edgar/data/1099590/000109959025000044/meli-20250630.htm) | [0001099590-25-000044](https://www.sec.gov/Archives/edgar/data/1099590/0001099590-25-000044-index.htm) | 2025-08-05 16:01:51 |
| [2025Q3](https://www.sec.gov/Archives/edgar/data/1099590/000109959025000051/meli-20250930.htm) | [0001099590-25-000051](https://www.sec.gov/Archives/edgar/data/1099590/000109959025000051/0001099590-25-000051-index.html) | 2025-10-30 16:01:40 |

## Verification record · 17 December 2026

A second AI reviewer working separately from the extractor and scoring logic retrieved all twelve original 10-Q filings, checked the order of cumulative and quarterly columns, and compared its transcription with all fifteen expected pairs. It found zero discrepancies. All twelve acceptance instants and primary document names were also checked against the [SEC issuer submissions data](https://data.sec.gov/submissions/CIK0001099590.json). This is a separate AI-assisted review. Treat the evaluation as provisional until a human has independently checked the labels.

## Reproduction

From the project root, with the backend dependencies installed, run

```sh
python3 -m unittest tests.test_evaluate
python3 evaluate.py --markdown
python3 evaluate.py
```

The final command prints a machine-readable report with the code and data fingerprints, raw counts and every comparison. [First-run JSON](first-run.json) and [first-run summary](results.md) preserve the result from the frozen parser. The command checks the hashes of the pilot files, isolates the two prediction paths and opens the label file for interpretation only after predictions. The benchmark code never injects labeled amounts or expected classifications into the engine. All inputs are local. Changes to the methods after this first run are development iterations. Use a new locked sample to measure fresh out-of-sample behavior.

## Rubric

- The eligible universe is fixed by available issuer, duration and year pairs, independent of the outcome. A pair must have exactly one eligible USD-million observation for each side. The code scores only the values in these 15 paired comparisons. Older comparative columns without corresponding originals and the most recent current columns with no subsequent comparison are outside the labeled universe.
- The comparison method passes the two same-period facts to the production comparison function. It can flag a definition change, flag a generic change, clear a comparison or abstain. The benchmark expects an explicit definition alert for each changed period and a clear result for each unchanged period. A wrong positive class produces both a missed expected alert and an extra alert. Abstaining on a genuine change incurs a miss. An abstention on an unchanged period does not earn a correct clear.
- The latest-only method uses only the later excerpt's text and its selected comparative value for each case. The presence of a recast, restatement or reclassification term generates a definition alert. This baseline is deliberately competitive on this sample. Its lack of original values follows from its information restriction.
- Precision is TP divided by TP plus FP. Recall is TP divided by TP plus FN. An empty denominator is undefined. Coverage reports the fraction of paired values recovered. Numeric accuracy checks normalized decimal values against expected values among those recovered. Grounded numeric citations additionally require a matching issuer, record, location, excerpt span, displayed amount and any quoted definition. These are mechanical checks on the labeled values. No generated prose or investment claim was evaluated.
- A complete family means all sampled duration extracts for its filing yielded both required columns. Counts do not measure automated network retrieval. The 95% Wilson intervals are shown descriptively, even though observations are correlated.

## Reading the first run

The two methods each caught five disclosed revisions and made no false alerts. The complete-pair result answers a different question. The cross-filing method recovered both cited values for all 15 pairs. The latest-only method had only the later comparator, so it could not quantify the historical revision from its input alone.

The cross-filing method cleared five unchanged periods and abstained on the other five. For the 2024 periods the original extracts use explicit recast wording while the 2025 comparatives describe the continuing exclusion more briefly. The parser gave these disclosures different scope labels, so the comparator declined to infer equivalence even though the reported amounts agreed. This is a real review burden. Ten of fifteen comparisons received a definitive disposition. No alert-detection advantage over a simple explicit-note search was observed.
