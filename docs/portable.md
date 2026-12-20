# Offline package

## Scope and acceptance

The desktop and portable clients use the same React component. The portable file carries precomputed, public snapshots. Compression may change the way the snapshots travel but it must leave every cutoff, amount, passage, and exported note intact.

| Case | Action | Expected result |
|---|---|---|
| P01 | Encode, then read the local collection | All decoded snapshots match the input, in the same order, with at least 80% fewer bytes of embedded data on this fixture. |
| P02 | Include an HTML closing tag, an unusual object key or a multiline note | The serialized data remain inert and the original text survives. |
| P03 | Alter the data, truncate the payload or give it broken references | Reading fails visibly before any chart is shown. No partial snapshot is passed to the desk. |
| P04 | Try to modify a shared observation | The input is immutable. Each user review lives in separate state. |
| P05 | Generate an in-memory single-file page | All fonts, stylesheets, and script contents are inline. The startup error is readable even when script execution is disabled. |

## Plan

1. Check the full collection and boundary cases with Node's test runner. Measure UTF-8 bytes of the data separately from the complete application.
2. Factor repeated values into one table during the build. Reconstruct that table locally with synchronous JavaScript, leaving references frozen. Commit the same application code and schema to both views.
3. Keep source data out of executable script text. Stop on a damaged payload and retain a visible recovery message. Check the complete generated page in memory.

## What changed

The original interface embedded the entire chronological collection as a JavaScript expression. Each observation appeared again in later cutoffs, in findings and in source lists. The new writer stores each distinct JSON value once. Ordered groups of references rebuild arrays, records and multiline notes. This also preserves the original ordering of disclosure dates. Values are frozen at read time. The build checks the complete decoded result against the original, including every source and private-note-free export.

A small checksum catches accidental damage to the embedded data. It cannot establish publisher identity or defend against a person replacing the application and checksum together. File hashes for the release are a separate check. The portable copy still contains all public periods. The server is needed for access control by historical cutoff.

## Reproduce

Generate the snapshots with `python bundle.py` and install the locked frontend packages with `npm ci` inside `web`. From the project root run

```sh
node --test scripts/check-codec.mjs
```

The test prints the actual byte count of the raw snapshots, encoded data and complete candidate page. It builds in memory and makes no network request. The initial check on the R1.1 fixture reduced the data alone from 501,494 to 43,432 bytes, a 91.3% reduction. The remaining bytes include the application, bundled fonts, styles and licenses. This measurement covers file size only. It does not measure human research time or browser latency.
