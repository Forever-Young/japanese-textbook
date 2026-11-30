#!/usr/bin/env python3
"""Join the title block and chapters/ch*.md into one Markdown file (default build/book.md)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def assemble() -> str:
    # the glossary is generated from the word tables of the chapters
    subprocess.run([sys.executable, str(ROOT / "scripts" / "make-glossary.py")], check=True, stdout=subprocess.DEVNULL)
    parts = [(ROOT / "chapters" / "_title.md").read_text(encoding="utf-8")]
    for path in sorted((ROOT / "chapters").glob("ch*.md")):
        parts.append(path.read_text(encoding="utf-8"))
    return "\n\n".join(p.strip("\n") for p in parts) + "\n"


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "book.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(assemble(), encoding="utf-8")
    print(out)
