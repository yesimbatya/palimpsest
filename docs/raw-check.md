# Reproducing the original-document check

**17 December 2026.** All ten pinned originals were retrieved, nine SEC HTML files and one Kaspi investor PDF. The check matched 32 observations across the originals and the condensed manifest. The resulting histories agreed at all 20 cutoff instants. Each representation also matched a copy with later documents physically removed. The test concerns the comparison engine only. It says nothing about API authorization, UI rendering or future layouts.

| Historical reference | Revision | Mixed comparison | Issuer comparison | Cause |
|---|---:|---:|---:|---|
| Kaspi Q1 2025 | −4 bp | −10 bp | −6 bp | Open |
| Kaspi Q2 2025 | −4 bp | −11 bp | −7 bp | Open |
| Kaspi Q3 2025 | −6 bp | −8 bp | −2 bp | Open |
| MercadoLibre FY 2022 | −$23,048m | 18.69% | 45.88% | P2P removed |
| MercadoLibre FY 2023 | −$36,083m | 7.57% | 34.02% | P2P removed |

Each growth column compares the following fiscal year or quarter with the displayed reference period. The mixed column is an illustration of the error introduced by combining different presentations. The two MercadoLibre changes share a single recast footnote. The Kaspi PDF and exhibit render one disclosure. Five rows do not equal five independent economic events.

## Reproduce

Run from the project directory with the Python dependencies installed. Place the originals in a private folder outside the source tree, named M1.htm, M2.htm, K1.htm, K2.htm, K3.htm, K4.pdf, KQ125.htm, KQ225.htm, KQ126.htm and KQ226.htm. Exact links, SHA-256 values, excerpt locators and timestamp provenance are in [the source manifest](../data/sources.json). Use original response bytes, since saving a rendered page can alter its contents.

```sh
python verify_originals.py ../raw
python -m unittest tests.test_originals
```

With an appropriate organization and contact email in SEC_USER_AGENT, the optional command `python verify_originals.py ../raw --fetch` retrieves missing files and saves only hash-matched responses. It sends the configured user agent to the approved SEC and Kaspi hosts. Limits and denial handling match the acquisition client. A new file version needs separate review. Ordinary offline verification never opens a connection. The optional fetch branch was tested using a mock, while the ten original responses were obtained separately.

## Verification limits

- The parser processes each original without the reference text. It checks the document cover, decimal scale, fiscal period, scope, role, evidence passages and typed values against a separate pass through curated excerpts. Both passes use the same parser for some formats. Agreement is a regression check, not a blind accuracy estimate.
- K4 page 16 was visually reviewed against the bar labels. The PDF parser aligns the quarter captions with positioned text. That review applies only to this file hash.
- K2 shows alternative annual TPV scopes. It cannot by itself reconcile any particular quarter. The issuer attributes the later year-over-year decline to mix, which is distinct from explaining the historical comparator revision.
- The SEC submission acceptance instant is a proxy for filing availability. It cannot establish an earlier press release or exact public dissemination delay. The issuer PDF is eligible at the end of its publication date in Almaty. This convention is deliberately conservative.
- The check uses one second before and exactly at each availability boundary. It verifies the full projection, including counts and linked evidence, against the truncated corpus. The application has separate tests for other paths. No original documents are redistributed here.
