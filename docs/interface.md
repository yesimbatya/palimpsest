# R1.1 · Interface revision · 18 December 2026

**Purpose.** A partner opens the first finding, checks whether the revised comparison crosses an illustrative 5 bp threshold and can find both numbers in context. Scope is the private website and matching offline edition. Apply the original R1 disclosure, time and privacy rules. No new source, inference, network destination or investment conclusion.

## Behaviors and checks

| ID | Starting point and action | Expected behavior | Check |
|---|---|---|---|
| UI01 · R04 | Open Kaspi Q3 2025 and lower the alert from 5 to 2 bp | Show the same current rate, two labeled changes and separate outcomes. Only the original fires at 5 bp. Both fire at 2 bp. The title and numbers follow the actual period selected. | Comparison and alert transitions |
| UI02 · R02 | Select 1.03% or open Evidence | The linked passage highlights the correct comparator. Both filing dates and their original links are legible. A comparable source can be opened in two activations. | Drawer and source links |
| UI03 · R06 | Select MercadoLibre FY 2023. Enter Replay, go to the first date, return to the last and exit | Keep the chosen case where supported. Never display a later number or decision for an unavailable selection. Restore the original selection, tab and filter on exit. | Step backward and forward with the keyboard |
| UI04 · R07, R08 | Type a private assessment. Close with Escape and reopen it | Keep an in-memory draft for that case and version only. Explicit discard clears it. Never put drafts in exports or replay. Prevent repeated submissions. | Draft and export path |
| UI05 · R09 | Read the same page at a phone width and on desktop | Show status text and visible keyboard focus. Expose all controls without relying on pointer hover. Keep the chart, navigation, review and drawer usable. | 320, 390, 768 and desktop widths |
| UI06 · R05 | Read the explanation on both issuer examples | Show why the threshold changes, why the fee estimates cannot establish causation and which disclosed exclusion changes the volume calculation. Distinguish model selections from research notes. | Compare both examples to the original notes |

## Implementation sequence

1. T26 reproduces the replay switch, missing source focus and discarded drafts in the R1 desk. Add regression scenarios for UI01–UI04.
2. T27 uses the existing fact IDs and calculations to rebuild the comparison, source view and research note for UI01, UI02 and UI06. A missing endpoint gives a text comparison instead of an invented data point.
3. T28 preserves reading context, review drafts and keyboard focus for UI03 and UI04. The committed review remains separate. A draft lasts until explicit discard, save or reload.
4. T29 checks the offline and compiled builds, the narrower layouts and current API contracts. Report actual coverage and limitations separately from the historical R1 tests.

The visual defaults are design decisions. The illustrative threshold belongs to the viewing session and carries across like metrics. The reporting revision policy is unchanged.


## R1.1 verification · 18 December 2026

- UI01–02. In the portable build, lowering 5 bp to 2 bp changed the revised comparison from clear to triggered. Selecting 1.03% moved the matching Q3 2025 excerpt to the top. Selecting the issuer change opened the formula. The displayed fee ranges preserve all four decimal places from the note, including the lower limit of 125.3175 billion KZT.
- UI03. Tested switching to MercadoLibre FY 2023, entering Replay, moving to the earliest document and advancing to February 2025. Checked that the original company remained selected on exit. The first document alone produced no comparison.
- UI04. Closed and resumed an unfinished Kaspi assessment, checked a different finding and discarded the edits. With a saved synthetic assessment, checked the contents of two downloaded Markdown files. The default export excluded both private fields. The explicit private copy included both. Reload restored a clean sample.
- UI05–06. Inspected the desktop case and layouts at widths of 320, 390 and 768 CSS pixels in Chromium. Compared both research notes and inspected the recorded model selection. These checks used browser layouts, without a physical phone or a screen reader.
- [Automated results](checks-r11.txt). Six interface tests and 91 Python tests passed. The optional Playwright test was skipped. R1.1 browser checks above were performed directly on the portable build. The compiled Next.js build and TypeScript check passed. The original documents yielded 32 observations across 10 files and five findings. The pilot report reproduced exactly.
- R1 timing figures in [the original report](acceptance.md) describe the earlier interface. No new speed claim or measured analyst time saving follows from this revision.

Run the commands in the [engineering guide](../README.md#engineering-guide) to regenerate the offline snapshots and rerun the interface tests. The video is a silent walkthrough assembled from the revised website, with captions and detail crops. It shows a recorded model selection.
