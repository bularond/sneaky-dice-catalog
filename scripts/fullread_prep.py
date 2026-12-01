"""Prepare full-read batches for adventures with missing level/players.

Usage: <venv>/python scripts/fullread_prep.py <ocr_binary>
For each PDF/DOCX of cards in data/needs_full_read.json: extract full text to data/text/<msg_id>.txt;
if text is missing or garbled, OCR up to OCR_PAGES pages. Then split items into batches
data/fullread/in_NN.json by text size.
"""
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TEXT = DATA / "text"
OCR_PAGES = 80
BUDGET = 260_000  # символов текста на агента (~80-100k токенов)


def quality(text):
    """Share of 'normal' letters among non-space chars; garbled Cyrillic gives junk symbols."""
    s = re.sub(r"\s|--- page \d+ ---", "", text)
    if not s:
        return 0.0, 0
    good = len(re.findall(r"[A-Za-zА-Яа-яЁё0-9.,;:!?()\-–—«»\"']", s))
    return good / len(s), len(s)


def extract(f):
    out = TEXT / f"{f['msg_id']}.txt"
    if out.exists():
        return out.read_text()
    ext = f["name"].lower().rsplit(".", 1)[-1]
    text = ""
    try:
        if ext == "pdf":
            r = PdfReader(f["path"])
            text = "\n\n".join(f"--- page {i + 1} ---\n{p.extract_text() or ''}" for i, p in enumerate(r.pages))
        elif ext == "docx":
            with zipfile.ZipFile(f["path"]) as z:
                xml = z.read("word/document.xml").decode("utf-8", "replace")
            text = re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n", xml))
    except Exception as e:
        print(f"  extract error {f['name']}: {e}")
    out.write_text(text)
    return text


def main(ocr_bin):
    TEXT.mkdir(exist_ok=True)
    (DATA / "fullread").mkdir(exist_ok=True)
    items = json.load(open(DATA / "needs_full_read.json"))
    work = []
    for it in items:
        texts, skipped = [], []
        for f in it["files"]:
            ext = f["name"].lower().rsplit(".", 1)[-1]
            if ext not in ("pdf", "docx"):
                skipped.append(f["name"])
                continue
            text = extract(f)
            q, n = quality(text)
            if ext == "pdf" and (n < 2000 or q < 0.85):
                print(f"  OCR {f['msg_id']} {f['name']} (chars={n}, quality={q:.2f})", flush=True)
                ocr_out = TEXT / f"{f['msg_id']}.ocr.txt"
                if not ocr_out.exists():
                    subprocess.run([ocr_bin, f["path"], str(ocr_out), str(OCR_PAGES)], stderr=subprocess.DEVNULL)
                if ocr_out.exists():
                    text = ocr_out.read_text()
                    (TEXT / f"{f['msg_id']}.txt").write_text(text)
            texts.append({"msg_id": f["msg_id"], "name": f["name"], "path": str(TEXT / f"{f['msg_id']}.txt"),
                          "chars": len(text), "pages": text.count("--- page ")})
        work.append({**{k: it[k] for k in ("key", "title", "post", "level", "players", "system")},
                     "texts": texts, "not_readable": skipped, "size": sum(t["chars"] for t in texts)})

    work.sort(key=lambda w: -w["size"])
    batches, sizes = [], []
    for w in work:
        # большие книги — отдельным агентом
        for i, s in enumerate(sizes):
            if s + w["size"] <= BUDGET and len(batches[i]) < 8:
                batches[i].append(w)
                sizes[i] += w["size"]
                break
        else:
            batches.append([w])
            sizes.append(w["size"])
    for i, b in enumerate(batches):
        (DATA / "fullread" / f"in_{i:02d}.json").write_text(json.dumps(b, ensure_ascii=False, indent=1))
    print(f"{len(work)} items -> {len(batches)} batches; sizes (k chars): {[s // 1000 for s in sizes]}")
    print("no readable text:", [w["title"] for w in work if not w["texts"]])


if __name__ == "__main__":
    main(sys.argv[1])
