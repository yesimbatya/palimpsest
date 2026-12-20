# Private R1 · implementation decisions

Yessim approved the 0.1 specification on 17 December 2026. The original design is preserved in approved/. This addendum scopes implementation choices before the corresponding work.

* The first review surface is a local research inbox. Select a case, compare the two rate or volume baselines and inspect a passage without changing view. A five-basis-point rule is a user-editable illustration, separate from revision triage. Date controls operate in UTC. A prior period missing its later release has no discrepancy yet.
* PostgreSQL is the deployment database. SQLite is the local single-owner fallback using the same record contracts. Use immutable JSON aggregates for a source and its passages, and separate review and run records. Findings and notes are deterministic projections. At this scale, recomputing from filtered records avoids stale caches.
* Ship the Next.js static client on the API origin, plus an optional standalone HTML preview made from the same React component and saved projections. The HTML contains the complete public example set, so its replay is for illustration only. Only the API enforces historical access. No network calls, paid accounts, secrets, live scans or authenticated notes in this preview.
* Local operating mode is single-owner, bound to loopback. A deliberate user action starts any live retrieval or local model run. The later public preview uses only the portable build and its public examples.
* Freeze the separate pilot before scoring. Exclude pilot files from development-time fixtures and from the app. Retain failures in the report. Full-document checks and excerpt-only checks are separate claims.
