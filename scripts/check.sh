#!/bin/sh
# Run from any folder, with the project's Python environment active.
set -eu
cd "$(dirname "$0")/.."
export NEXT_TELEMETRY_DISABLED=1
python -m unittest discover -v
python evaluate.py --markdown | diff -u pilot/results.md -
if [ -n "${PALIMPSEST_ORIGINALS:-}" ]; then
  python verify_originals.py "$PALIMPSEST_ORIGINALS"
fi
if [ -n "${PAL_KASPI_ANNEX:-}" ]; then
  python scripts/verify_kaspi.py "$PAL_KASPI_ANNEX"
fi
if [ -n "${PAL_MSFT_ORIGINALS:-}" ]; then
  python scripts/verify_msft.py "$PAL_MSFT_ORIGINALS"
fi
python -m unittest discover -s validation/panel -v
python -m unittest discover -s validation/filings -v
python validation/panel/check_panel.py
if [ -n "${PAL_PANEL_ORIGINALS:-}" ]; then
  python scripts/universe.py "$PAL_PANEL_ORIGINALS"
  if [ -n "${PAL_PANEL_FILINGS:-}" ]; then
    python validation/filings/verify.py "$PAL_PANEL_ORIGINALS" "$PAL_PANEL_FILINGS"
  fi
else
  python scripts/universe.py
fi
if [ -n "${PAL_OUTSIDE_ORIGINALS:-}" ]; then
  python validation/external/project.py "$PAL_OUTSIDE_ORIGINALS"
fi
if [ -n "${PAL_OUTSIDE_FILINGS:-}" ]; then
  python validation/external/verify_statements.py "$PAL_OUTSIDE_FILINGS"
fi
python bundle.py
if [ ! -d web/node_modules ]; then
  echo 'Install frontend dependencies with (cd web && npm ci) first.' >&2
  exit 1
fi
node --test scripts/check-*.mjs
python scripts/score.py | diff -u docs/score.md -
(
  cd web
  npm run build
  npm run typecheck
  npm run preview
)
python scripts/smoke.py
