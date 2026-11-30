#!/usr/bin/env python3
"""Build the multi-page site: start page, one page per section, and all.html."""
import hashlib
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]).resolve()
VERSION = sys.argv[2]
BUILT_DATE = sys.argv[3]
JA_DIR = Path(sys.argv[4]).resolve() if len(sys.argv) > 4 else None
# Version of everything that affects the look and the search index; it goes into asset URLs
# because GitHub Pages caches every file for 10 minutes and its headers cannot be changed.
ASSET_V = hashlib.sha1(b"".join(p.read_bytes() for p in (ROOT / "site.css", Path(os.environ["BOOK"]), ROOT / "scripts" / "build-site.py"))).hexdigest()[:8]
SITE_TITLE = "Японский с нуля: учебник до уровня N5 (A1–A2)"
SHORT_TITLE = "Японский с нуля"


def pandoc(md: str, lua: bool = False) -> str:
    cmd = ["pandoc", "--from=markdown", "--to=html5", "--wrap=none", f"--lua-filter={ROOT / 'filters' / 'kana.lua'}", f"--lua-filter={ROOT / 'filters' / 'exercise-keys.lua'}", f"--lua-filter={ROOT / 'filters' / 'ruby.lua'}"]
    if lua:
        cmd.append(f"--lua-filter={ROOT / 'filters' / 'build-timestamp.lua'}")
    return subprocess.run(cmd, input=md, capture_output=True, text=True, check=True).stdout


def read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


OPENER = re.compile(r"\n(::: \{[^\n]*\})[ \t]*\n*$")


def split_sections(text: str):
    """Return (title block, [(part, number, heading, markdown)]).

    Parts are level-1 headings with the class ``part``; sections are level-2 headings
    (numbered by their order in the book). A ``::: {.class}`` line that opens a wrapper
    just before a heading is moved into the chunk of that heading.
    """
    chunks = re.split(r"(?m)^(?=#{1,2} )", text)
    for i in range(len(chunks) - 1):
        m = OPENER.search(chunks[i])
        if m:
            chunks[i + 1] = m.group(1) + "\n\n" + chunks[i + 1]
            chunks[i] = chunks[i][: m.start()] + "\n"
    title_block, sections, part = chunks[0], [], "Введение"
    for chunk in chunks[1:]:
        body = chunk.lstrip("\n")
        first = body.splitlines()[0]
        if body.startswith("# "):
            pm = re.match(r"# (.*?)\s*\{\.part\}\s*$", first)
            if pm:
                part = pm.group(1)
            continue
        m = re.match(r"## (.*?)(?:\s+\{#[^}]*\})?\s*$", first)
        if not m:
            raise SystemExit(f"Unexpected section heading: {first}")
        sections.append((part, len(sections), m.group(1), body))
    return title_block, sections


def page_name(n: int) -> str:
    return f"{n:02d}.html"


HEAD = read("site-head.html")
THEME = read("site-theme.html")


