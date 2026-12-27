#!/usr/bin/env python3
"""Build the multi-page site: start page, one page per section, and all.html."""
import hashlib
import html
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from site_search import full_text_search, section_search

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]).resolve()
VERSION = sys.argv[2]
BUILT_DATE = sys.argv[3]
JA_DIR = Path(sys.argv[4]).resolve() if len(sys.argv) > 4 else None
# Version of everything that affects the look and the search index; it goes into asset URLs
# because GitHub Pages caches every file for 10 minutes and its headers cannot be changed.
ASSET_V = hashlib.sha1(b"".join(p.read_bytes() for p in (ROOT / "site.css", ROOT / "winter.css", ROOT / "winter.js", Path(os.environ["BOOK"]), ROOT / "scripts" / "build-site.py", ROOT / "build-site.sh", ROOT / "scripts/site_search.py"))).hexdigest()[:8]
SITE_TITLE = "Японский с нуля: учебник до уровня N5 (A1–A2)"
SHORT_TITLE = "Японский с нуля"
DOMAIN = "japanese.f-y.name"
BASE_URL = f"https://{DOMAIN}/"
BOOK_NAME = "Japanese textbook"
DESCRIPTION = ("Учебник японского языка с нуля до уровня N5 (A1–A2) на русском: звуки и письмо, хирагана и катакана, "
               "первые фразы, глаголы и прилагательные, кандзи с порядком черт, японский на практике. "
               "Читайте онлайн, скачивайте PDF и EPUB.")


def pandoc(md: str, lua: bool = False) -> str:
    cmd = ["pandoc", "--from=markdown", "--to=html5", "--wrap=none", f"--lua-filter={ROOT / 'filters' / 'kana.lua'}", f"--lua-filter={ROOT / 'filters' / 'exercise-keys.lua'}", f"--lua-filter={ROOT / 'filters' / 'ruby.lua'}", f"--lua-filter={ROOT / 'filters' / 'drill-links-web.lua'}"]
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


def meta_description(fragment: str, limit: int = 155) -> str:
    """First paragraph of a section as plain text, cut at a word boundary."""
    # Skip the drill links: they are not the section's text.
    fragment = re.sub(r'<div class="drill">.*?</div>', "", fragment, flags=re.S)
    m = re.search(r"<p[ >].*?</p>", fragment, re.S)
    text = html.unescape(re.sub(r"<[^>]+>", "", m.group(0))) if m else ""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:—-") + "…"


def seo_head(title: str, description: str, path: str, noindex: bool = False, kind: str = "article") -> str:
    url = BASE_URL + path
    d, t = html.escape(description, quote=True), html.escape(title, quote=True)
    robots = '<meta name="robots" content="noindex, follow">\n' if noindex else ""
    image = (f'<meta property="og:image" content="{BASE_URL}og-image.png">\n'
             '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
             if (OUT / "og-image.png").is_file() else "")
    return f"""{robots}<meta name="description" content="{d}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{kind}">
<meta property="og:site_name" content="{html.escape(SHORT_TITLE, quote=True)}">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="ru_RU">
<meta name="twitter:card" content="{'summary_large_image' if image else 'summary'}">
{image}"""


def document(title: str, body: str, css_class: str = "", seo: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
{seo}<link rel="stylesheet" href="site.css?v={ASSET_V}">
<link rel="stylesheet" href="winter.css?v={ASSET_V}">
{HEAD}
</head>
<body class="{css_class}">
{body}
<script src="winter.js?v={ASSET_V}"></script>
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


SIDE_JS = section_search(ASSET_V, "ja")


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
{read("site-footer.html").strip()}
</main>
</div>
{SIDE_JS}"""
    title = f"{heading} — {SHORT_TITLE}"
    seo = seo_head(title, meta_description(fragment) or DESCRIPTION, page_name(n))
    return document(title, body, "paged", seo)


def write_crawler_files(sections, book: str) -> None:
    """robots.txt, sitemap.xml and llms.txt for search engines and AI assistants."""
    lastmod = datetime.strptime(BUILT_DATE, "%d.%m.%Y").strftime("%Y-%m-%d")
    pages = [""] + [page_name(n) for _, n, _, _ in sections]
    urls = "\n".join(f"  <url><loc>{BASE_URL}{p}</loc><lastmod>{lastmod}</lastmod></url>" for p in pages)
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n', encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}sitemap.xml\n", encoding="utf-8")

    lines = [f"# {SITE_TITLE}", "", f"> {DESCRIPTION}", "",
             "Учебник на русском языке; японские примеры сопровождаются переводом. "
             "Учебник подготовлен с помощью искусственного интеллекта и может содержать ошибки.", "",
             "## Скачать", "",
             f"- [PDF]({BASE_URL}{book}.pdf)",
             f"- [EPUB]({BASE_URL}{book}.epub)",
             f"- [Весь текст на одной странице]({BASE_URL}all.html)", ""]
    last = None
    for part, n, heading, _ in sections:
        if part != last:
            lines += ["", f"## {part}", ""] if last is not None else [f"## {part}", ""]
            last = part
        label = heading if re.match(rf"{n}\.\s", heading) else f"{n}. {heading}"
        lines.append(f"- [{label}]({BASE_URL}{page_name(n)})")
    (OUT / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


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
    header += read("site-projects.html")
    toc = grouped_list(sections, None, "start-list")
    body = f"""{THEME}
<div class="start">
<h1>{SHORT_TITLE}<span class="subtitle">Учебник до уровня N5 (A1–A2)</span></h1>
{header}
<div id="search"></div>
<h2 class="start-toc">Главы</h2>
{toc}
{read("site-footer.html").strip()}
</div>
{SIDE_JS}"""
    book = quote(BOOK_NAME, safe="")
    ld = json.dumps({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": BASE_URL + "#site", "url": BASE_URL, "name": SHORT_TITLE,
             "inLanguage": "ru", "description": DESCRIPTION},
            {"@type": "Book", "name": SITE_TITLE, "url": BASE_URL, "inLanguage": "ru",
             "about": {"@type": "Language", "name": "Japanese"},
             "bookFormat": "https://schema.org/EBook", "isPartOf": {"@id": BASE_URL + "#site"},
             "workExample": [
                 {"@type": "Book", "bookFormat": "https://schema.org/EBook", "encodingFormat": "application/epub+zip",
                  "url": f"{BASE_URL}{book}.epub"},
                 {"@type": "Book", "bookFormat": "https://schema.org/EBook", "encodingFormat": "application/pdf",
                  "url": f"{BASE_URL}{book}.pdf"}]},
        ],
    }, ensure_ascii=False).replace("</", "<\\/")
    seo = seo_head(SITE_TITLE, DESCRIPTION, "", kind="website") + f'<script type="application/ld+json">{ld}</script>\n'
    (OUT / "index.html").write_text(document(SITE_TITLE, body, "start-page", seo), encoding="utf-8")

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
    script = full_text_search(ASSET_V, "ja", sec_ids)
    body = f"""{THEME}
<p class="crumbs noprint"><a href="./">← На главную</a></p>
<div class="noprint all-search"><div id="search"></div></div>
{whole}
{script}"""
    (OUT / "all.html").write_text(
        document(f"{SITE_TITLE} (одной страницей)", body, "all-page",
                 seo_head(f"{SITE_TITLE} (одной страницей)", DESCRIPTION, "all.html", noindex=True)), encoding="utf-8")

    write_crawler_files(sections, book)
    (OUT / ".asset-v").write_text(ASSET_V)
    print(f"Created {len(sections)} section pages, index.html and all.html in {OUT}")


main()
