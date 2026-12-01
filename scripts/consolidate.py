"""Merge sample + batch outputs into data/catalog.json, dedupe, apply fix-up rules.

Usage: python3 scripts/consolidate.py
Inputs:  data/posts.json, data/sample_catalog.json, data/batches/out_*.json, data/fullread/out_*.json (optional)
Outputs: data/catalog.json, data/needs_full_read.json, prints a summary.
"""
import collections
import glob
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
ADV = {"Ваншоты", "Кампании"}
DND_PREFIXES = ("D&D", "AD&D", "любая")


def nfc(s):
    return unicodedata.normalize("NFC", s)


def is_dnd(system):
    return not system or system.startswith(DND_PREFIXES)


def load_posts():
    posts = json.load(open(DATA / "posts.json"))
    return {p["id"]: p for p in posts}


def sample_cards(posts):
    """Convert sample_catalog (file names) to the batch card format (msg_ids)."""
    cards, dropped = [], []
    for it in json.load(open(DATA / "sample_catalog.json")):
        by_name = {nfc(f["name"]): f["msg_id"] for f in posts[it["post"]]["files"]}
        ids = [by_name[nfc(n)] for n in it["files"]]
        if it["cat"] == "Мусор":
            dropped += [{"post": it["post"], "msg_id": m, "reason": it["title"]} for m in ids]
            continue
        card = {k: v for k, v in it.items() if k not in ("files", "tags_extra")}
        card["files"] = ids
        card["needs_full_read"] = False
        cards.append(card)
    # посты выборки, файлы которых не попали ни в одну карточку (например, выкинутая заглушка)
    used = {m for c in cards for m in c["files"]} | {d["msg_id"] for d in dropped}
    for pid in json.load(open(DATA / "sample_ids.json")):
        for f in posts[pid]["files"]:
            if f["msg_id"] not in used:
                dropped.append({"post": pid, "msg_id": f["msg_id"], "reason": "заглушка / выкинуто при разборе выборки"})
    return cards, dropped


def apply_full_reads(cards):
    """Overlay results of full-read pass: data/fullread/out_*.json -> list of {key, ...fields} or {key, split:[cards]}."""
    updates = {}
    for path in sorted(glob.glob(str(DATA / "fullread" / "out_*.json"))):
        for u in json.load(open(path)):
            updates[u["key"]] = u
    if not updates:
        return cards
    result = []
    for c in cards:
        u = updates.get(card_key(c))
        if not u:
            result.append(c)
        elif u.get("split"):
            for part in u["split"]:
                result.append({**c, **part, "needs_full_read": False, "split_from": c["title"], "_orig_cat": c["cat"]})
        else:
            result.append({**c, **{k: v for k, v in u.items() if k != "key" and v is not None},
                           "needs_full_read": False, "_orig_cat": c["cat"]})
    return result


def cover(msg_id):
    """Path (relative to project root) of a Quick Look cover from scripts/make_covers.py, if rendered."""
    p = DATA / "covers" / f"{msg_id}.png"
    return f"data/covers/{msg_id}.png" if p.exists() else None


def num_range(value, open_max):
    """'4-7' -> (4, 7); '5' -> (5, 5); '3+' -> (3, open_max); 'до 6' -> (1, 6); else (None, None)."""
    if not value:
        return None, None
    s = str(value)
    nums = [int(n) for n in re.findall(r"\d+", s) if int(n) <= 30]
    if not nums:
        return None, None
    if "+" in s:
        return min(nums), open_max
    if s.strip().lower().startswith("до"):
        return 1, max(nums)
    return min(nums), max(nums)


def card_key(c):
    return f"{c['post']}:{'-'.join(map(str, sorted(c['files'])))}"


