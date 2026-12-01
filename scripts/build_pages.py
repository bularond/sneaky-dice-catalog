"""Build a self-contained static site for GitHub Pages: descriptions + links to Telegram, no material files.

Usage: python3 scripts/build_pages.py [out_dir=docs]
Output: <out>/index.html, style.css, app.js, catalog.json, thumbs/<msg_id>.jpg (small covers).
Files are not copied: every file links to its Telegram message https://t.me/sneaky_dice/<msg_id>.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "docs")
CHANNEL = "https://t.me/sneaky_dice"
KEEP = ["id", "post", "title", "cat", "sub", "system", "lang", "level", "level_source", "players", "duration",
        "tags", "source", "summary", "note", "note_dup", "split_from", "level_min", "level_max",
        "players_min", "players_max", "url", "date", "also_posts"]
IMAGE_EXT = {"jpg", "jpeg", "png", "gif", "webp"}
THUMB_PX = 320


def make_thumb(src: Path, dst: Path):
    if dst.exists():
        return True
    r = subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "70", "-Z", str(THUMB_PX),
                        str(src), "--out", str(dst)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return r.returncode == 0 and dst.exists()


def main():
    catalog = json.load(open(ROOT / "data" / "catalog.json"))
    (OUT / "thumbs").mkdir(parents=True, exist_ok=True)
    out, made = [], 0
    for c in catalog:
        card = {k: c[k] for k in KEEP if c.get(k) not in (None, [], "")}
        files = []
        for f in c["file_info"]:
            entry = {"name": f["name"], "size": f["size"], "tg": f"{CHANNEL}/{f['msg_id']}"}
            src = f["thumb"] or (f["path"] if f["name"].lower().rsplit(".", 1)[-1] in IMAGE_EXT else None)
            if src and make_thumb(ROOT / src, OUT / "thumbs" / f"{f['msg_id']}.jpg"):
                entry["thumb"] = f"thumbs/{f['msg_id']}.jpg"
                made += 1
            files.append(entry)
        card["file_info"] = files
        out.append(card)
    json.dump(out, open(OUT / "catalog.json", "w"), ensure_ascii=False, separators=(",", ":"))
    for name in ("index.html", "style.css", "app.js"):
        shutil.copy(ROOT / "site" / name, OUT / name)
    (OUT / ".nojekyll").touch()
    print(f"{len(out)} cards, {made} thumbs -> {OUT}")


if __name__ == "__main__":
    main()
