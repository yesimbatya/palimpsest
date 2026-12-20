# Technical plan  /  0.1

**Private R1.** The first proof must process actual source documents. Stored expected answers belong to the evaluation set and must never serve as extraction rules.

## Data flow and boundaries

1. **Acquire.** Resolve the two allowlisted issuer identifiers, KSPI 1985487 and MELI 1099590. Discover SEC filings through submissions metadata, including relevant 6-K exhibits, 20-F and 10-K filings. Accept explicitly listed investor-relations PDFs and operator-supplied copies with provenance. Verify the embedded issuer and reporting period. The refresh button starts a bounded job. No unattended service is required to try R1.
2. **Archive.** Save immutable bytes locally by SHA-256 with accession, canonical URL, MIME, source family, publication evidence, retrieval instant and parser version. Group HTML and PDF renderings of the same disclosure as one source family. Recheck changed content, with a separate record for each hash. Unverified copies stay out of historical claims.
3. **Locate.** Parse HTML sections, table headers, footnote references and PDF page coordinates. Prefer tabular text. Use XBRL context when it actually represents the same metric. A chart-only number requires visual verification or a second matching representation. Record the review method. Never pretend a manually checked chart was extracted automatically.
4. **Compare.** Select eligible records before retrieval or reasoning. Resolve a candidate pair by issuer, metric family, exact start and end dates, then check basis. Preserve incompatible candidates for review. Normalize decimal scales and check calculations independently. Match by definition and segment, never by string similarity alone.
5. **Investigate.** A read-only assistant can request eligible passages from the supplied evidence set, propose a reason and ask what could falsify it. Limit each run to three retrieval rounds, at most twelve passages and one repair attempt. The model receives no web, shell, database-write or delivery tools. Return claim kind, source IDs, passage offsets, supported fact IDs, reasoning and one follow-up question. Reject unknown IDs, unsupported amounts, missing spans and out-of-window evidence. Text overlap cannot prove causality. Require analyst confirmation of the meaning of a cited bridge.
6. **Review.** Present an inbox, a case workspace and a dated replay control. On a narrow screen stack the evidence below the claim. Show the reviewed reason, evidence coverage and any unavailable features. Exports use the same selected record set. Record manual overrides separately.
7. **Reproduce.** Publish a private package containing the source manifest, dependency locks, local launch instructions, evaluation output and a short walkthrough. A minimal offline bundle can include short attributed excerpts, derived facts and links. Full downloaded reports stay in local storage unless redistribution rights are established.

## Technology decisions

A typed Python service owns analysis and a single PostgreSQL database stores structured history, full-text search, reviews and jobs. Use Python Decimal and exact timezones. A Next.js TypeScript client renders returned evidence and formulas. A local object directory stores source bytes outside the web root. A small worker consumes database jobs with idempotency keys. Docker Compose is the proposed local launch target. Use HTML parsing and PyMuPDF first. Add document OCR or vector retrieval only after a measured miss justifies the dependency. No paid feed, public hosting or outbound LLM service is assumed. A local model adapter is preferred where available.

## Record contracts

| Entity | Required fields and invariant |
|---|---|
| SourceVersion | ID, issuer, accession or issuer reference, family ID, URL, SHA-256, MIME, available-at UTC or unknown, time precision, timezone evidence, retrieved-at UTC. Immutable bytes. |
| Passage | ID, version ID, stable section or table path, coordinates or page if PDF, raw span, text hash. Locators must recover the referenced fact. |
| Observation | ID, passage IDs, issuer, fiscal interval, metric, segment, currency, scale, raw string, normalized decimal, precision, scope, definition ID, current or comparative role, verification method. A later comparative is a separate row. |
| Finding | ID, type, input IDs, computed values, formula version, comparable status, cause status, eligible-from time, priority reasons and source coverage. Never backdate earlier than the latest dependency. |
| Analysis | ID, finding ID, source IDs, mode, generated-at UTC, prompt and model versions, validation state, rationale and open question. Live generations stay outside strict historical replay. |
| Review | ID, analyst, finding version, thesis, disposition, reason, created-at UTC, private flag, superseded ID. Append-only. |
| Run | ID, frozen manifest hash, rule and parser versions, cutoff, issuer set, coverage, timings and failures. Count attempted documents separately from successful ones. |

## API boundary

All reads use the same private service. Dates are ISO 8601 with offsets. Percentages and monetary values travel as decimal strings with explicit units. Unknown values are null with a reason. Any record beyond the authorized time slice is indistinguishable from a nonexistent record.

