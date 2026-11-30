#!/usr/bin/env python3
"""Check the built books.

EPUB: every XHTML file is well-formed; every character used in the text has a glyph in the
embedded fonts (otherwise readers show empty boxes); every referenced image exists.
PDF (if present): all fonts are embedded and no character is missing in the source fonts.
"""
import io
import re
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
EPUB = ROOT / "Japanese textbook.epub"
PDF = ROOT / "Japanese textbook.pdf"
IGNORED = set("\n\r\t  ​﻿")  # whitespace and invisible characters
errors: list[str] = []


def cmap_of(data: bytes) -> set[int]:
    return set(TTFont(io.BytesIO(data)).getBestCmap())


def check_epub() -> None:
    with ZipFile(EPUB) as z:
        names = z.namelist()
        docs = [n for n in names if n.endswith(".xhtml")]
        if not docs:
            errors.append("EPUB contains no XHTML documents")
            return
        covered: set[int] = set()
        fonts = [n for n in names if n.lower().endswith((".ttf", ".otf", ".woff", ".woff2"))]
        if not fonts:
            errors.append("EPUB has no embedded fonts")
        for n in fonts:
            covered |= cmap_of(z.read(n))
        used: dict[int, str] = {}
        for n in docs:
            root = ElementTree.fromstring(z.read(n))
            text = "".join(root.itertext())
            for ch in text:
                if ch not in IGNORED:
                    used.setdefault(ord(ch), n)
            for el in root.iter():
                src = el.get("src") or (el.get("href") if el.tag.endswith("}image") else None)
                if src and not re.match(r"^(https?:|data:|#)", src):
                    target = (Path(n).parent / src.split("#")[0])
                    parts = []
                    for p in target.parts:
                        if p == "..":
                            if parts:
                                parts.pop()
                        elif p != ".":
                            parts.append(p)
                    if "/".join(parts) not in names:
                        errors.append(f"{n}: missing resource {src}")
        missing = sorted(c for c in used if c not in covered)
        for c in missing:
            errors.append(f"EPUB: no glyph for U+{c:04X} {chr(c)!r} (first used in {used[c]})")
        print(f"EPUB: {len(docs)} XHTML documents, {len(fonts)} fonts, {len(used)} distinct characters checked")


def check_pdf() -> None:
    out = subprocess.run(["pdffonts", str(PDF)], capture_output=True, text=True, check=True).stdout.splitlines()[2:]
    if not out:
        errors.append("PDF has no fonts")
    for line in out:
        cols = line.split()
        # columns from the right: emb sub uni object ID(2)
        if len(cols) >= 7 and cols[-5] != "yes":
            errors.append(f"PDF font not embedded: {line.strip()}")
    source_fonts = set()
    for f in (ROOT / "fonts").glob("Noto*-*.ttf"):
        source_fonts |= cmap_of(f.read_bytes())
    book = (ROOT / "build" / "book.md").read_text(encoding="utf-8")
    missing = sorted({ord(c) for c in book if c not in IGNORED} - source_fonts)
    for c in missing:
        errors.append(f"PDF: no glyph for U+{c:04X} {chr(c)!r}")
    print(f"PDF: {len(out)} fonts, all embedded: {not any('not embedded' in e for e in errors)}")


if EPUB.exists():
    check_epub()
else:
    print("EPUB not built, skipped")
if PDF.exists():
    check_pdf()
else:
    print("PDF not built, skipped")
if errors:
    print("\n".join(errors[:40]), file=sys.stderr)
    sys.exit(1)
print("OK")
