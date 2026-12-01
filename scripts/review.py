"""Render a catalog JSON as a markdown review table. Usage: python3 scripts/review.py data/sample_catalog.json > data/sample_review.md"""
import collections
import json
import sys

ORDER = ["Ваншоты", "Кампании", "Хоумбрю механики", "Хоумбрю контент", "Хоумбрю системы", "Другие НРИ",
         "Списки и генераторы", "Мастерская литература", "Раздатки", "Сервисы и инструменты", "Мусор"]


def link(i):
    return f"[{i['post']}](https://t.me/sneaky_dice/{i['post']})"


def level_key(i):
    lvl = i.get("level") or "99"
    return int(lvl.split("-")[0]) if lvl.split("-")[0].isdigit() else 99


def main(path):
    cat = json.load(open(path))
    groups = collections.defaultdict(list)
    for i in cat:
        groups[i["cat"]].append(i)
    print(f"# Разметка выборки: {len(cat)} карточек\n")
    print("≈ — уровень оценён по монстрам, в тексте не указан. 🇬🇧 — на английском.\n")
    for c in sorted(groups, key=lambda c: ORDER.index(c) if c in ORDER else 99):
        items = groups[c]
        print(f"\n## {c} ({len(items)})\n")
        if c in ("Ваншоты", "Кампании"):
            print("| Название | Система | Уровень | Игроки | Время | Теги | О чём | Пост |\n|---|---|---|---|---|---|---|---|")
            for i in sorted(items, key=level_key):
                lvl = (i.get("level") or "—") + (" ≈" if i.get("level_source") == "оценка по монстрам" else "")
                title = i["title"] + (" 🇬🇧" if i.get("lang") == "en" else "")
                extra = f"<br>*{', '.join(i['tags_extra'])}*" if i.get("tags_extra") else ""
                print(f"| **{title}**<br>{i.get('source', '')} | {i.get('system', '')} | {lvl} | {i.get('players') or '—'} | "
                      f"{i.get('duration') or '—'} | {', '.join(i.get('tags', []))}{extra} | {i.get('summary', '')} | {link(i)} |")
        else:
            print("| Название | Подкатегория | Система | Теги | Файлов | Замечание | Пост |\n|---|---|---|---|---|---|---|")
            for i in items:
                print(f"| {i['title']} | {i.get('sub', '')} | {i.get('system', '')} | {', '.join(i.get('tags', []))} | "
                      f"{len(i['files'])} | {i.get('note') or ''} | {link(i)} |")


if __name__ == "__main__":
    main(sys.argv[1])
