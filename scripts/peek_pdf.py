"""Print level/player hints from the first pages of PDFs attached to given posts.

Usage: python scripts/peek_pdf.py data/posts.json 168 207 ...
"""
import json
import logging
import re
import sys

from pypdf import PdfReader

logging.disable(logging.WARNING)
PAGES = 4
HINT = re.compile(
    r"[^.\n]{0,60}(уров|level|игрок|персонаж|player|character|час|hour|сесси|session)[^.\n]{0,60}",
    re.I,
)


def first_pages_text(path):
    reader = PdfReader(path)
    return "\n".join((reader.pages[i].extract_text() or "") for i in range(min(PAGES, len(reader.pages))))


def main(posts_path, ids):
    posts = {p["id"]: p for p in json.load(open(posts_path))}
    for pid in ids:
        for f in posts[pid]["files"]:
            if not f["name"].lower().endswith(".pdf"):
                continue
            try:
                text = first_pages_text(f["path"])
            except Exception as e:  # битые/зашифрованные PDF
                print(f"[{pid}] {f['name']}: ERROR {e}")
                continue
            hints = [re.sub(r"\s+", " ", m.group(0)).strip() for m in HINT.finditer(text)]
            hints = [h for h in hints if re.search(r"\d", h)][:4]
            print(f"[{pid}] {f['name']} | chars={len(text)} | {' || '.join(hints) or '-'}")


if __name__ == "__main__":
    main(sys.argv[1], [int(x) for x in sys.argv[2:]])
