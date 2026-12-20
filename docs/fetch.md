# Optional SEC refresh for a local watchlist

An analyst monitors two US issuers and wants a fresh input folder for [annual review](daily.md). A failed refresh should leave the previous set untouched. The analyst supplies the CIKs, a new directory and a contact in the `SEC_USER_AGENT` environment variable. The command runs only when invoked.

| ID | Scenario | Required result |
|---|---|---|
| Q1 | Two distinct one-to-ten digit CIKs with an organization and email | Request the matching SEC Companyfacts documents over TLS, one at a time, at least one second apart. Preserve exact JSON bytes as CIK followed by ten digits and .json. |
| Q2 | Invalid CIK, duplicate, more than 25 CIKs, invalid contact, symlink or existing destination | Fail before requests. Never echo the contact, path, remote response text or credentials. |
| Q3 | Redirection, throttling, network error, incomplete response, bad JSON, wrong issuer or unsupported file | Stop immediately. Never follow links or retry automatically. No subset is committed. |
| Q4 | Second input fails, process is interrupted, or output appears mid-run | Publish a complete new directory in one rename or no usable set. Never overwrite other local files. |
| Q5 | Accepted data reaches the review workflow | The browser and folder scanner can read the same files. Only the scanner decides whether an annual comparison is eligible. |

Implement with the project's locked HTTP client, explicit HTTPS origin, bounded streaming and an exclusive local directory reservation. Tests use simulated responses, including late failures. There is no automatic refresh task or contact in the release.

## From two CIKs to a local note

Install the Python and Node dependencies in the [engineering guide](../README.md#engineering-guide). Work in a trusted, private folder on a local POSIX filesystem. Both the new output directory and report must have unused names. In your shell environment set `SEC_USER_AGENT` to your organization followed by a space and a monitored contact email, following the [SEC fair access guidance](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data). Keep the contact out of scripts and source control.

The first command below makes a network request for each of Johnson & Johnson and IBM. The second command runs locally only after the entire refresh succeeds.

```sh
python scripts/fetch-facts.py --output ../facts-01 200406 51143 &&
  node scripts/run-scan.mjs --input ../facts-01 --output ../review-01.md --since 2026-01-01
```

The new folder contains `CIK0000200406.json` and `CIK0000051143.json`. Open either JSON file in the browser's annual filing scan, or use the Markdown report to inspect all issuers. The optional `--since` date includes comparisons where the later filing is on or after that day. It leaves the earlier numbers available. Omit it for the complete available history. Choose another new folder and report for the next review.

## Boundaries and failure handling

- The network step sends each requested CIK and the user-agent header to [SEC Companyfacts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) at `https://data.sec.gov`. A request can reveal an interest in an issuer. No reviews or portfolio data are inputs. Local diagnostics omit the contact, paths, identifiers and response body.
- Supply 1–25 distinct CIKs. Each request uses the same fixed HTTPS host and no redirects, environment proxies or automatic retries. A single run waits one second between issuers. Avoid running multiple copies concurrently. Stop and check SEC guidance after a denial or throttling response.
- Each raw file is limited to 25 MiB. The client requests uncompressed JSON with a ten-second connection timeout, a twenty-second read timeout and a sixty-second elapsed check while receiving chunks. Duplicate object keys, malformed UTF-8, absent US GAAP data and an incorrect issuer stop the batch.
- Files are first written into a private sibling directory. A complete batch moves into the newly reserved location by a single directory rename. A network failure never leaves a usable subset. A crash or power outage can leave a hidden staging directory or empty reservation. Verify local state after interruption and choose a fresh name before trying again.
- Fetch exit 0 means the full set was saved. Exit 1 indicates network, validation or storage failure, 2 indicates invalid arguments or contact configuration, and 130 indicates an interrupted refresh. Never scan an unsuccessful attempt. The scanner has separate exit codes. Its exit 2 means the report is incomplete and its coverage section needs review.

## Verification

Run `python -m unittest tests.test_fetch_facts -v` after installing the frontend dependencies. Nine tests passed with simulated HTTP responses, including a second-file timeout, a concurrent destination and a synthetic two-filing comparison through the actual Node scanner. The report showed −5.00% against the original number and +18.75% against the later baseline. All twelve previously saved [panel](universe.md) responses also passed the local identity and structure check. The new command has not been run against a live SEC endpoint. Network availability and access from the analyst’s machine remain untested.
