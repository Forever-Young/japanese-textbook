# Японский с нуля: учебник до уровня N5 (A1–A2)

Это **учебник**: он ведёт от нуля, по порядку, с упражнениями, до уровня примерно JLPT N5 (CEFR A1–A2), «продвинутого туриста». Читать онлайн: **[japanese.f-y.name](https://japanese.f-y.name/)**.

Учебник японского языка на русском: звуки и письмо (хирагана, катакана, первые кандзи), первые фразы,
глагол и описание, ситуации в поездке. Уровень — примерно JLPT N5 (CEFR A1–A2). Рабочий статус: пишется;
структура — в [PLAN.md](PLAN.md).

Исходники — `chapters/ch*.md` (по главе на файл). Собираются в PDF, EPUB и сайт.

## Сборка

Нужны Bash, Pandoc, Python 3.12+, WeasyPrint и интернет при первой сборке (шрифты Noto скачиваются в `fonts/`).

```sh
brew install pandoc weasyprint     # или: python -m venv .venv && .venv/bin/pip install -r requirements.txt
./build-pdf.sh
./build-epub.sh
./build-site.sh                    # сайт в site/, поиск Pagefind через npx
python3 scripts/check-books.py     # проверка EPUB (XHTML, шрифты, глифы) и PDF (встроенные шрифты)
```

Если есть `.venv`, скрипты используют его. Шрифты: Noto Sans и Noto Sans JP; в EPUB и на сайт
встраиваются урезанные копии только с нужными знаками, поэтому японский отображается и на устройствах без
японских шрифтов. `scripts/check-books.py` ищет знаки без глифа и не встроенные в PDF шрифты.

## Схемы порядка черт

Схемы каны в `assets/strokes/` сделаны из данных KanjiVG и имеют лицензию CC BY-SA 3.0 (см. `NOTICE.md`).
Пересоздать их: `python scripts/stroke-diagrams.py`.

## Лицензия

Текст, скрипты и стили — MIT No Attribution (`LICENSE`), кроме схем порядка черт (CC BY-SA 3.0) и шрифтов (OFL).
Учебник подготовлен с помощью искусственного интеллекта и может содержать ошибки: носитель языка текст не проверял. Если нашли ошибку, напишите на [support+japanese@f-y.name](mailto:support+japanese@f-y.name) или сообщите о ней в [issues](https://github.com/Forever-Young/japanese-textbook/issues).
