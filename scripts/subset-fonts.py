#!/usr/bin/env python3
"""Subset the Noto fonts to the characters used in the book (plus the kana and basic ranges).

Usage: subset-fonts.py BOOK.md OUTDIR ttf|woff2

The families are renamed to BookSans / BookSansJP so that the CSS does not depend on
fonts installed on the reader's device. Output files: BookSans-Regular.ttf, ...
"""
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
FACES = [
    ("BookSans-Regular", "NotoSans-Regular", "BookSans", "Regular"),
    ("BookSans-Bold", "NotoSans-Bold", "BookSans", "Bold"),
    ("BookSans-Italic", "NotoSans-Italic", "BookSans", "Italic"),
    ("BookSans-BoldItalic", "NotoSans-BoldItalic", "BookSans", "Bold Italic"),
    ("BookSansJP-Regular", "NotoSansJP-Regular", "BookSansJP", "Regular"),
    ("BookSansJP-Bold", "NotoSansJP-Bold", "BookSansJP", "Bold"),
]
# Always included: ASCII, Latin-1, Cyrillic, general punctuation, arrows, kana, JP punctuation, fullwidth forms.
BASE = (list(range(0x20, 0x180)) + list(range(0x400, 0x460)) + list(range(0x2010, 0x2060))
        + list(range(0x2190, 0x21A0)) + list(range(0x3000, 0x3100)) + list(range(0xFF00, 0xFFF0))
        + [0x2022, 0x2116, 0x20AC, 0x2713, 0x2717, 0x25CB, 0x00D7])


def main() -> None:
    book, outdir, fmt = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    outdir.mkdir(parents=True, exist_ok=True)
    chars = set(book.read_text(encoding="utf-8")) | set(map(chr, BASE))
    unicodes = {ord(c) for c in chars if c not in "\n\r"}
    for out, src, family, style in FACES:
        font = TTFont(FONTS / f"{src}.ttf")
        opts = subset.Options()
        opts.layout_features = ["*"]
        opts.notdef_outline = True
        opts.name_IDs = ["*"]
        opts.flavor = "woff2" if fmt == "woff2" else None
        sub = subset.Subsetter(opts)
        sub.populate(unicodes=unicodes)
        sub.subset(font)
        names = font["name"]
        for rec in list(names.names):
            if rec.nameID in (1, 16):
                rec.string = family
            elif rec.nameID in (2, 17):
                rec.string = style
            elif rec.nameID in (4,):
                rec.string = f"{family} {style}"
            elif rec.nameID == 6:
                rec.string = out
        ext = "woff2" if fmt == "woff2" else "ttf"
        font.flavor = "woff2" if fmt == "woff2" else None
        font.save(outdir / f"{out}.{ext}")
    print(f"Subset fonts written to {outdir}")


if __name__ == "__main__":
    main()
