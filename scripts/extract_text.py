"""Extract full text of PDF/DOCX files of given posts into data/text/<msg_id>.txt.

Usage: python scripts/extract_text.py data/posts.json data/text 168 207 ...
Files with too little text (scans) are reported as NO_TEXT.
"""
import json
import logging
import re
import sys
import zipfile
from pathlib import Path

from pypdf import PdfReader

logging.disable(logging.WARNING)


def pdf_text(path):
    reader = PdfReader(path)
    return "\n\n".join(f"--- page {i + 1} ---\n{p.extract_text() or ''}" for i, p in enumerate(reader.pages))


def docx_text(path):
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    xml = re.sub(r"</w:p>", "\n", xml)
    return re.sub(r"<[^>]+>", "", xml)


def main(posts_path, out_dir, ids):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    posts = {p["id"]: p for p in json.load(open(posts_path))}
    for pid in ids:
        for f in posts[pid]["files"]:
            ext = f["name"].lower().rsplit(".", 1)[-1]
            target = out / f"{f['msg_id']}.txt"
            if ext not in ("pdf", "docx") or target.exists():
                continue
            try:
                text = pdf_text(f["path"]) if ext == "pdf" else docx_text(f["path"])
            except Exception as e:
                print(f"[{pid}] {f['name']}: ERROR {e}")
                continue
            chars = len(re.sub(r"\s|--- page \d+ ---", "", text))
            target.write_text(text)
            print(f"[{pid}] {f['msg_id']} {f['name']}: {chars} chars{' NO_TEXT' if chars < 500 else ''}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3:]])
