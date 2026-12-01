#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 2 ]; then
  echo "Usage: bash scripts/publish-release.sh TAG BOOK_BASENAME" >&2
  exit 2
fi

tag="$1"
book="$2"
asset_book="${book// /.}"

published_with_books() {
  gh release view "$tag" --json isDraft,assets 2>/dev/null |
    jq -e --arg book "$book" --arg asset_book "$asset_book" '
      .isDraft == false and
      ([.assets[] | select(.state == "uploaded" and .size > 0) | .name] as $names |
        all(".pdf", ".epub"; . as $extension |
          (($names | index($book + $extension)) != null or
           ($names | index($asset_book + $extension)) != null)))
    ' >/dev/null
}

if published_with_books; then
  echo "Release $tag already has both books"
  exit 0
fi

if gh release create "$tag" "$book.pdf" "$book.epub" --verify-tag --title "$tag" --generate-notes; then
  exit 0
else
  create_status=$?
  # A concurrent run may have finished publishing after the first check.
  if published_with_books; then
    echo "Release $tag already has both books"
  else
    exit "$create_status"
  fi
fi
