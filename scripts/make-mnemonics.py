#!/usr/bin/env python3
"""Generate assets/mnemonics/hiragana-<romaji>.svg: the kana (KanjiVG outline) beside a simple picture.

The pictures are our own flat drawings (CC0-style, no external source); the kana outlines come
from assets/strokes (KanjiVG, CC BY-SA 3.0, see NOTICE.md).
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'mnemonics')
I, R, B, G, Y, N, S, W, P, O, K = ('#2d3748', '#d64545', '#3b82c4', '#4a9d5b', '#f2c230', '#8b5a2b',
                                   '#f1c27d', '#ffffff', '#9aa5b1', '#f08a24', '#f6a5c0')


def st(c, w=3):
    return f'stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"'


def circ(x, y, r, fill, stroke=None, w=3):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" ' + (st(stroke, w) if stroke else '') + '/>'


def ell(x, y, rx, ry, fill, stroke=None, w=3, extra=''):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" {extra} ' + (st(stroke, w) if stroke else '') + '/>'


def poly(pts, fill, stroke=None, w=3):
    return f'<polygon points="{pts}" fill="{fill}" ' + (st(stroke, w) if stroke else '') + '/>'


def path(d, fill='none', stroke=None, w=3):
    return f'<path d="{d}" fill="{fill}" ' + (st(stroke, w) if stroke else '') + '/>'


def line(x1, y1, x2, y2, c, w=3):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" {st(c, w)}/>'


def eye(x, y, r=3):
    return circ(x, y, r, I)


# romaji -> (kana, caption, drawing in a 100x100 box)
PICS = {
    'a': ('あ', 'удивлённое лицо «ах!»',
          circ(50, 50, 38, Y, I) + eye(37, 42, 4) + eye(63, 42, 4) + ell(50, 68, 9, 12, I)),
    'i': ('い', 'две палочки',
          f'<rect x="28" y="12" width="14" height="76" rx="7" fill="{O}" stroke="{I}" stroke-width="3"/>'
          f'<rect x="58" y="12" width="14" height="76" rx="7" fill="{B}" stroke="{I}" stroke-width="3"/>'),
    'u': ('う', 'улитка',
          path('M12 80 H70 C86 80 92 68 86 56', 'none', S, 12) + circ(50, 52, 26, '#c98f4a', I)
          + path('M50 52 m-4 0 a4 4 0 1 1 8 0 a12 12 0 1 1 -20 0 a20 20 0 1 1 40 0', 'none', I, 3)
          + line(84, 52, 80, 30, S, 4) + line(90, 54, 94, 32, S, 4) + circ(80, 28, 3, I) + circ(94, 30, 3, I)),
    'e': ('え', 'картина в раме',
          f'<rect x="10" y="14" width="80" height="72" rx="3" fill="{N}" stroke="{I}" stroke-width="3"/>'
          f'<rect x="20" y="24" width="60" height="52" fill="#cfe6f7" stroke="{I}" stroke-width="2"/>'
          + poly('20,76 42,46 56,64 66,52 80,76', G, I, 2) + circ(66, 38, 7, Y)),
    'o': ('お', 'осьминог',
          circ(50, 36, 26, K, I) + eye(40, 34, 4) + eye(60, 34, 4) + path('M42 46 Q50 52 58 46', 'none', I, 3)
          + path('M28 54 Q10 66 22 86', 'none', K, 8) + path('M40 60 Q30 78 42 92', 'none', K, 8)
          + path('M60 60 Q70 78 58 92', 'none', K, 8) + path('M72 54 Q90 66 78 86', 'none', K, 8)),
    'ka': ('か', 'комар (по-японски «ка»)',
           ell(26, 38, 20, 9, '#cfe6f7', I, 2, 'transform="rotate(-30 26 38)"')
           + ell(74, 38, 20, 9, '#cfe6f7', I, 2, 'transform="rotate(30 74 38)"')
           + ell(50, 62, 9, 20, I) + circ(50, 36, 8, I) + line(50, 36, 44, 12, I, 2)
           + line(42, 56, 22, 70, I, 2) + line(42, 66, 24, 86, I, 2) + line(58, 56, 78, 70, I, 2) + line(58, 66, 76, 86, I, 2)),
    'ki': ('き', 'ключ',
           path('M20 50 m-14 0 a14 14 0 1 0 28 0 a14 14 0 1 0 -28 0', 'none', Y, 8) + line(34, 50, 92, 50, Y, 8)
           + line(72, 50, 72, 68, Y, 8) + line(86, 50, 86, 64, Y, 8)),
    'ku': ('く', 'клюв птицы «ку-ку»',
           circ(38, 52, 28, G, I) + poly('60,44 98,54 60,64', O, I) + eye(44, 42, 4) + path('M16 42 Q24 20 44 22', 'none', I, 3)),
    'ke': ('け', 'кегля',
           path('M50 6 C42 6 40 16 44 24 C46 30 30 44 30 68 C30 84 38 94 50 94 S70 84 70 68 C70 44 54 30 56 24 C60 16 58 6 50 6 Z', W, I)
           + line(43, 30, 57, 30, R, 3) + line(40, 38, 60, 38, R, 3)),
    'ko': ('こ', 'курица («ко-ко»)',
           ell(44, 64, 32, 24, W, I) + circ(72, 36, 13, W, I) + circ(68, 20, 5, R) + circ(76, 20, 5, R)
           + poly('82,34 98,38 82,43', O, I, 2) + eye(72, 33, 3) + line(40, 88, 40, 98, O, 4) + line(52, 88, 52, 98, O, 4)),
    'sa': ('さ', 'саженец у колышка',
           line(64, 8, 64, 94, N, 5) + path('M36 94 Q34 60 46 40', 'none', G, 4)
           + ell(30, 42, 14, 7, G, None, 3, 'transform="rotate(-30 30 42)"') + ell(60, 32, 14, 7, G, None, 3, 'transform="rotate(25 60 32)"')
           + line(40, 62, 66, 56, R, 3)),
    'shi': ('し', 'шея лебедя',
            ell(54, 76, 32, 14, W, I) + path('M26 74 C6 44 22 12 44 22', 'none', I, 14) + path('M26 74 C6 44 22 12 44 22', 'none', W, 9)
            + circ(46, 22, 8, W, I) + poly('52,19 66,24 52,28', O, I, 2) + eye(44, 20, 2)),
    'su': ('す', 'сушка на верёвочке',
           line(50, 4, 50, 28, I, 3) + circ(50, 58, 24, 'none', N, 14) + circ(40, 40, 2, W) + circ(62, 44, 2, W) + circ(36, 66, 2, W)),
    'se': ('せ', 'шляпа с полями',
           ell(50, 66, 46, 12, Y, I) + path('M28 66 Q28 28 50 28 Q72 28 72 66 Z', Y, I) + path('M29 56 Q50 62 71 56', 'none', R, 6)),
    'so': ('そ', 'молния',
           poly('60,4 28,54 48,54 36,96 74,40 54,40', Y, I)),
    'ta': ('た', 'буквы t и a',
           line(26, 18, 26, 74, B, 9) + line(12, 34, 42, 34, B, 9) + circ(66, 60, 14, 'none', R, 9) + line(80, 44, 80, 78, R, 9)),
    'chi': ('ち', 'цифра 5',
            path('M68 16 H34 L30 48 C48 38 74 48 68 68 C64 86 40 90 26 78', 'none', R, 10)),
    'tsu': ('つ', 'волна («цунами»)',
            path('M2 66 C14 26 30 26 38 60 C46 26 62 26 70 60 C78 34 88 34 98 50', 'none', B, 9)
            + path('M2 86 C20 76 34 92 50 82 C66 72 80 90 98 80', 'none', '#8ec1ec', 6)),
    'te': ('て', 'рука («тэ»)',
           f'<rect x="30" y="46" width="44" height="42" rx="12" fill="{S}" stroke="{I}" stroke-width="3"/>'
           + ''.join(f'<rect x="{x}" y="14" width="10" height="38" rx="5" fill="{S}" stroke="{I}" stroke-width="3"/>' for x in (31, 42, 53, 64))
           + path('M30 70 C16 62 12 52 20 46 C28 44 32 54 34 58', S, I, 3)),
    'to': ('と', 'гвоздь',
           line(46, 24, 66, 92, P, 8) + line(26, 22, 58, 14, I, 12)),
    'na': ('な', 'крест и петля',
           line(50, 6, 50, 56, I, 8) + line(26, 24, 74, 24, I, 8) + circ(50, 76, 15, 'none', R, 8)),
    'ni': ('に', 'число два (二) и палочка',
           line(18, 12, 18, 90, B, 8) + line(40, 32, 88, 32, I, 9) + line(36, 66, 94, 66, I, 9)),
    'nu': ('ぬ', 'миска с лапшой',
           path('M10 52 A40 40 0 0 0 90 52 Z', R, I)
           + path('M24 52 C24 22 44 22 44 52 M40 52 C40 18 64 18 64 52 M60 52 C60 26 78 26 78 52', 'none', Y, 5)
           + line(60, 8, 84, 40, N, 4) + line(68, 6, 90, 34, N, 4)),
    'ne': ('ね', 'кошка («нэко»)',
           poly('22,42 24,8 46,28', O, I) + poly('78,42 76,8 54,28', O, I) + circ(50, 58, 32, O, I)
           + eye(38, 52, 4) + eye(62, 52, 4) + poly('46,62 54,62 50,67', K, I, 2)
           + line(10, 62, 30, 64, I, 2) + line(10, 74, 30, 70, I, 2) + line(90, 62, 70, 64, I, 2) + line(90, 74, 70, 70, I, 2)),
    'no': ('の', 'спираль',
           path('M50 50 C50 44 58 44 58 52 C58 64 40 64 40 50 C40 32 66 32 68 52 C70 76 34 80 28 52 C24 28 46 14 66 20', 'none', G, 7)),
    'ha': ('は', 'лисий хвост («хвост»)',
           path('M16 84 C4 40 36 6 86 12 C90 52 62 90 16 84 Z', O, I) + path('M86 12 C90 30 80 46 66 56 C58 40 70 22 86 12 Z', W, I)),
    'hi': ('ひ', 'улыбка («хи-хи»)',
           circ(50, 50, 38, Y, I) + eye(37, 40, 4) + eye(63, 40, 4) + path('M28 58 Q50 84 72 58', 'none', I, 5)),
    'fu': ('ふ', 'гора Фудзи в облаках',
           poly('4,88 50,20 96,88', '#3b5b92', I) + poly('50,20 36,42 46,38 52,48 60,38 68,44', W, I, 2)
           + ell(22, 74, 18, 9, W, I, 2) + ell(80, 68, 16, 8, W, I, 2)),
    'he': ('へ', 'холм',
           path('M2 90 Q50 -10 98 90 Z', G, I) + circ(82, 20, 10, Y)),
    'ho': ('ほ', 'хоккейная клюшка',
           path('M26 8 L44 66 L82 76', 'none', N, 9) + ell(70, 90, 14, 6, I)),
    'ma': ('ま', 'мама с раскинутыми руками',
           circ(50, 22, 12, S, I) + poly('50,36 28,90 72,90', R, I) + line(44, 46, 12, 56, S, 7) + line(56, 46, 88, 56, S, 7)),
    'mi': ('み', 'мышь с длинным хвостом',
           ell(42, 64, 28, 18, P, I) + ell(70, 56, 15, 12, P, I) + circ(64, 40, 8, K, I) + circ(78, 40, 8, K, I)
           + circ(84, 58, 3, I) + eye(70, 52, 3) + path('M16 68 C-2 60 2 86 16 90', 'none', K, 4)),
    'mu': ('む', 'корова («му-у»)',
           ell(18, 42, 12, 8, W, I) + ell(82, 42, 12, 8, W, I) + path('M30 26 L24 8 M70 26 L76 8', 'none', Y, 6)
           + ell(50, 52, 30, 28, W, I) + ell(50, 72, 18, 12, K, I) + eye(42, 72, 2) + eye(58, 72, 2)
           + eye(38, 44, 4) + eye(62, 44, 4) + ell(34, 30, 8, 5, I)),
    'me': ('め', 'глаз («мэ»)',
           path('M4 50 Q50 6 96 50 Q50 94 4 50 Z', W, I) + circ(50, 50, 20, B) + circ(50, 50, 9, I) + circ(44, 44, 4, W)),
    'mo': ('も', 'удочка с поплавками',
           line(10, 92, 72, 8, N, 5) + line(72, 8, 86, 64, I, 2) + circ(86, 70, 7, R, I, 2)
           + path('M4 84 Q14 76 24 84 T44 84 T64 84 T84 84', 'none', B, 4)),
    'ya': ('や', 'человек с поднятой рукой («я!»)',
           circ(50, 18, 10, S, I) + line(50, 30, 50, 62, I, 7) + line(50, 40, 78, 14, I, 7) + line(50, 40, 26, 58, I, 7)
           + line(50, 62, 36, 92, I, 7) + line(50, 62, 64, 92, I, 7)),
    'yu': ('ゆ', 'рыба',
           ell(42, 50, 32, 20, O, I) + poly('70,50 96,30 96,70', O, I) + eye(26, 44, 3) + path('M42 34 Q50 18 60 30', O, I, 3)
           + path('M20 56 Q26 60 30 56', 'none', I, 2)),
    'yo': ('よ', 'йо-йо',
           line(50, 4, 50, 42, I, 3) + circ(50, 66, 26, R, I) + circ(50, 66, 11, W, I)),
    'ra': ('ら', 'радуга',
           path('M8 82 A42 42 0 0 1 92 82', 'none', R, 9) + path('M19 82 A31 31 0 0 1 81 82', 'none', Y, 9)
           + path('M30 82 A20 20 0 0 1 70 82', 'none', B, 9) + ell(12, 86, 12, 7, W, I, 2) + ell(88, 86, 12, 7, W, I, 2)),
    'ri': ('り', 'рис в миске',
           path('M14 54 A36 36 0 0 0 86 54 Z', B, I) + path('M22 54 Q50 6 78 54 Z', W, I)
           + circ(44, 38, 2, P) + circ(56, 34, 2, P) + circ(50, 46, 2, P)),
    'ru': ('る', 'цифра 3 с хвостиком',
           path('M28 16 H70 L48 42 C78 40 80 82 46 86 C36 86 28 82 24 74', 'none', B, 10)),
    're': ('れ', 'рельсы',
           line(38, 4, 18, 96, P, 6) + line(62, 4, 82, 96, P, 6) + line(32, 28, 68, 28, N, 7)
           + line(27, 54, 73, 54, N, 7) + line(21, 80, 79, 80, N, 7)),
    'ro': ('ろ', 'рог',
           path('M8 84 C12 34 52 18 90 22 C70 34 52 52 42 84 Z', Y, I) + line(12, 76, 30, 66, I, 2)),
    'wa': ('わ', 'ваза',
           path('M38 8 H62 C62 28 82 36 82 62 C82 82 68 94 50 94 C32 94 18 82 18 62 C18 36 38 28 38 8 Z', B, I)
           + path('M26 60 Q50 74 74 60', 'none', W, 5)),
    'wo': ('を', 'стрелка к предмету (объект)',
           f'<rect x="52" y="28" width="42" height="42" rx="4" fill="{Y}" stroke="{I}" stroke-width="3"/>'
           + line(6, 49, 40, 49, R, 8) + poly('48,49 32,34 32,64', R)),
    'n': ('ん', 'нос',
          path('M50 6 C56 38 70 48 74 64 C76 82 62 88 50 86 C38 88 24 82 26 64 C30 48 44 38 50 6 Z', S, I)
          + ell(41, 74, 4, 5, I) + ell(59, 74, 4, 5, I)),
}


def glyph_paths(kana):
    code = '%04x' % ord(kana)
    with open(os.path.join(ROOT, 'assets', 'strokes', code + '.svg'), encoding='utf-8') as f:
        text = f.read()
    last = text.split('<g transform=')[-1]
    return re.findall(r'<path d="([^"]+)"', last)


def build(romaji, kana, caption, drawing):
    paths = ''.join(f'<path d="{d}"/>' for d in glyph_paths(kana))
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!-- Kana outline derived from KanjiVG (CC BY-SA 3.0, http://kanjivg.tagaini.net); picture: our own drawing. '
        'Distributed under CC BY-SA 3.0. -->\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 230 110" width="230" height="110" role="img">'
        f'<title>{kana}: {caption}</title>'
        '<rect x="0" y="0" width="110" height="110" rx="10" fill="#eef2f7"/>'
        f'<g transform="translate(0.5 0.5)" fill="none" stroke="{I}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">{paths}</g>'
        '<rect x="120" y="0" width="110" height="110" rx="10" fill="#fff6e3"/>'
        f'<g transform="translate(125 5)">{drawing}</g></svg>\n')


def main():
    os.makedirs(OUT, exist_ok=True)
    for romaji, (kana, caption, drawing) in PICS.items():
        with open(os.path.join(OUT, f'hiragana-{romaji}.svg'), 'w', encoding='utf-8') as f:
            f.write(build(romaji, kana, caption, drawing))
    print(len(PICS), 'files in', OUT)
    return 0


if __name__ == '__main__':
    sys.exit(main())
