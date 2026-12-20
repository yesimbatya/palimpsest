# Recover a local research journal

A researcher has saved a second opinion on Kaspi, recorded a question about the evidence and finished an issuer refresh. After losing the laptop, they want to reopen the same journal on another machine and retain the history behind the latest opinion.

## Recovery contract · 20 December 2026

| Check | Given and action | Required observation |
|---|---|---|
| B1 | Back up a working SQLite journal with committed changes, including WAL data | Take a single consistent read. Preserve sequence, keys, bodies and review links. Skip no application records. Fail on missing or unsupported schemas and incomplete refreshes. |
| B2 | Validate a backup alone, compare it with a workspace, or pin a known receipt | Reject malformed, altered, truncated, wrong-version or mismatched data. If the workspace has advanced, comparison fails without invalidating the historical snapshot. |
| B3 | Restore into a new workspace and reopen the app | Findings and review history match. A stale writer is still rejected. Investigation records preserve their evidence, including unsuccessful attempts. The backup never runs SQL or requests a model. |
| B4 | Supply a broken review chain, orphan investigation, false quotation, or incorrect finding version | Reject before publication. A recomputed checksum alone cannot bypass the consistency checks. |
| B5 | Retry a backup or restore with a name already in use, including a symlink, or interrupt preparation | Never overwrite an existing file or directory. Staging uses private temporary storage and only complete validated output becomes visible at the final file path. |
| B6 | Supply a database override or a file with private text that cannot be read | Return a failure code without disclosing file contents, credentials, notes, paths or tracebacks. Successful receipts report only counts and a journal checksum. |

The sequence is read and inspect (B1, B4), serialize and pin (B2), rebuild with this release’s schema and compare every field before publication (B3, B5), then exercise success and failure through the command line (B6).

## Use a separate, private backup location

This tool is for the server’s standard single-owner SQLite workspace on a trusted local macOS or Linux filesystem with hard links. Use the same application release on both machines. Any nonempty `DATABASE_URL` blocks the tool, including a URL pointing to a different SQLite database. The standalone HTML stores no persistent journal. Never use this procedure to back up PostgreSQL.

**The file contains plaintext private notes and may contain local paths.** Keep it on an encrypted volume outside the project and any shared directory. Back up the file separately from the laptop, restrict access, and retain the receipt in a separate trusted location. The checksum detects damage and identifies the exact journal snapshot. It provides no encryption or publisher authentication.

Stop the app after any refresh has finished. Activate the application's Python environment in the project root. Choose a new filename inside an existing private directory.

```sh
python -m engine.recovery backup "$HOME/private-backups/research-01.pal"
python -m engine.recovery verify "$HOME/private-backups/research-01.pal" --against-home "${PAL_HOME:-$HOME/.palimpsest}"
```

Backup defaults to `PAL_HOME`, then `~/.palimpsest`. Supply `--home /absolute/workspace` to select a specific journal. Save the printed `sha256` field. Verification without `--against-home` checks the snapshot alone. To check that an offsite copy matches the saved receipt and restore it, replace the placeholder with those 64 hexadecimal characters.

```sh
receipt='replace-with-the-saved-journal-checksum'
python -m engine.recovery verify "$HOME/private-backups/research-01.pal" --expect "$receipt"
python -m engine.recovery restore "$HOME/private-backups/research-01.pal" "$HOME/recovered-research" --expect "$receipt"
PAL_HOME="$HOME/recovered-research" python manage.py
```

This format supports serialized snapshots up to 64 MiB. The destination must be a new directory under an existing private parent. No existing workspace can be overwritten, including an empty directory. Inspect the latest saved assessment in the recovered app before changing your regular launch configuration. Keep the original workspace and backup. A successful recovery includes every committed record from the chosen snapshot. It cannot reconstruct later changes.

## Failure and scope

Check the receipt, paths, destination permissions and application version if a command fails. Do not edit the backup or retry over your original data. If a snapshot is damaged, use another known copy. An unmatched queued job indicates an unfinished refresh. Allow it to finish first. If the process died during a refresh, preserve the entire stopped workspace and investigate the incomplete job before choosing an earlier verified snapshot.

The journal includes source metadata and extracted observations, refresh jobs and outcomes, assessments and investigation records. Raw filings under `archive/`, model weights, the application itself, environment settings, exports, browser drafts and spreadsheet data are separate. Copy the stopped workspace's archive independently if exact filing bytes matter. Archived path strings in the journal remain historical metadata. The tool never follows them or rewrites them. It checks internal consistency without re-fetching the issuer originals or proving the analyst’s reasoning. Only restore your own trusted files.

Run `python -m unittest -v tests.test_recovery` for local drills using synthetic reviews. Set `PALIMPSEST_ORIGINALS` to the [ten archived originals](raw-check.md) to enable the additional recovery drill with real source metadata and detached archive paths.
