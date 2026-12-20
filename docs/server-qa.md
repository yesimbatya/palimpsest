# Server reliability checks · 18 December 2026

The [eight regression tests](../tests/test_server_qa.py) exercise the API and projections against a disposable database, the public excerpts and synthetic changes. Run them from the project directory after installing the Python requirements.

```sh
python -m unittest tests.test_server_qa -v
```

| Case | Observation and required behavior |
|---|---|
| A14 · R06 | A date-only release passed the visibility check but failed during comparison. The projection now uses the following local midnight in UTC throughout. With Hong Kong as the test zone, a November 9 source is absent at 15:59:59 UTC and eligible at 16:00:00 UTC. Missing or invalid zones keep it out. |
| A14 · R06 | A malformed offset could roll into another hour, and UTC underflow produced an internal error. These requests now return 422. A valid offset resolves to the same instant as the UTC equivalent. |
| A09 · R03 | A volume from another segment could still contribute a fee estimate. The calculation requires a compatible scope, segment, duration, currency and unit. A mismatch leaves the supported estimate intact and flags the other one for review. |
| A09 · R03 | An issuer’s definition change could hide the reason a growth calculation was unavailable. A zero denominator now gets a separate coverage issue for its own source. The definition change stays visible. |
| A13, A15 · R06 | With two successive reviews, list, detail and private export show only the decision eligible at each cutoff. Public exports never include either assessment. The original behavior passed this check. |
| A16 · R07, R08 | Another tab can change a saved assessment before export. The notes endpoint accepts optional query parameters `version` and `review_id`. A mismatch with the eligible snapshot returns 409 and no note. Callers that omit both still get the latest eligible version. Private text still requires `include_private=true`. |
| A04 · R05 | The exported Kaspi note now identifies the issuer’s explanation for the annual move and keeps the historical revision unresolved. This annotation requires the pinned K3 fingerprint, period and calculations. It disappears if the source fingerprint changes. |

All eight tests passed in the targeted run. Verification against the ten archived originals also reproduced the existing 32 observations, five findings and manifest. The historical pilot was unchanged. These checks do not measure generalization to new companies, live data availability or analyst time savings.
