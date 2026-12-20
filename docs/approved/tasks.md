# Ordered task register  /  R1

**Awaiting approval. All tasks unstarted.** Estimates are engineering effort, excluding waiting for access and reviewer availability. The first eight tasks total 20 hours. All 25 total 68 hours, including the first eight. These are planning estimates subject to source complexity. Each row is a proposed single review unit. Read the referenced cases before implementation. Capture the failing example, implement the smallest change and attach validation evidence to the review.

| ID | Hours | Depends on | Work and definition of done | Acceptance |
|---|---:|---|---|---|
| T01 | 2 | Approval | Freeze the source inventory and segregate known examples, synthetic data and candidate blind documents. Record the holdout policy. | A19 |
| T02 | 2 | T01 | Define typed source and observation records with decimal and UTC round trips. | A03 A14 |
| T03 | 3 | T02 | Add immutable source storage, duplicate handling and quarantine for changed bytes. | A01 A23 |
| T04 | 3 | T03 | Import original Kaspi exhibit HTML from a local package and recover both historical values with passage locators. | A03 A17 |
| T05 | 3 | T04 | Locate the TPV chart, attach a reviewed value and refuse ambiguous labels. | A04 A08 |
| T06 | 2 | T02 | Implement exact-unit and rounding checks with invalid-period and zero-base handling. | A06 A07 A09 A24 |
| T07 | 3 | T04 T05 T06 | Pair Kaspi observations, derive both deltas and bounded fee estimates, and distinguish open cause from fact. | A03 A04 |
| T08 | 2 | T07 | Produce a reproducible Kaspi note and verify it line by line against both original exhibits. | A17 |
| T09 | 3 | T03 T06 | Extract the MercadoLibre table and note 6 from both annual reports, preserving fiscal columns. | A05 A07 |
| T10 | 2 | T07 T09 | Add documented recast handling, materiality and duplicate suppression. Verify the two growth calculations. | A05 A21 A24 |
| T11 | 3 | T03 | Implement bounded EDGAR discovery, polite retrieval, retries and manifest reconciliation. Verify live and offline paths separately. | A01 A02 A11 |
| T12 | 2 | T10 T11 | Add watchlist refresh, job status, coverage and missing-metric states. | A02 A20 |
| T13 | 3 | T10 | Enforce availability cutoffs and lineage filtering before queries, including evidence and direct links. | A13 A14 A23 |
| T14 | 3 | T12 T13 | Expose inbox, detail and evidence contracts with time-scoped cache keys. | A13 A17 A20 |
| T15 | 4 | T14 | Build the private research inbox and side-by-side evidence view. Validate source access and responsive layout. | A03 A05 A18 |
| T16 | 3 | T15 | Build dated replay with forward and backward movement, keyboard support and strict offline reports. | A13 A14 A15 A18 |
| T17 | 3 | T14 | Add immutable thesis reviews, stale-version conflicts and review reopening. | A16 |
| T18 | 3 | T14 | Add read-only investigation tools, bounded retrieval and evidence-linked model output. Record a live public-source run if available. | A11 A12 A22 |
| T19 | 3 | T18 | Reject altered quotations, out-of-window evidence, unsupported quantities and procedural instructions. | A10 A11 A15 |
| T20 | 3 | T16 T17 T19 | Connect reviews, agent status and dated exports. Verify private-note exclusion and no automatic decisions. | A10 A12 A16 A17 A22 |
| T21 | 3 | T20 | Compare warm-cache replay with physically truncated records. Exercise direct links, exports and backward navigation. | A13 A14 A15 |
| T22 | 3 | T01 T10 | Finalize the hidden pilot labels with a separate reviewer where available. Keep them inaccessible to extraction and tuning. Record unresolved labels before scoring. | A19 |
| T23 | 3 | T21 T22 | Score the frozen pilot and latest-document baseline. Record failures, counts and reproducibility details. | A19 |
| T24 | 2 | T20 | Verify offline first run, keyboard access, mobile layout and warm replay timing. | A12 A18 |
| T25 | 2 | T23 T24 | Produce the private demonstration, source package and release report with all case statuses. Verify the package from a fresh local launch. | A01 A17 A18 A19 |

## Review points

- **Before T01.** Yessim approves or edits the R1 scope, constitution, clarified requirements, technical plan and sequence. No implementation until approval.
- **After T08.** Inspect the first reconstructed Kaspi comparison. Both deltas must be reproducible and the cause must stay open unless a direct bridge has been verified. If new evidence resolves it, record a new dated case while keeping the historical unresolved one.
- **After T10.** Demonstrate that the same comparison mechanism handles an explicit MercadoLibre recast. Reject hard-coded company answers.
- **After T21.** Review backward replay, rejected suggestions and missing-source states. A leak blocks the historical replay claim.
- **After T25.** Compare the private demo with every acceptance case. Review engineering limitations and personal attribution before any release. Obtain separate permission for external publication or submission.

R2 and R3 are intentionally unscheduled. Write their requirements and new acceptance cases against measured R1 failures first.
