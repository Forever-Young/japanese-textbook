#!/usr/bin/env python3
"""Generate chapters/ch99d-glossary.md from the word tables of the chapters.

Reads every table whose header starts with «Слово | Ромадзи» in chapters/ch01..ch32 and builds
a Japanese-Russian and a Russian-Japanese glossary with the chapter number of each word.
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CH = ROOT / "chapters"

def kata2hira(s):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)

def key_ja(w):
    w = re.sub(r"[～〜\s、,]", "", w)
    return kata2hira(w)

def key_ru(t):
    return re.sub(r"[^а-яё]", "", t.lower().replace("ё", "е")) or t.lower()

entries = {}
for p in sorted(CH.glob("ch[0-3][0-9]-*.md")):
    text = p.read_text(encoding="utf8")
    m = re.search(r"^## (\d+)\.", text, re.M)
    if not m:
        continue
    ch = int(m.group(1))
    if ch < 3:
        continue
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        if re.match(r"^\|\s*Слово\s*\|\s*Ромадзи\s*\|", lines[i]):
            hdr = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if len(cells) == len(hdr) and len(cells) >= 3:
                    word, rom = cells[0], cells[1]
                    typ = cells[2] if len(cells) == 4 else ""
                    tr = cells[-1]
                    if word and not word.startswith("---"):
                        entries.setdefault(word, (rom, typ, tr, ch))
                i += 1
            continue
        i += 1

out = []
out.append("## Приложение Г. Словарь {#glossary}\n")
out.append("В словарь вошли слова из таблиц глав 3–32. Число в последнем столбце — номер главы, где слово введено.\n")
out.append("### Японско-русский\n")
out.append("| Слово | Ромадзи | Тип | Перевод | Гл. |\n|---|---|---|---|---|")
for w, (rom, typ, tr, ch) in sorted(entries.items(), key=lambda kv: key_ja(kv[0])):
    out.append(f"| {w} | {rom} | {typ} | {tr} | {ch} |")
out.append("")
out.append("### Русско-японский\n")
out.append("| Перевод | Слово | Ромадзи | Гл. |\n|---|---|---|---|")
for w, (rom, typ, tr, ch) in sorted(entries.items(), key=lambda kv: key_ru(kv[1][2])):
    out.append(f"| {tr} | {w} | {rom} | {ch} |")
out.append("")
(CH / "ch99d-glossary.md").write_text("\n".join(out), encoding="utf8")
print(len(entries), "words")