def main():
    posts = load_posts()
    files = {f["msg_id"]: f for p in posts.values() for f in p["files"]}
    cards, dropped = sample_cards(posts)
    for path in sorted(glob.glob(str(DATA / "batches" / "out_*.json"))):
        out = json.load(open(path))
        cards += out["cards"]
        dropped += out.get("dropped", [])
    cards = apply_full_reads(cards)

    # агенты иногда пишут длительность в поле категории — возвращаем категорию исходной карточки
    valid_cats = set(json.load(open(DATA / "schema.json"))["categories"])
    for c in cards:
        if c["cat"] not in valid_cats:
            if not c.get("duration"):
                c["duration"] = c["cat"]
            c["cat"] = c.get("_orig_cat", "Ваншоты")
        c.pop("_orig_cat", None)

    # единые названия систем
    for c in cards:
        s = (c.get("system") or "").strip()
        low = s.lower()
        if "2024" in low and ("d&d" in low or "5e" in low or "5.5" in low):
            s = "D&D 2024"
        elif low.startswith("d&d 5e") or low in ("5e", "dnd 5e", "d&d"):
            s = "D&D 5e"
        elif low.startswith(("osr", "old school")):
            s = "OSR"
        elif low.startswith(("любая", "система-агностик", "универсальн")):
            s = "любая"
        elif "pathfinder" in low:
            s = "Pathfinder 2e" if "2e" in low else "Pathfinder"
        elif "ктулху" in low and "trail" not in low or "call of cthulhu" in low:
            s = "Зов Ктулху"
        elif "dungeon world" in low:
            s = "Dungeon World"
        c["system"] = s or None

    # правило: не-D&D материалы из «Хоумбрю контент/механики» → «Другие НРИ»
    moved = 0
    for c in cards:
        if c["cat"] in ("Хоумбрю контент", "Хоумбрю механики") and not is_dnd(c.get("system")):
            c["cat"], c["sub"] = "Другие НРИ", "Материалы к системе"
            moved += 1

    # теги только из словаря своей группы
    schema = json.load(open(DATA / "schema.json"))
    adv_tags = {t for g in schema["adventure_tags"].values() for t in g} | {"официальное"}
    other_tags = set(schema["common_tags"]) | {"новичкам"}
    for c in cards:
        allowed = adv_tags if c["cat"] in ADV else other_tags
        c["tags"] = [t for t in dict.fromkeys(c.get("tags") or []) if t in allowed]

    # дедупликация: одинаковый набор файлов (имя+размер) → одна карточка, самая ранняя
    def fingerprint(c):
        if c.get("split_from"):
            # части антологии: один файл на всех, различаем по названию; копии книги под другим именем — по размеру
            return (tuple(sorted(files[m]["size"] for m in c["files"])), nfc(c["title"]).lower())
        return tuple(sorted((nfc(files[m]["name"]).lower(), files[m]["size"]) for m in c["files"]))

    seen, unique, dups = {}, [], 0
    for c in sorted(cards, key=lambda c: c["post"]):
        fp = fingerprint(c)
        if fp in seen:
            seen[fp].setdefault("also_posts", []).append(c["post"])
            dups += 1
            continue
        seen[fp] = c
        unique.append(c)

    # дубли по одному большому файлу внутри разных карточек (дайджесты): помечаем
    owner = {}
    for c in unique:
        for m in c["files"]:
            key = (nfc(files[m]["name"]).lower(), files[m]["size"])
            if key in owner and owner[key] is not c and not c.get("split_from"):
                c.setdefault("note_dup", []).append(f"файл «{files[m]['name']}» уже есть в карточке «{owner[key]['title']}»")
            owner.setdefault(key, c)

    for i, c in enumerate(unique):
        c["id"] = i + 1
        c["level_min"], c["level_max"] = num_range(c.get("level"), open_max=20)
        c["players_min"], c["players_max"] = num_range(c.get("players"), open_max=8)
        c["url"] = f"https://t.me/sneaky_dice/{c['post']}"
        c["date"] = posts[c["post"]]["date"]
        c["file_info"] = [{"msg_id": m, "name": files[m]["name"], "path": files[m]["path"], "size": files[m]["size"],
                           "thumb": files[m]["thumb"] or cover(m)} for m in c["files"]]

    json.dump(unique, open(DATA / "catalog.json", "w"), ensure_ascii=False, indent=1)
    nfr = [c for c in unique if c.get("needs_full_read") and c["cat"] in ADV]
    json.dump([{"key": card_key(c), "title": c["title"], "post": c["post"], "files": c["file_info"],
                "level": c.get("level"), "players": c.get("players"), "system": c.get("system")} for c in nfr],
              open(DATA / "needs_full_read.json", "w"), ensure_ascii=False, indent=1)

    cats = collections.Counter(c["cat"] for c in unique)
    adv = [c for c in unique if c["cat"] == "Ваншоты"]
    print(f"карточек {len(unique)} (дублей схлопнуто {dups}, перенесено в «Другие НРИ» {moved}), выкинуто файлов {len(dropped)}")
    print("категории:", dict(cats.most_common()))
    print(f"ваншоты: {len(adv)}, с уровнем {sum(bool(c.get('level')) for c in adv)}, "
          f"с игроками {sum(bool(c.get('players')) for c in adv)}; на полное чтение: {len(nfr)}")
    print("новые подкатегории:", collections.Counter((c["cat"], c["sub"]) for c in unique if c.get("sub_new")).most_common())
    covered = {m for c in cards for m in c["files"]} | {d["msg_id"] for d in dropped}
    missing = set(files) - covered
    print("файлы без карточки:", len(missing), sorted(missing)[:20])


if __name__ == "__main__":
    main()
