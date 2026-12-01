"""Render first-page covers (macOS Quick Look) for catalog files without a Telegram thumbnail.

Usage: python3 scripts/make_covers.py   -> data/covers/<msg_id>.png
Resumable: existing covers are skipped.
"""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COVERS = ROOT / "data" / "covers"
RENDERABLE = {"pdf", "docx", "doc", "epub", "png", "jpg", "jpeg"}


def main():
    COVERS.mkdir(parents=True, exist_ok=True)
    catalog = json.load(open(ROOT / "data" / "catalog.json"))
    todo = []
    for c in catalog:
        if any(f["thumb"] for f in c["file_info"]):
            continue
        main_file = next((f for f in c["file_info"] if f["name"].lower().rsplit(".", 1)[-1] in RENDERABLE), None)
        if main_file and not (COVERS / f"{main_file['msg_id']}.png").exists():
            todo.append(main_file)
    print(f"{len(todo)} covers to render", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        for i, f in enumerate(todo, 1):
            subprocess.run(["qlmanage", "-t", "-s", "400", "-o", tmp, str(ROOT / f["path"])],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
            out = Path(tmp) / (Path(f["path"]).name + ".png")
            if out.exists():
                shutil.move(out, COVERS / f"{f['msg_id']}.png")
            if i % 50 == 0:
                print(f"{i}/{len(todo)}", flush=True)
    print("done:", len(list(COVERS.glob("*.png"))), "covers")


if __name__ == "__main__":
    main()
