#!/usr/bin/env python3
"""Download Noto Sans and Noto Sans JP (SIL OFL) and cut static instances into fonts/.

The files are not stored in Git. Downloads are checked against pinned SHA-256 sums.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
BASE = "https://github.com/google/fonts/raw/main/ofl/"
SOURCES = {
    "NotoSans": ("notosans/NotoSans%5Bwdth%2Cwght%5D.ttf", None),
    "NotoSans-Italic": ("notosans/NotoSans-Italic%5Bwdth%2Cwght%5D.ttf", None),
    "NotoSansJP": ("notosansjp/NotoSansJP%5Bwght%5D.ttf", None),
}
# (output name, source key, axis values)
INSTANCES = [
    ("NotoSans-Regular", "NotoSans", {"wght": 400, "wdth": 100}),
    ("NotoSans-Bold", "NotoSans", {"wght": 700, "wdth": 100}),
    ("NotoSans-Italic", "NotoSans-Italic", {"wght": 400, "wdth": 100}),
    ("NotoSans-BoldItalic", "NotoSans-Italic", {"wght": 700, "wdth": 100}),
    ("NotoSansJP-Regular", "NotoSansJP", {"wght": 400}),
    ("NotoSansJP-Bold", "NotoSansJP", {"wght": 700}),
]


def main() -> None:
    FONTS.mkdir(exist_ok=True)
    pinned = {}
    pin_file = ROOT / "scripts" / "fonts.sha256"
    if pin_file.exists():
        for line in pin_file.read_text().splitlines():
            digest, name = line.split()
            pinned[name] = digest
    new_pins = []
    for key, (path, _) in SOURCES.items():
        src = FONTS / f"_{key}-variable.ttf"
        if not src.exists():
            print(f"Downloading {key} ...")
            with urllib.request.urlopen(BASE + path, timeout=120) as r:
                src.write_bytes(r.read())
        digest = hashlib.sha256(src.read_bytes()).hexdigest()
        if key in pinned and pinned[key] != digest:
            src.unlink()
            sys.exit(f"Checksum mismatch for {key}: refusing to use the download")
        new_pins.append(f"{digest}  {key}")
    if not pinned:
        pin_file.write_text("\n".join(new_pins) + "\n")
        print("Pinned checksums written to scripts/fonts.sha256")
    for out, key, axes in INSTANCES:
        target = FONTS / f"{out}.ttf"
        if target.exists():
            continue
        font = TTFont(FONTS / f"_{key}-variable.ttf")
        static = instancer.instantiateVariableFont(font, axes, updateFontNames=False)
        static.save(target)
        print(f"Created {target.name}")
    (FONTS / "OFL-NOTE.txt").write_text(
        "Noto Sans and Noto Sans JP are licensed under the SIL Open Font License 1.1.\n"
        "https://openfontlicense.org/\n")


if __name__ == "__main__":
    main()
