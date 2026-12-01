# Sourced by the build scripts: pick tools from .venv when it exists.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ -x "$ROOT/.venv/bin/python" ]; then
  PY="$ROOT/.venv/bin/python"
  PATH="$ROOT/.venv/bin:$PATH"
else
  PY="python3"
fi
export PY ROOT
if ! command -v pandoc >/dev/null 2>&1; then
  echo "Missing pandoc. Install it with: brew install pandoc" >&2
  exit 1
fi
if [ ! -f "$ROOT/fonts/NotoSansJP-Regular.ttf" ]; then
  "$PY" "$ROOT/scripts/fetch-fonts.py"
fi
REFERENCE_VERSION="$(bash "$ROOT/scripts/version.sh")"
export REFERENCE_VERSION
export JAPANESE_BOOK_BUILT_AT="$(TZ=Europe/Madrid date '+%d.%m.%Y %H:%M:%S %Z')"
BOOK="$ROOT/build/book.md"
"$PY" "$ROOT/scripts/assemble.py" "$BOOK" >/dev/null
export BOOK