| Method and path | Input | Result |
|---|---|---|
| POST /v1/refresh | Issuer IDs, approved source manifest or discovery mode, idempotency key | 202 and run ID. A retry returns the same job. |
| GET /v1/runs/{id} | Run ID | State, attempted and processed counts, errors and stale sources. Operational view only, excluded from replay. |
| GET /v1/findings | Issuer, cutoff, mode, cursor | Eligible findings and coverage for that window. Pagination is time-scoped. |
| GET /v1/findings/{id} | Cutoff and mode | Versioned observations, formula, evidence links, permitted reviews and open issues. |
| GET /v1/passages/{id} | Cutoff and mode | Bounded text or chart region and source locator. Protected by the same time filter. |
| POST /v1/investigations | Finding ID, frozen evidence set and approved model mode | Validated draft or a typed unavailable or rejected outcome. Disabled in historical mode. |
| POST /v1/reviews | Finding version, thesis, disposition, reason, private flag | Appended review. A stale version returns 409 and prompts a refresh. |
| GET /v1/notes/{id} | Cutoff, mode, include-private default false | Markdown download. Only the owner can opt in to private notes. |

Invalid requests return 422 with field reasons. Missing or ineligible resources return 404. Model outages leave deterministic resources intact. Offline fixtures use the same response shapes. Only the local owner can write reviews or start refreshes. Any future public demo must be read-only.

## Arithmetic, priority and time rules

- Convert percent numerals to basis points by multiplying by 100. A rate difference is current minus baseline. Relative growth requires a positive, comparable baseline. Compute with at least 28 significant digits and round for display only, using decimal half-up. An illustrative mixed comparison needs an explicit warning and comparable physical units.
- Use half a last displayed increment on each side of an approximate value to test possible rounding. A documented exact value has a zero-width interval. For nonnegative factors, bound a product with the products of the lower and upper endpoints. Never promote an overlap to equality.
- Thresholds in R03 use absolute movement. For an amount use absolute change divided by the absolute original amount. Flag a zero base for human review. A documented definition change takes priority even when the values match. Keep unsupported or incompatible data in review.
- Distinguish a historical revision from the subsequent year-over-year movement. A later issuer comparator does not establish a specific reason for the revision. Never substitute group-level revenue for a metric-specific fee numerator.
- For strict replay, filter source availability, decision timestamps, joins, citation lists, counts, caches, exports and full-text indexes before retrieval. Cache by eligible manifest digest, issuer, mode, cutoff, rule version and permissions. Use deterministic reconstruction from eligible sources only. Historical observations may be extracted today, but the UI must identify the result as a reconstruction. No modern narrative, model memory, future alias mapping or analyst hindsight may enter the replay.
- Accept only approved HTTPS origins and document types, recheck redirects and limit size and parsing time. Identify the EDGAR client with an appropriate contact and use a shared limit of two requests per second, below the SEC's published ceiling. Back off on errors and stop on access denials. If blocked, use a provenance-checked manual import and disclose the live limitation.

## Evaluation protocol

**R1 engineering review.** Run every applicable acceptance case and list each as passed, failed or untested. Demonstrate K1–K4 and M1–M2. In addition, freeze a small blind pilot of at least 12 other real comparison opportunities, including at least four unchanged and four changed observations. Reserve complete disclosure families together, including pairs sharing a document, and freeze the candidate split before tuning. Use additional periods independent of the design cases. If the coverage cannot support the pilot, report the shortfall instead of duplicating cases or filling it with synthetic examples. Have a second reviewer validate labels before calling the pilot independently checked. A pilot without a second reviewer remains provisional. Neither known example counts toward the blind score.

**R2 generalization target.** Freeze at least 50 distinct, independently verified real changes across 8–12 issuers, plus at least 50 unchanged controls. Keep at least two whole issuers out of tuning. Include ordinary consecutive quarters, revised definitions and incomplete cases. Record the selection process, natural prevalence if known and the effect of any enriched sample. Report both an all-cases score and an unseen-issuer score. Do not claim population performance from a selected sample.

**Scoring.** A true positive matches issuer, metric, exact period, release pair and correct change class. Deduplicate repeated presentations. Extra alerts are false positives. A missed or abstained qualifying change is a false negative. Precision = TP/(TP+FP). Recall = TP/(TP+FN). Report abstention and processed-source coverage beside both. Numeric accuracy is correctly normalized accepted values divided by all accepted values, checked against source and displayed precision. Citation accuracy is supported material claims divided by all material claims, counting missing citations as errors. Report raw denominators, undefined ratios and 95% Wilson intervals for proportions where applicable. Compare against a latest-document-only baseline. Record independent review disagreements and adjudication.

**Minimum evidence to claim readiness.** Require both examples to match, no leakage in any tested path, every displayed material claim traceable and every deterministic safety check passed. R2 targets are 100% citation accuracy, at least 99% accepted numeric accuracy, 90% precision and 80% recall. They are goals, not measured results. Clearly mark untested live model or live ingestion capabilities. A model-free preview may be shown as such, but cannot be described as a verified live AI agent. Report the time and actions required to verify each case against manual review without inventing savings.
