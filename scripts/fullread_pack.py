"""Repack full-read work: small items read in full, big books replaced by a digest.

Usage: python3 scripts/fullread_pack.py   (reads data/fullread/in_*.json, rewrites them)
"""
import glob
import json
import os
import re
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
FULL_LIMIT = 80_000      # до этого размера читаем целиком
BUDGET = 230_000         # символов на агента
DIGEST_CAP = 45_000
HEAD_PAGES = 4
LINE = re.compile(
    r"уров|level|персонаж|игрок|player|character|\bCR\b|опасность|\bПО\s*\d|класс доспеха|armou?r class|хиты|hit points|"
    r"глава|chapter|часть|part\b|приключени|adventure|эпизод|episode|содержание|contents",
    re.I,
)


def digest(path):
    text = Path(path).read_text()
    pages = re.split(r"--- page (\d+) ---\n", text)
    # pages = ['', '1', text1, '2', text2, ...]
    out, size = [], 0
    for i in range(1, len(pages), 2):
        num, body = int(pages[i]), pages[i + 1]
        if num <= HEAD_PAGES:
            chunk = f"=== стр. {num} (целиком) ===\n{body.strip()}\n"
        else:
            lines = [l.strip() for l in body.splitlines() if LINE.search(l) and len(l.strip()) > 3]
            if not lines:
                continue
            chunk = f"=== стр. {num} ===\n" + "\n".join(dict.fromkeys(lines)) + "\n"
        if size + len(chunk) > DIGEST_CAP:
            out.append("=== выжимка обрезана по лимиту ===")
            break
        out.append(chunk)
        size += len(chunk)
    return "\n".join(out)


def main():
    items = [x for f in sorted(glob.glob(str(DATA / "fullread" / "in_*.json"))) for x in json.load(open(f))]
    for f in glob.glob(str(DATA / "fullread" / "in_*.json")):
        os.remove(f)
    for it in items:
        if it["size"] <= FULL_LIMIT:
            it["mode"] = "full"
            continue
        it["mode"] = "digest"
        for t in it["texts"]:
            dpath = Path(t["path"]).with_suffix(".digest.txt")
            dpath.write_text(digest(t["path"]))
            t["path"], t["chars"] = str(dpath), dpath.stat().st_size // 2
        it["size"] = sum(t["chars"] for t in it["texts"])

    items.sort(key=lambda w: -w["size"])
    batches, sizes = [], []
    for w in items:
        for i, s in enumerate(sizes):
            if s + w["size"] <= BUDGET:
                batches[i].append(w)
                sizes[i] += w["size"]
                break
        else:
            batches.append([w])
            sizes.append(w["size"])
    for i, b in enumerate(batches):
        (DATA / "fullread" / f"in_{i:02d}.json").write_text(json.dumps(b, ensure_ascii=False, indent=1))
    full = sum(w["mode"] == "full" for w in items)
    print(f"{len(items)} items ({full} full, {len(items) - full} digest) -> {len(batches)} batches; "
          f"sizes k: {[s // 1000 for s in sizes]}")


if __name__ == "__main__":
    main()
