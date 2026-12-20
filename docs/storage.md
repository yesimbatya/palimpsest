# Storage verification · R1

The portable launch uses a SQLite file so an analyst can work offline without a database server. Passing a PostgreSQL connection URL in `DATABASE_URL` selects psycopg 3. Choose a private local data directory or database. The journal contains analyst notes in plaintext.

Both backends append JSON records under unique (kind, ID) keys. A finding admits one initial review and one successor per previous review. Database constraints reject competing writes, even from independent connections. The application serializes different refreshes within a single API process. Use one service worker per workspace.

## Checked on 17 December 2026

- The storage suite passed 7 SQLite tests and 6 PostgreSQL tests. These cover duplicate jobs under contention, immutable reads, stale and simultaneous reviews, invalid values, and parameterized lookups. The seventh SQLite test checks the in-memory path.
- A separate FastAPI TestClient run against PostgreSQL 16.2 with psycopg 3.3.10 returned five findings. Kaspi Q3 2025 produced −8 and −2 bp, and MercadoLibre FY 2023 produced 7.57% and 34.02% growth on the two comparison bases. The Kaspi case changed from HTTP 404 to 200 at 12:00:06 UTC on 9 November 2026.
- The first review returned 201 and a stale resubmission returned 409. The export excluded the private reason by default and included it on explicit request. Two calls using one refresh key invoked a simulated failed retrieval once. Reopening the application retained ten sources, one review, one job, its outcome and an offline investigation record. This smoke test did not contact an external provider.
- The disposable database used the initdb and pg_ctl helpers from pgserver 0.1.4, SCRAM authentication and a random loopback TCP port. The sandbox did not allow Unix sockets. Shutdown and removal of the temporary cluster were verified.

## Recheck

Run `python -m unittest -v tests.test_store` from the project root. To include PostgreSQL, set `PALIMPSEST_TEST_POSTGRES` to a dedicated disposable database URL before running the same command. The tests leave synthetic records in the database. Use a separate empty disposable database for the application smoke test.

For a quick endpoint check, set `DATABASE_URL` to that second database and run this from the project root.

```python
import os
from fastapi.testclient import TestClient
from engine.api import create

app = create(dsn=os.environ["DATABASE_URL"])
with TestClient(app) as client:
    rows = client.get("/v1/findings").json()["findings"]
    pairs = {(r["issuer"], r["period"]): (r["mixed"], r["consistent"]) for r in rows}
    assert pairs["KSPI", "2025Q3"] == ("-8", "-2")
    assert pairs["MELI", "2023FY"] == ("7.57", "34.02")
app.state.db.close()
```
