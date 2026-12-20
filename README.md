# Palimpsest

**[Open the research desk](https://yesimbatya.github.io/palimpsest/)** · [Watch the 48-second demo](https://yesimbatya.github.io/palimpsest/Palimpsest-Demo.mp4) · [Read the Kaspi note](https://yesimbatya.github.io/palimpsest/Kaspi-Research-Note.pdf) · [Transcript](docs/tour.md) · [Check the results](docs/score.md)

**Did the business change, or did the comparison change?**

Kaspi reported a payments take rate of **1.09%** for Q3 2025. A year later, the figure for that same quarter was **1.03%**. Against Q3 2026’s 1.01%, the apparent decline shrinks from **8 basis points to 2**. A five-basis-point alert fires only if you use the original figure.

Palimpsest puts the two disclosures side by side. You can follow each number to its source, change the alert threshold and export a research note. The filings leave the reason for Kaspi’s revision open. In a second case, MercadoLibre explains why it changed a prior payment total.

The scanner found **27 growth reversals in 990 comparisons** across 143 annual reports from 12 companies. Several reversals can come from one event. In a separate eight-company sales exercise, it caught seven revisions and missed Dover when the company changed tags. [The evaluation](docs/score.md) keeps that miss in the score.

Built by [Yessimkhan Seidikarim](https://github.com/yesimbatya) with AI assistance. The public desk includes a fixed set of disclosures and recorded local model suggestions. The model can propose a question. The calculations run in code.

## Try the desk

The [hosted version](https://yesimbatya.github.io/palimpsest/) opens without a login. To use it offline, download [PALIMPSEST.html](PALIMPSEST.html) and open the saved file in a browser. The evidence, fonts and interface are included. Original filing links open external sites.

### The first minute

- **Start with Kaspi.** Click the two rates to read the original language. Move the threshold from 5 to 2 basis points and see which comparisons qualify. Check the [fee bridge](docs/kaspi-annex.md) before deciding whether this is evidence of weaker pricing.
- **Select Scan filings → Investigate medicine growth → Remove currency effects.** See how J&J’s discontinued operations change the sales comparison. Then test whether the rest of the medicines portfolio replaced lost sales. Compare [the full year with the next quarter](docs/jnj.md).
- **Try another business.** Use the arrow keys in the grid or select **Next reversal**. The year on the map is when the second report was filed. Inspect the dates of the underlying fiscal periods before comparing amounts. Export the selected calculation and follow both SEC links.
- **Bring your own filing data.** In the scan, choose **Open SEC file** or drop one original SEC Companyfacts JSON file up to 25 MiB. The scanner covers 12 US GAAP tags in annual 10-Ks. It uses the available years in the supplied file. Unverified inputs stay in this tab. **Clear file** restores the example.

### A repeatable review

See [what a partner would receive](docs/examples/annual-review.md) from a local watchlist. The [folder scanner](docs/daily.md) can limit the second filing date without discarding prior history. The [optional SEC fetcher](docs/fetch.md) requires a contact and a new destination. Both run on demand. For persistent decisions, use the local server and the [backup and recovery guide](docs/recovery.md).

### Inspect a review from start to finish

1. **Kaspi, Q3 2025.** Move the alert from 5 bp to 2 bp. Both calculations trigger. Move it back up to 3 bp. Only the original triggers. These are illustrative thresholds, separate from the historical revision rule.
2. **Evidence → Calculations.** Select **1.03%** to bring its passage to the top. Compare it with **1.09%** further down. Close the panel, then select **−2 bp** on the chart to see the formula and the implied fees. The estimates are close. Expand the accounting check below the chart. Both estimates sit below the reported fee line, which covers additional activities. The exact cause of the revision is still unknown.
3. **Investigate.** Inspect a recorded local model selection and the evidence behind it. A question is a lead. It cannot change the verified figures or decide a thesis.
4. **Replay.** Select **MercadoLibre FY 2023**, enter Replay and focus the timeline. Use Home to reach the earliest disclosure, then the right arrow to reach 21 February 2025. Check why MercadoLibre's comparison changed. Exit replay to return to current reviews.
5. **Review → Export note.** Enter a thesis and a reason. Closing the panel leaves a draft for this version in the current tab. Reopen it and save the assessment. The default export contains public evidence only. Reopen the review to opt into exporting the saved assessment. The standalone review disappears on reload. The local server keeps an append-only journal.

Open **Sources** to search the collection or select companies for the current session. The collection and its counts remain visible when filtering the watchlist. Disabling both companies empties the inbox without deleting evidence.

## Test it with a spreadsheet

Select **Compare tables**. The Microsoft example starts with the same FY 2025 operating income in both calculations. A change in segment definitions turns an apparent 10.07% decline into 17.92% growth. Expand the margin calculation for the question that remains after reconciling the two tables.

Choose **Paste tables**. Try the two synthetic CSV blocks below. The original and prior columns describe the same year. The current column describes the following year. All amounts are in the same units.

**Earlier report**

```csv
label,original
North,100
South,50
Total,150
```

**Later report**

```csv
label,prior,current
South,70,76
North,80,95
Total,150,171
```

Confirm the periods and units and click **Compare rows**. North moved down 5% against 100 and up 18.75% against 80. The row order changed, yet the figures still match by name. To see the control work, edit the second table, change 171 to 170 and compare again. The current total fails to reconcile.

- Paste CSV or tab-separated spreadsheet ranges, up to 250 rows and 100,000 characters per table. Use unique labels, decimal points and up to six decimal places. Omit headers or use the exact headers above.
- Check that labels still mean the same thing. Review unmatched rows and use a Total row only with additive amounts in one unit. The tool cannot determine the reason for a revision from two tables alone.
- Custom inputs stay in this tab until cleared or reloaded. The comparison has a separate export. A saved download survives reloading. Custom rows do not enter the research journal or filing notes.

The two-company watchlist covers ten documents. The fee check adds two Kaspi exhibits, and the Microsoft example uses three separate filings. Both additions sit outside historical replay. The browser app adds the accounting check to current Kaspi Q3 exports. The API alone exports the underlying filing note.

## Run the full app locally

Use Python 3.12 and Node 24. Build the Next.js interface before starting the server or building the Docker image. From the project directory on macOS or Linux, run

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python bundle.py
(cd web && npm ci && npm run build)
python manage.py
```

Open [the local desk](http://127.0.0.1:8080) and stop it with Control-C. Package installation requires access to the Python and npm registries. The first launch seeds the ten source records and runs the parsers on the curated passages. No EDGAR request or model download happens at startup.

**Privacy.** Use one trusted owner on one machine. The app binds to loopback. There is no multi-user authentication. SQLite, raw archives and saved assessments are local plaintext in `~/.palimpsest` unless you set `PAL_HOME` to another private directory. Use a dedicated workspace and keep it out of shared or public folders. Do not deploy this build on an exposed host. The full HTML preview contains every public example even during historical replay. The API applies time filtering before it builds responses. Replay describes availability within this collection only.

## Choose your level of verification

| Goal | Where to start |
|---|---|
| Follow the exact arithmetic | [Kaspi research note](docs/notes/KSPI-2025Q3.md) · [MercadoLibre research note](docs/notes/MELI-2023FY.md) |
| Match 32 observations against 10 original documents | [Original-document check](docs/raw-check.md) · [File hashes and locators](data/sources.json) |
| Reproduce the new cases | [Microsoft](docs/msft.md) · [Kaspi supplement](docs/kaspi-annex.md) · [Twitter transfer exercise](validation/twitter/README.md) |
| Inspect R1.3 | [Requirements](docs/fieldwork.md) · [Release checks](docs/release-13.md) · [Evaluation](docs/score.md) · [Panel](docs/universe.md) |
| Inspect R1.2 | [Requirements](docs/workbench.md) · [Results and limitations](docs/release.md) · [Automated checks](docs/checks-r12.txt) |
| Inspect the earlier interface | [R1.1 design and verification](docs/interface.md) · [Interface tests](scripts/check-interface.mjs) |
| Inspect all 24 original acceptance cases | [Release report](docs/acceptance.md) · [Approved design snapshot](docs/approved/README.md) |
| Understand where the system abstained | [Pilot results](pilot/results.md) · [Sample and scoring](pilot/README.md) |
| Reproduce the model selection | [Local model setup and two recordings](docs/model/README.md) |
| Test PostgreSQL or SQLite | [Journal validation](docs/storage.md) |

```sh
python -m unittest discover -v
python evaluate.py --markdown
```

The default suite skips tests requiring original files, a browser and an active local model. The [original R1 run](docs/tests.txt) enabled all three. The pilot uses local extracts. It recovers both historical values for all 15 pairs and abstains on five unchanged periods. Both methods detect all five revisions, which trace to **one** reporting-policy change. This pilot provides no estimate of general accuracy or time saved.

## Optional inputs

- **Originals.** Follow the [file naming instructions](docs/raw-check.md). Run `python verify_originals.py ../raw` to verify original bytes before use. For a fresh empty workspace, run `python manage.py --import-originals ../raw` before the first server launch, using the same PAL_HOME for both. Duplicate imports preserve the first projection for identical bytes. The compact excerpts remain the default when a workspace has already been seeded. A recorded investigation can become unavailable if the input text changes.
- **Live refresh.** Set `SEC_USER_AGENT` to an appropriate organization and contact email before startup. Choose **Sources → Refresh EDGAR**. Only selected issuers are scanned. Discovery is bounded to a recent selection of supported 6-K exhibits, 20-F and 10-K documents. Unsupported layouts, connection failures and unverified replacements require review. The chart PDF is a separately pinned input. Live discovery was tested with simulated responses and original HTML. A live network refresh through the product has not been verified.
- **Local model.** The optional llama.cpp runtime and weights are separate. Follow [the tested instructions](docs/model/README.md), then start the app with the matching PALIMPSEST_MODEL_PORT. The model chooses a hypothesis and a way to challenge it from a fixed set. It cannot read your reviews, change figures, fetch URLs or issue instructions. Fully recorded investigations are labeled. The two earlier Kaspi cases lack a compatible recording.
- **PostgreSQL.** Install `requirements-postgres.txt` and supply a private, dedicated PostgreSQL URL via `DATABASE_URL`. Use one app worker. Alternatively, the included Compose definition expects a URL-safe secret in `PAL_DB_PASSWORD`. The PostgreSQL service path was exercised separately. Docker Compose was unavailable for testing.

## Engineering guide

Python owns time filtering, extraction, exact decimal arithmetic and persistence. See [acquisition](engine/acquire.py), [extraction](engine/extract.py), [comparison](engine/compare.py), [model constraints](engine/investigate.py), [storage](engine/store.py) and [HTTP routes](engine/api.py). Both browser builds share [Desk.tsx](web/app/Desk.tsx). The original watchlist uses the [source manifest](data/sources.json). The [fee check](data/kaspi-annex.json) and [Microsoft tables](data/msft.json) have their own provenance. The [spreadsheet reader](web/app/tables.ts) performs local arithmetic with scaled integers. The held-out pilot never supplies application content.

To run all default checks and rebuild both frontends, use Node 24 and the Python environment above in a clean copy of the project.

```sh
(cd web && npm ci)
sh scripts/check.sh
```

The build uses `python bundle.py` to generate `web/cases.json`, `web/annual.json` and `web/checks.json` from the included data. The complete check runs the Python tests, compares the pilot output, rebuilds snapshots, runs the JavaScript tests, creates the Next.js export, checks types, generates the standalone page and tests a fresh local API. For the JavaScript suite alone use `(cd web && npm test)` after installing dependencies. The [release report](docs/release-13.md) lists optional flags for original filings and model checks.

To run the offline browser checks, install Playwright separately in a development environment. The test intercepts original links locally. No external requests are needed during the check.

```sh
python -m pip install playwright==1.62.0
python -m playwright install chromium
python scripts/browser_check.py
```

For both modes, use an empty disposable local workspace. Start the server with a fresh PAL_HOME on port 8080, unset DATABASE_URL and run `python scripts/browser_check.py --server http://127.0.0.1:8080 --allow-test-writes` in another terminal. It writes synthetic assessments. See the [original R1 verification log](docs/browser-check.jsonl) and [implementation decisions](docs/decisions.md). Third-party notices for the portable build are in [THIRD-PARTY.txt](THIRD-PARTY.txt).

## Rebuild the public site

After the frontend build above, run the following commands from the project root. Choose a new output directory.

```sh
(cd web && npm run preview)
python scripts/pages.py ../palimpsest-site
```

The `gh-pages` branch serves the standalone desk and a [demo and downloads page](https://yesimbatya.github.io/palimpsest/source.html). The Python service, local database, private notes and model weights stay off the public site.
