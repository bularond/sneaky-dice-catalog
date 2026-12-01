# Каталог Sneaky Dice

Локальный каталог материалов из Telegram-канала [@sneaky_dice](https://t.me/sneaky_dice): ваншоты, кампании, хоумбрю, генераторы, раздатки.

## Запуск

```sh
./serve.sh          # затем открыть http://localhost:8000/site/
```

Сайт читает `data/catalog.json` и открывает файлы прямо из `ChatExport_2026-11-17/files` (ничего не копируется).
Избранное ★ и «сыграно» ✓ хранятся в браузере (localStorage).

## Сайт на GitHub Pages

`docs/` — публичная версия без самих материалов: описания, обложки 320px и ссылки на сообщения в Telegram (`https://t.me/sneaky_dice/<msg_id>`).
Пересобрать после изменения каталога или сайта: `python3 scripts/build_pages.py`, затем закоммитить `docs/` и запушить.
Экспорт Telegram и извлечённые тексты в репозиторий не попадают (см. `.gitignore`).

## Как устроены данные

| Файл | Что это |
|---|---|
| `ChatExport_*/result.json` | экспорт канала из Telegram Desktop |
| `data/posts.json` | посты: описание + прикреплённые файлы (`scripts/prepare.py`) |
| `data/head/` | текст первых 2 страниц каждого файла + найденные регуляркой уровни/системы (`scripts/extract_heads.py`), сканы через OCR |
| `data/batches/in_*/out_*` | разметка постов в карточки агентами Claude по `data/prompt_classify.md` |
| `data/fullread/in_*/out_*` | дочитывание приключений без уровня/игроков, разбиение антологий (`data/prompt_fullread.md`) |
| `data/sample_catalog.json` | ручная разметка первой выборки из 40 постов |
| `data/schema.json` | категории, подкатегории, словарь тегов, правила |
| `data/catalog.json` | итоговый каталог (`scripts/consolidate.py`) |
| `data/covers/` | обложки первой страницы для файлов без миниатюры Telegram (`scripts/make_covers.py`, macOS Quick Look) |

`scripts/consolidate.py` собирает всё вместе: склеивает дубли (повторные публикации одного файла), нормализует системы и теги, переносит не-D&D материалы в «Другие НРИ», считает числовые диапазоны уровня/игроков для фильтров.

## Обновление после нового экспорта

1. Экспортировать канал в Telegram Desktop (без видео) в новую папку `ChatExport_<дата>`.
2. `python3 scripts/prepare.py ChatExport_<дата> > data/posts.json`
3. `python scripts/extract_heads.py data/posts.json data/head` (нужен `pypdf`; resumable).
4. `python3 scripts/make_batches.py data/posts.json data/head data/batches --skip <уже размеченные посты>` и разметить новые пачки по `data/prompt_classify.md`.
5. `python3 scripts/consolidate.py`, затем `python scripts/fullread_prep.py <ocr>` + `scripts/fullread_pack.py` для новых пробелов.
6. `python3 scripts/make_covers.py` и снова `python3 scripts/consolidate.py`.

Вспомогательное: `scripts/validate.py` (проверка выхода разметки), `scripts/review.py` (markdown-таблица), `scripts/ocr_pdf.swift` (OCR через macOS Vision).
