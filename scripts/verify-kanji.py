#!/usr/bin/env python3
"""Check on/kun readings in the kanji tables (ch08, ch09) against kanjiapi.dev (KANJIDIC2)."""
import glob, json, os, re, sys, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KATA = re.compile(r'[ァ-ヶー]+')
HIRA = re.compile(r'[ぁ-ん]+')

def fetch(k):
    url = 'https://kanjiapi.dev/v1/kanji/' + urllib.parse.quote(k)
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'textbook-check'}), timeout=20) as r:
        return json.load(r)

bad = 0; n = 0; tot = [0]
for path in sorted(glob.glob(os.path.join(ROOT, 'chapters', 'ch0[89]*.md'))):
    for line in open(path, encoding='utf-8'):
        if not line.startswith('| ') or not re.match(r'\| [一-龥] \|', line):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        k = cells[0]
        if len(cells) < 3:
            continue
        try:
            d = fetch(k)
        except Exception as e:
            print('ERR', k, e); continue
        n += 1
        on = set(d['on_readings']); kun = {re.sub(r'[.\-]', '', x) for x in d['kun_readings']}
        kun_stem = {re.sub(r'\..*', '', x).replace('-', '') for x in d['kun_readings']}
        ours_on = KATA.findall(cells[1])
        ours_kun = re.findall(r'([ぁ-ん]+)(?:\(([ぁ-ん]+)\))?', re.sub(r'\*[^*]*\*', '', cells[2]))
        tot[0] += len(ours_on) + len(ours_kun)
        for o in ours_on:
            if o not in on:
                bad += 1; print('ON?', k, o, 'KANJIDIC:', sorted(on), '|', d['meanings'][:3])
        for base, tail in ours_kun:
            full = base + tail
            if not any(full == x or base == x or full == x.rstrip('い') for x in kun | kun_stem):
                bad += 1; print('KUN?', k, full, 'KANJIDIC:', sorted(kun), '|', d['meanings'][:3])
print(tot[0], "readings;", n, 'kanji checked,', bad, 'questions')
