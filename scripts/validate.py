"""Validate classification outputs against inputs and schema.

Usage: python3 scripts/validate.py data/schema.json data/batches [NN ...]
"""
import json
import sys
from pathlib import Path

ADV = {"Ваншоты", "Кампании"}
OTHER_TAGS = {"официальное", "для игроков", "печать", "новичкам"}


def check(schema, inp, out):
    problems = []
    cats = schema["categories"]
    adv_tags = {t for group in schema["adventure_tags"].values() for t in group} | {"официальное"}
    expected = {f["msg_id"]: p["post"] for p in inp for f in p["files"]}
    seen = {}
    for c in out.get("cards", []):
        for m in c.get("files", []):
            if m in seen:
                problems.append(f"msg {m} в двух карточках")
            seen[m] = c["post"]
        if c.get("cat") not in cats:
            problems.append(f"post {c['post']} «{c.get('title')}»: неизвестная категория {c.get('cat')}")
        allowed = adv_tags if c.get("cat") in ADV else OTHER_TAGS
        bad = [t for t in c.get("tags", []) if t not in allowed]
        if bad:
            problems.append(f"post {c['post']} «{c.get('title')}»: теги вне словаря {bad}")
    for d in out.get("dropped", []):
        if d["msg_id"] in seen:
            problems.append(f"msg {d['msg_id']} и в карточке, и в dropped")
        seen[d["msg_id"]] = d["post"]
    missing = sorted(set(expected) - set(seen))
    extra = sorted(set(seen) - set(expected))
    if missing:
        problems.append(f"не покрыты msg_id: {missing}")
    if extra:
        problems.append(f"лишние msg_id: {extra}")
    return problems


def main(schema_path, batch_dir, *nums):
    schema = json.load(open(schema_path))
    d = Path(batch_dir)
    nums = nums or sorted(p.stem[4:] for p in d.glob("out_*.json"))
    for n in nums:
        inp = json.load(open(d / f"in_{n}.json"))
        out_path = d / f"out_{n}.json"
        if not out_path.exists():
            print(f"[{n}] нет выхода")
            continue
        try:
            out = json.load(open(out_path))
        except json.JSONDecodeError as e:
            print(f"[{n}] битый JSON: {e}")
            continue
        probs = check(schema, inp, out)
        cards = out.get("cards", [])
        nfr = sum(bool(c.get("needs_full_read")) for c in cards)
        print(f"[{n}] постов {len(inp)}, карточек {len(cards)}, dropped {len(out.get('dropped', []))}, "
              f"needs_full_read {nfr}, проблем {len(probs)}")
        for p in probs[:15]:
            print("    " + p)


if __name__ == "__main__":
    main(*sys.argv[1:])
