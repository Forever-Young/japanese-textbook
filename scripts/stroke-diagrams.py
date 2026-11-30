#!/usr/bin/env python3
"""Generate stroke-order strips for kana from KanjiVG into assets/strokes/.

KanjiVG (c) Ulrich Apel, CC BY-SA 3.0, http://kanjivg.tagaini.net.
The generated SVG files are derivative works and keep that licence (see NOTICE.md).
Run only when the kana set changes; the result is committed.
"""
import io
import re
import urllib.request
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "strokes"
URL = "https://github.com/KanjiVG/kanjivg/releases/download/r20260714/kanjivg-20260714-main.zip"
KVG = "{http://www.w3.org/2000/svg}"
RANGES = [(0x3041, 0x3096), (0x30A1, 0x30FA)]
HEADER = """<!--
Stroke-order diagram derived from KanjiVG (r20260714).
Copyright (C) 2009-2011 Ulrich Apel. Licensed under CC BY-SA 3.0:
https://creativecommons.org/licenses/by-sa/3.0/  Source: http://kanjivg.tagaini.net
Modified: strokes split into numbered frames. This file is distributed under the same licence.
-->
"""


def codepoints():
    for lo, hi in RANGES:
        yield from range(lo, hi + 1)


def build(code: int, data: bytes) -> str:
    root = ET.fromstring(data)
    paths = [(p.get("id"), p.get("d")) for p in root.iter(f"{KVG}path")]
    numbers = []
    for t in root.iter(f"{KVG}text"):
        m = re.search(r"matrix\(1 0 0 1 ([\d.\-]+) ([\d.\-]+)\)", t.get("transform", ""))
        numbers.append((float(m.group(1)), float(m.group(2))))
    n = len(paths)
    frames = []
    for k in range(n):
        g = [f'<g transform="translate({k * 109} 0)">',
             '<rect x="1" y="1" width="107" height="107" fill="none" stroke="#c8ced6" stroke-width="1" stroke-dasharray="3 3"/>']
        for i in range(k):
            g.append(f'<path d="{paths[i][1]}" stroke="#9aa5b1"/>')
        g.append(f'<path d="{paths[k][1]}" stroke="#c0392b"/>')
        x, y = numbers[k]
        g.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="#c0392b" stroke="none" font-size="10" font-family="sans-serif" font-weight="bold">{k + 1}</text>')
        g.append("</g>")
        frames.append("".join(g))
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n{HEADER}'
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {109 * n} 109" width="{109 * n}" height="109">'
            f'<g fill="none" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round">{"".join(frames)}</g></svg>\n')


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    print("Downloading KanjiVG ...")
    with urllib.request.urlopen(URL, timeout=300) as r:
        z = zipfile.ZipFile(io.BytesIO(r.read()))
    names = {Path(n).name: n for n in z.namelist() if n.endswith(".svg")}
    count = 0
    for code in codepoints():
        name = f"{code:05x}.svg"
        if name not in names:
            continue
        (OUT / f"{code:04x}.svg").write_text(build(code, z.read(names[name])), encoding="utf-8")
        count += 1
    print(f"Wrote {count} diagrams to {OUT}")


if __name__ == "__main__":
    main()
