#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/scripts/env.sh"
OUTPUT="${1:-$ROOT/Japanese textbook.epub}"
FONTDIR="$ROOT/build/fonts-epub"
"$PY" "$ROOT/scripts/subset-fonts.py" "$BOOK" "$FONTDIR" ttf
mkdir -p "$(dirname "$OUTPUT")"
cd "$ROOT"
pandoc "$BOOK" --from=markdown --lua-filter="$ROOT/filters/build-timestamp.lua" --lua-filter="$ROOT/filters/kana.lua" --lua-filter="$ROOT/filters/exercise-keys.lua" --lua-filter="$ROOT/filters/ruby.lua" \
  --lua-filter="$ROOT/filters/epub-filter.lua" --to=epub3 \
  --metadata title="Японский с нуля: учебник до уровня N5 (A1–A2)" --metadata lang=ru \
  --toc --toc-depth=2 --split-level=2 --css="$ROOT/epub.css" \
  --epub-embed-font="$FONTDIR/BookSans-Regular.ttf" --epub-embed-font="$FONTDIR/BookSans-Bold.ttf" \
  --epub-embed-font="$FONTDIR/BookSans-Italic.ttf" --epub-embed-font="$FONTDIR/BookSans-BoldItalic.ttf" \
  --epub-embed-font="$FONTDIR/BookSansJP-Regular.ttf" --epub-embed-font="$FONTDIR/BookSansJP-Bold.ttf" \
  --output="$OUTPUT"
echo "Created $OUTPUT"
