#!/usr/bin/env python3
"""Check the word tables of the chapters against Jisho (JMdict) online.

For each word in a "Слово | Ромадзи | Тип | Перевод" table it asks the Jisho API, finds the entry
whose reading or spelling matches the word and compares the reading with our romaji (long vowels
collapsed, so ou/oo/ō do not give false alarms). Prints words that are missing or read differently,
and the JLPT level Jisho gives. Only the Japanese words are sent to the service.

Usage: python3 scripts/verify-jisho.py [report.json]
"""
import glob
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BASE = {
    'あ': 'a', 'い': 'i', 'う': 'u', 'え': 'e', 'お': 'o',
    'か': 'ka', 'き': 'ki', 'く': 'ku', 'け': 'ke', 'こ': 'ko',
    'さ': 'sa', 'し': 'shi', 'す': 'su', 'せ': 'se', 'そ': 'so',
    'た': 'ta', 'ち': 'chi', 'つ': 'tsu', 'て': 'te', 'と': 'to',
    'な': 'na', 'に': 'ni', 'ぬ': 'nu', 'ね': 'ne', 'の': 'no',
    'は': 'ha', 'ひ': 'hi', 'ふ': 'fu', 'へ': 'he', 'ほ': 'ho',
    'ま': 'ma', 'み': 'mi', 'む': 'mu', 'め': 'me', 'も': 'mo',
    'や': 'ya', 'ゆ': 'yu', 'よ': 'yo',
    'ら': 'ra', 'り': 'ri', 'る': 'ru', 'れ': 're', 'ろ': 'ro',
    'わ': 'wa', 'を': 'o', 'ん': 'n',
    'が': 'ga', 'ぎ': 'gi', 'ぐ': 'gu', 'げ': 'ge', 'ご': 'go',
    'ざ': 'za', 'じ': 'ji', 'ず': 'zu', 'ぜ': 'ze', 'ぞ': 'zo',
    'だ': 'da', 'ぢ': 'ji', 'づ': 'zu', 'で': 'de', 'ど': 'do',
    'ば': 'ba', 'び': 'bi', 'ぶ': 'bu', 'べ': 'be', 'ぼ': 'bo',
    'ぱ': 'pa', 'ぴ': 'pi', 'ぷ': 'pu', 'ぺ': 'pe', 'ぽ': 'po',
    'ぁ': 'a', 'ぃ': 'i', 'ぅ': 'u', 'ぇ': 'e', 'ぉ': 'o',
}
COMBO = {'ゃ': 'a', 'ゅ': 'u', 'ょ': 'o'}


def to_hira(s):
    return ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in s)


def romaji(kana):
    s = to_hira(kana)
    out = []
    i = 0
    geminate = False
    while i < len(s):
        c = s[i]
        if c == 'っ':
            geminate = True
            i += 1
            continue
        if c == 'ー':
            out.append(out[-1][-1] if out else '')
            i += 1
            continue
        if c not in BASE:
            i += 1
            continue
        r = BASE[c]
        if i + 1 < len(s) and s[i + 1] in COMBO:
            v = COMBO[s[i + 1]]
            if r in ('shi', 'chi', 'ji'):
                r = r[:-1] + v if r != 'ji' else 'j' + v
            else:
                r = r[:-1] + 'y' + v
            i += 1
        if geminate:
            r = ('t' if r.startswith('ch') else r[0]) + r
            geminate = False
        out.append(r)
        i += 1
    return ''.join(out)


def norm(r):
    r = r.lower()
    for a, b in (('ā', 'a'), ('ī', 'i'), ('ū', 'u'), ('ē', 'e'), ('ō', 'o')):
        r = r.replace(a, b)
    r = re.sub(r'[\s\-\'’~～…·]', '', r)
    r = r.replace('tch', 'cch')
    r = re.sub(r'(.)\1', r'\1', r)  # collapse doubled letters (long vowels and geminates)
    r = r.replace('ou', 'o').replace('ei', 'e')
    return r


def words():
    found = {}
    for path in sorted(glob.glob(os.path.join(ROOT, 'chapters', 'ch[0-3]*.md'))):
        lines = open(path, encoding='utf-8').read().split('\n')
        i = 0
        while i < len(lines):
            if lines[i].startswith('| Слово | Ромадзи'):
                i += 2
                while i < len(lines) and lines[i].startswith('|'):
                    cells = [c.strip() for c in lines[i].strip('|').split('|')]
                    if len(cells) >= 4:
                        word = cells[0]
                        rom = cells[1].strip('*')
                        found.setdefault(word, (rom, cells[2], cells[3], os.path.basename(path)))
                    i += 1
            else:
                i += 1
    return found


