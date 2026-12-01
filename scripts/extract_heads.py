"""For every file in posts.json: save the first pages' text and grep the full text for adventure facts.

Usage: python scripts/extract_heads.py data/posts.json data/head
Writes data/head/<msg_id>.txt (first HEAD_PAGES pages) and data/head/facts.json:
  {msg_id: {"pages": N, "chars_head": n, "scan": bool, "hints": [...], "systems": [...]}}
Resumable: files already in facts.json are skipped.
"""
import json
import logging
import re
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from pypdf import PdfReader

logging.disable(logging.WARNING)
HEAD_PAGES = 2
MAX_GREP_PAGES = 80  # для огромных книг не читаем всё

HINT = re.compile(
    r"[^.\n]{0,70}(?:уровн|level|персонаж\w* \d|\d+\s*[-–]\s*\d+\s*(?:игрок|персонаж)|player|час(?:а|ов)\b|hour|сесси|session)[^.\n]{0,70}",
    re.I,
)
SYSTEMS = {
    "Pathfinder": r"pathfinder|патфайндер",
    "Зов Ктулху": r"call of cthulhu|зов ктулху",
    "Trail of Cthulhu": r"trail of cthulhu",
    "Dungeon World": r"dungeon world|grim world",
    "D&D 2024": r"\b2024\b|5\.5e|5e24",
    "D&D 3.5": r"\b3\.5\b",
    "OSR": r"\bosr\b|old.school",
    "Savage Worlds": r"savage worlds|дикий мир",
    "Shadowdark": r"shadowdark",
    "Mörk Borg": r"m[öo]rk borg",
}


def page_texts(path):
    reader = PdfReader(path)
    n = len(reader.pages)
    texts = []
    for i in range(min(n, MAX_GREP_PAGES)):
        try:
            texts.append(reader.pages[i].extract_text() or "")
        except Exception:
            texts.append("")
    return n, texts


def docx_text(path):
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    return re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n", xml))


def process(f, out_dir):
    ext = f["name"].lower().rsplit(".", 1)[-1]
    res = {"pages": None, "chars_head": 0, "scan": False, "hints": [], "systems": []}
    if ext == "pdf":
        n, texts = page_texts(f["path"])
        head = "\n\n".join(f"--- page {i + 1} ---\n{t}" for i, t in enumerate(texts[:HEAD_PAGES]))
        full = "\n".join(texts)
        res["pages"] = n
        res["scan"] = len(re.sub(r"\s", "", full)) < 200 * min(n, MAX_GREP_PAGES) / 10
    elif ext == "docx":
        full = docx_text(f["path"])
        head = full[:6000]
    elif ext == "txt":
        full = Path(f["path"]).read_text(errors="replace")
        head = full[:6000]
    else:
        return res
    res["chars_head"] = len(re.sub(r"\s", "", head))
    (Path(out_dir) / f"{f['msg_id']}.txt").write_text(head)
    hints = []
    for m in HINT.finditer(full):
        h = re.sub(r"\s+", " ", m.group(0)).strip()
        if re.search(r"\d", h) and h not in hints:
            hints.append(h)
    res["hints"] = hints[:8]
    res["systems"] = [s for s, rx in SYSTEMS.items() if re.search(rx, full, re.I)]
    return res


def main(posts_path, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    facts_path = out / "facts.json"
    facts = json.loads(facts_path.read_text()) if facts_path.exists() else {}
    files = [f for p in json.load(open(posts_path)) for f in p["files"] if str(f["msg_id"]) not in facts]
    print(f"{len(files)} files to process", flush=True)
    with ProcessPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(process, f, out_dir): f for f in files}
        for i, fut in enumerate(as_completed(futures), 1):
            f = futures[fut]
            try:
                facts[str(f["msg_id"])] = fut.result()
            except Exception as e:
                facts[str(f["msg_id"])] = {"error": str(e)[:200]}
            if i % 100 == 0:
                facts_path.write_text(json.dumps(facts, ensure_ascii=False))
                print(f"{i}/{len(files)}", flush=True)
    facts_path.write_text(json.dumps(facts, ensure_ascii=False))
    print("done")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
