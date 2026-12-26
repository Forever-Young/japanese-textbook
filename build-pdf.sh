#!/usr/bin/env bash
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/scripts/env.sh"
OUTPUT="${1:-$ROOT/Japanese textbook.pdf}"
command -v weasyprint >/dev/null 2>&1 || { echo "Missing WeasyPrint. See README.md." >&2; exit 1; }
HTML="$ROOT/build/book.html"
BOOK_RUBY=inline pandoc "$BOOK" --from=markdown --lua-filter="$ROOT/filters/build-timestamp.lua" --lua-filter="$ROOT/filters/kana.lua" --lua-filter="$ROOT/filters/exercise-keys.lua" --lua-filter="$ROOT/filters/ruby.lua" \
  --lua-filter="$ROOT/filters/build-toc.lua" --lua-filter="$ROOT/filters/table-widths.lua" --to=html5 --standalone --metadata title="" --metadata lang=ru \
  --css="$ROOT/book.css" --output="$HTML"
weasyprint --base-url "$ROOT/" "$HTML" "$OUTPUT"
echo "Created $OUTPUT"