def document(title: str, body: str, css_class: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="site.css?v={ASSET_V}">
{HEAD}
</head>
<body class="{css_class}">
{body}
</body>
</html>
"""


def grouped_list(sections, current: int | None, cls: str) -> str:
    """Parts as bold lines, their sections indented below."""
    out, last = [], None
    for part, n, heading, _ in sections:
        if part != last:
            if last is not None:
                out.append("</ol></li>")
            out.append(f'<li class="part"><span class="part-name">{html.escape(part)}</span><ol>')
            last = part
        cur = ' aria-current="page"' if n == current else ""
        out.append(f'<li><a href="{page_name(n)}"{cur}>{html.escape(heading)}</a></li>')
    out.append("</ol></li>")
    return f'<ol class="toc-list {cls}">\n' + "\n".join(out) + "\n</ol>"


def sidebar(sections, current: int | None) -> str:
    return f"""<nav id="sidebar" aria-label="Оглавление">
<div class="side-top">
<a href="./"{' aria-current="page"' if current is None else ''}>Начало</a>
<a href="all.html">Одной страницей</a>
</div>
<div id="search"></div>
<div class="toc-scroll">
{grouped_list(sections, current, "side-list")}
</div>
</nav>"""


PF_OPTS = """{ element: '#search', mergeIndex: [{ bundlePath: new URL('pagefind-ja-@V@/', document.baseURI).pathname, language: 'ja' }], showImages: false, showSubResults: true, resetStyles: false,
      translations: { placeholder: 'Поиск', clear_search: 'Очистить', load_more: 'Ещё результаты',
        search_label: 'Поиск по учебнику', filters_label: 'Фильтры', zero_results: 'Ничего не найдено: [SEARCH_TERM]',
        many_results: '[COUNT] результатов: [SEARCH_TERM]', one_result: '[COUNT] результат: [SEARCH_TERM]',
        alt_search: 'Ничего не найдено по [SEARCH_TERM]. Показаны результаты по [DIFFERENT_TERM]',
        search_suggestion: 'Ничего не найдено по [SEARCH_TERM]. Попробуйте:', searching: 'Ищу [SEARCH_TERM]…' }@EXTRA@ }"""

SIDE_JS = """<script src="pagefind-@V@/pagefind-ui.js" onerror="void 0"></script>
<script>
(function () {
  var b = document.body;
  var btn = document.querySelector('.menu-btn');
  var scrim = document.querySelector('.scrim');
  if (btn) btn.addEventListener('click', function () { b.classList.toggle('nav-open'); });
  if (scrim) scrim.addEventListener('click', function () { b.classList.remove('nav-open'); });
  var cur = document.querySelector('#sidebar [aria-current="page"]');
  var side = document.getElementById('sidebar') || document.querySelector('.start');
  var sc = document.querySelector('.toc-scroll');
  if (cur && sc && cur.closest('.toc-list')) sc.scrollTop = Math.max(0, cur.offsetTop - sc.clientHeight / 3);
  if (window.PagefindUI) {
    new PagefindUI(@OPTS@);
    var inp = document.querySelector('#search input');
    var box = document.getElementById('search');
    function upd() { side.classList.toggle('searching', !!inp && inp.value.trim() !== ''); }
    if (inp) inp.addEventListener('input', upd);
    box.addEventListener('click', function () { setTimeout(upd, 0); });
  } else {
    var s = document.getElementById('search'); if (s) s.remove();
  }
})();
</script>"""
SIDE_JS = SIDE_JS.replace("@OPTS@", PF_OPTS.replace("@EXTRA@", "")).replace("@V@", ASSET_V)

ALL_JS = """<script src="pagefind-@V@/pagefind-ui.js" onerror="void 0"></script>
<script>
(function () {
  if (!window.PagefindUI) { var s = document.getElementById('search'); if (s) s.remove(); return; }
  var ids = @IDS@;
  function fix(u) {
    var m = /([^\/#?]+)(?:\?[^#]*)?(?:#(.*))?$/.exec(u || '');
    var frag = (m && m[2]) || (m && ids[m[1]]) || '';
    return 'all.html' + (frag ? '#' + frag : '');
  }
  new PagefindUI(@OPTS@);
  var wrap = document.querySelector('.all-search');
  var pane = document.getElementById('search');
  var saved = 0;
  function collapse() { if (!wrap.classList.contains('collapsed')) { saved = pane.scrollTop; wrap.classList.add('collapsed'); } }
  document.addEventListener('click', function (e) {
    var t = e.target;
    if (t.closest && t.closest('.pagefind-ui__search-clear') && wrap.contains(t)) {
      wrap.classList.remove('collapsed'); pane.scrollTop = 0; saved = 0; return;
    }
    if (!wrap.contains(t) || (t.closest && t.closest('.pagefind-ui__result-link'))) collapse();
  });
  wrap.addEventListener('focusin', function (e) {
    if (e.target.tagName === 'INPUT') { wrap.classList.remove('collapsed'); pane.scrollTop = saved; }
  });
  wrap.addEventListener('input', function () { wrap.classList.remove('collapsed'); pane.scrollTop = 0; saved = 0; });
})();
</script>"""
PF_PROCESS = """,
      processResult: function (r) { r.url = fix(r.url); (r.sub_results || []).forEach(function (x) { x.url = fix(x.url); }); return r; }"""
ALL_JS = ALL_JS.replace("@OPTS@", PF_OPTS.replace("@EXTRA@", PF_PROCESS))


def section_page(sections, idx: int, fragment: str) -> str:
    part, n, heading, _ = sections[idx]
    prev_link = next_link = '<span></span>'
    if idx > 0:
        _, pn, ph, _ = sections[idx - 1]
        prev_link = f'<a class="prev" href="{page_name(pn)}" rel="prev">← {html.escape(ph)}</a>'
    if idx < len(sections) - 1:
        _, nn, nh, _ = sections[idx + 1]
        next_link = f'<a class="next" href="{page_name(nn)}" rel="next">{html.escape(nh)} →</a>'
    body = f"""<button type="button" class="menu-btn" aria-label="Оглавление">☰ Главы</button>
<div class="scrim"></div>
{THEME}
<div class="layout">
{sidebar(sections, n)}
<main data-pagefind-body>
<p class="crumbs"><a href="./">{SHORT_TITLE}</a> · {html.escape(part)}</p>
{fragment}
<nav class="pager" aria-label="Соседние главы">{prev_link}{next_link}</nav>
</main>
</div>
{SIDE_JS}"""
    return document(f"{heading} — {SHORT_TITLE}", body, "paged")


def main() -> None:
    text = Path(os.environ["BOOK"]).read_text(encoding="utf-8")
    _title_block, sections = split_sections(text)
    OUT.mkdir(parents=True, exist_ok=True)

    fragments = [pandoc(md) for _, _, _, md in sections]

    # ids -> page, to retarget cross-section links
    id_page: dict[str, str] = {}
    for (_, n, _, _), frag in zip(sections, fragments):
        for i in re.findall(r'\bid="([^"]+)"', frag):
            id_page.setdefault(i, page_name(n))

    def retarget(frag: str, own: str) -> str:
        def fix(m):
            target = m.group(1)
            page = id_page.get(target)
            if page is None or page == own:
                return m.group(0)
            return f'href="{page}#{target}"'
        return re.sub(r'href="#([^"]+)"', fix, frag)

    for idx, ((_, n, _, _), frag) in enumerate(zip(sections, fragments)):
        frag = retarget(frag, page_name(n))
        frag = frag.replace("<h2 ", '<h2 data-pagefind-meta="title" ', 1)
        (OUT / page_name(n)).write_text(section_page(sections, idx, frag), encoding="utf-8")

    # Japanese-only pages for a second search index (kana and kanji are segmented separately)
    if JA_DIR:
        JA_DIR.mkdir(parents=True, exist_ok=True)
        for (_, n, heading, _), frag in zip(sections, fragments):
            text_only = html.unescape(re.sub(r"<[^>]+>", " ", frag))
            runs = re.findall(r"[\u3040-\u30ff\u3400-\u9fff]+", text_only)
            ps = "\n".join(f"<p>{html.escape(t)}</p>" for t in runs)
            page = (f'<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><title>{html.escape(heading)}</title></head>'
                    f'<body><main data-pagefind-body><meta data-pagefind-meta="title[content]" content="{html.escape(heading)}">{ps}</main></body></html>')
            (JA_DIR / page_name(n)).write_text(page, encoding="utf-8")

    # start page
    header = read("site-header.html").replace("@VERSION@", VERSION).replace("@DATE@", BUILT_DATE)
    toc = grouped_list(sections, None, "start-list")
    body = f"""{THEME}
<div class="start">
<h1>{SHORT_TITLE}<span class="subtitle">Учебник до уровня N5 (A1–A2)</span></h1>
{header}
<div id="search"></div>
<h2 class="start-toc">Главы</h2>
{toc}
</div>
{SIDE_JS}"""
    (OUT / "index.html").write_text(document(SITE_TITLE, body, "start-page"), encoding="utf-8")

    # everything on one page
    whole = pandoc(text, lua=True)
    # id of each section's first <h2>, in book order (add one where pandoc gave none)
    h2s = list(re.finditer(r"<h2\b([^>]*)>", whole))
    if len(h2s) != len(sections):
        raise SystemExit(f"all.html has {len(h2s)} <h2>, expected {len(sections)}")
    sec_ids, pos, parts = {}, 0, []
    for (_, n, _, _), m in zip(sections, h2s):
        im = re.search(r'\bid="([^"]+)"', m.group(1))
        tag = m.group(0)
        if im:
            sec_ids[page_name(n)] = im.group(1)
        else:
            sec_ids[page_name(n)] = f"sec-{n}"
            tag = f'<h2 id="sec-{n}"{m.group(1)}>'
        parts.append(whole[pos:m.start()] + tag)
        pos = m.end()
    whole = "".join(parts) + whole[pos:]
    script = ALL_JS.replace("@IDS@", json.dumps(sec_ids)).replace("@V@", ASSET_V)
    body = f"""{THEME}
<p class="crumbs noprint"><a href="./">← На главную</a></p>
<div class="noprint all-search"><div id="search"></div></div>
{whole}
{script}"""
    (OUT / "all.html").write_text(
        document(f"{SITE_TITLE} (одной страницей)", body, "all-page"), encoding="utf-8")
    (OUT / ".asset-v").write_text(ASSET_V)
    print(f"Created {len(sections)} section pages, index.html and all.html in {OUT}")


main()
