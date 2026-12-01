"""Build classification batches: post text + files with first-pages text and grep facts.

Usage: python3 scripts/make_batches.py data/posts.json data/head data/batches [--skip data/sample_ids.json]
"""
import json
import sys
from pathlib import Path

BUDGET = 110_000  # символов входа на одного агента
POST_TEXT = 2500
HEAD_CHARS = 1800


def main(posts_path, head_dir, out_dir, skip_path=None):
    posts = json.load(open(posts_path))
    facts = json.loads((Path(head_dir) / "facts.json").read_text())
    skip = set(json.load(open(skip_path))) if skip_path else set()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    batches, cur, size = [], [], 0
    for p in posts:
        if p["id"] in skip:
            continue
        files = []
        for f in p["files"]:
            fa = facts.get(str(f["msg_id"]), {})
            head_file = Path(head_dir) / f"{f['msg_id']}.txt"
            head = head_file.read_text()[:HEAD_CHARS] if head_file.exists() else ""
            files.append({
                "msg_id": f["msg_id"], "name": f["name"], "size_mb": round(f["size"] / 2**20, 1),
                "pages": fa.get("pages"), "scan": fa.get("scan"), "hints": fa.get("hints", []),
                "systems_mentioned": fa.get("systems", []), "first_pages": head,
            })
        item = {"post": p["id"], "date": p["date"], "hashtags": p["hashtags"],
                "text": p["text"][:POST_TEXT], "files": files}
        n = len(json.dumps(item, ensure_ascii=False))
        if cur and size + n > BUDGET:
            batches.append(cur)
            cur, size = [], 0
        cur.append(item)
        size += n
    if cur:
        batches.append(cur)
    for i, b in enumerate(batches):
        (out / f"in_{i:02d}.json").write_text(json.dumps(b, ensure_ascii=False, indent=1))
    print(f"{len(batches)} batches, {sum(len(b) for b in batches)} posts")


if __name__ == "__main__":
    main(*sys.argv[1:4], sys.argv[5] if len(sys.argv) > 5 else None)
