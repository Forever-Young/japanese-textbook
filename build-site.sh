#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/scripts/env.sh"
OUTDIR="${1:-$ROOT/site}"

VERSION="$REFERENCE_VERSION"
BUILT_DATE="$(TZ=Europe/Madrid date '+%d.%m.%Y')"
rm -rf "$OUTDIR"
mkdir -p "$OUTDIR/assets"
cp "$ROOT/site.css" "$OUTDIR/site.css"
cp "$ROOT/winter.css" "$ROOT/winter.js" "$OUTDIR/"
cp "$ROOT/Japanese textbook.pdf" "$ROOT/Japanese textbook.epub" "$OUTDIR/" 2>/dev/null || true
cp "$ROOT/favicon.svg" "$ROOT/favicon-48.png" "$ROOT/apple-touch-icon.png" "$OUTDIR/"
cp "$ROOT/og-image.png" "$OUTDIR/"
cp -R "$ROOT/assets/strokes" "$OUTDIR/assets/strokes"
cp -R "$ROOT/assets/mnemonics" "$OUTDIR/assets/mnemonics"
"$PY" "$ROOT/scripts/subset-fonts.py" "$BOOK" "$OUTDIR/fonts" woff2
JA_DIR="$(mktemp -d)"
trap 'rm -rf "$JA_DIR"' EXIT
"$PY" "$ROOT/scripts/build-site.py" "$OUTDIR" "$VERSION" "$BUILT_DATE" "$JA_DIR"
V="$(cat "$OUTDIR/.asset-v")"
rm "$OUTDIR/.asset-v"

# Full-text search index (Pagefind). Optional: without it the search box is hidden.
if command -v npx >/dev/null 2>&1; then
  npx --yes pagefind@1.6.0 --site "$OUTDIR" --output-path "$OUTDIR/pagefind-$V" --force-language ru \
    && npx --yes pagefind@1.6.0 --site "$JA_DIR" --output-path "$OUTDIR/pagefind-ja-$V" --force-language ja \
    || echo "Pagefind failed; the site works without search." >&2
else
  echo "npx not found; skipping the search index." >&2
fi
