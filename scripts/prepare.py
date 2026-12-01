"""Turn the Telegram Desktop export into a list of posts: description + attached files.

Usage: python3 scripts/prepare.py ChatExport_2026-11-17 > data/posts.json
"""
import json
import re
import sys
from pathlib import Path

CHANNEL = "sneaky_dice"
MAX_GAP = 24 * 3600  # описание старше суток к файлу не привязываем


def text_of(msg):
    return "".join(e["text"] for e in msg.get("text_entities", [])).strip()


def hashtags(msg):
    tags = set()
    for e in msg.get("text_entities", []):
        if e["type"] == "hashtag":
            t = e["text"].split("@")[0].lower()
            t = {"#офицальныештуки": "#официальныештуки", "#другиенр": "#другиенри"}.get(t, t)
            tags.add(t)
    return sorted(tags)


def clean(text):
    text = re.sub(r"#\w+(@\w+)?", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def is_doc(msg):
    return "file" in msg and not msg["file"].startswith("(")


def main(export_dir):
    export = Path(export_dir)
    messages = json.loads((export / "result.json").read_text())["messages"]

    posts, current, pending = [], None, None
    for msg in messages:
        if msg["type"] != "message":
            continue
        has_text = bool(text_of(msg))
        if not is_doc(msg):
            if has_text:
                pending, current = msg, None  # новый текстовый пост закрывает пачку файлов
            continue

        if current is None or has_text:
            desc = msg if has_text else pending
            gap = int(msg["date_unixtime"]) - int(desc["date_unixtime"]) if desc else None
            if desc is not None and not has_text and gap > MAX_GAP:
                desc, gap = None, None
            current = {
                "id": (desc or msg)["id"],
                "date": (desc or msg)["date"][:10],
                "url": f"https://t.me/{CHANNEL}/{(desc or msg)['id']}",
                "text": clean(text_of(desc)) if desc else "",
                "hashtags": hashtags(desc) if desc else [],
                "desc_gap_sec": gap,
                "files": [],
            }
            posts.append(current)
            pending = None

        current["files"].append({
            "msg_id": msg["id"],
            "name": msg.get("file_name") or Path(msg["file"]).name,
            "path": str(export / msg["file"]),
            "size": msg["file_size"],
            "mime": msg.get("mime_type"),
            "thumb": str(export / msg["thumbnail"]) if msg.get("thumbnail") else None,
        })

    json.dump(posts, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