GODAN = {'い': 'う', 'き': 'く', 'ぎ': 'ぐ', 'し': 'す', 'ち': 'つ', 'に': 'ぬ', 'び': 'ぶ', 'み': 'む', 'り': 'る'}


def dictionary_forms(word):
    """Candidate dictionary forms for a ます-form (ichidan, godan, irregular)."""
    if word.endswith('ません'):
        word = word[:-3] + 'ます'
    if not word.endswith('ます') or len(word) < 3:
        return []
    stem = word[:-2]
    c = [stem + 'る']
    if stem[-1] in GODAN:
        c.append(stem[:-1] + GODAN[stem[-1]])
    if stem == 'し':
        c.append('する')
    if stem == 'き':
        c.append('くる')
    if stem.endswith('します'):
        c.append(stem + 'る')
    if word.endswith('します'):
        c.append(word[:-3] + 'する')
    return c


def query(word):
    kw = re.sub(r'[～〜\s()（）]', '', word)
    url = 'https://jisho.org/api/v1/search/words?keyword=' + urllib.parse.quote(kw)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'textbook-check'}), timeout=20) as r:
                return kw, json.load(r)['data']
        except Exception:
            time.sleep(1 + attempt)
    return kw, None


def check(item):
    word, (rom, typ, tr, chapter) = item
    kw, data = query(word)
    res = {'word': word, 'romaji': rom, 'type': typ, 'ru': tr, 'chapter': chapter}
    if data is None:
        res['status'] = 'error'
        return res
    if not kw or any(ch in word for ch in '～') or ' ' in word:
        res['status'] = 'phrase'
    best = None
    cands = dictionary_forms(word)
    if cands and not (data and any(j.get('reading') == kw or j.get('word') == kw for e in data for j in e['japanese'])):
        for cand in cands:
            _, d2 = query(cand)
            for entry in d2 or []:
                if any(j.get('reading') == cand or j.get('word') == cand for j in entry['japanese']) and any('verb' in p.lower() for p in entry['senses'][0]['parts_of_speech']):
                    res['via'] = cand
                    res['jisho_reading'] = cand
                    res['jisho_romaji'] = romaji(cand)
                    res['english'] = '; '.join(entry['senses'][0]['english_definitions'][:3])
                    res['jlpt'] = entry.get('jlpt', [])
                    stem_rom = romaji(cand)[:-2] if not cand.endswith('する') else romaji(cand)[:-4]
                    ours = norm(rom)[:-4] if norm(rom).endswith('masu') else norm(rom)
                    res['status'] = 'ok' if norm(stem_rom) == norm(ours) or norm(rom).startswith(norm(stem_rom)[:max(2, len(norm(stem_rom)) - 1)]) else 'reading-differs'
                    return res
    for entry in data:
        for j in entry['japanese']:
            if j.get('word') == kw or j.get('reading') == kw:
                best = (entry, j)
                break
        if best:
            break
    if not best:
        res.setdefault('status', 'not-found')
        res['top'] = [(e['japanese'][0].get('word'), e['japanese'][0].get('reading')) for e in data[:3]]
        return res
    entry, j = best
    reading = j.get('reading') or kw
    res['jisho_reading'] = reading
    res['jisho_romaji'] = romaji(reading)
    res['english'] = '; '.join(entry['senses'][0]['english_definitions'][:3])
    res['jlpt'] = entry.get('jlpt', [])
    res['common'] = entry.get('is_common')
    if res.get('status') != 'phrase':
        res['status'] = 'ok' if norm(rom) == norm(res['jisho_romaji']) else 'reading-differs'
    return res


def main():
    items = list(words().items())
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(check, items))
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'build', 'jisho-report.json')
    json.dump(results, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    from collections import Counter
    print(Counter(r['status'] for r in results))
    for r in results:
        if r['status'] in ('reading-differs', 'not-found', 'error'):
            print(r['status'], r['chapter'][:5], r['word'], r['romaji'], '|', r.get('jisho_romaji', ''), '|', r['ru'], '|', r.get('english', r.get('top', '')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
