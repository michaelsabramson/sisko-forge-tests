#!/usr/bin/env python3
"""Bundle every results/*.md into docs/data/results.json (Dec 24, app load speed).

The app used to fetch ~400 result files one by one on every start; on a phone that took minutes and some failed. It now
reads this one file and fetches separately only files whose git blob hash differs from the bundle's (a result saved
after the bundle). Run before committing results (commitresults.sh, peek.yml, dispatcher.yml)."""
import hashlib, json, os, glob

def blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()

files = {}
for p in sorted(glob.glob("results/*.md")):
    data = open(p, "rb").read()
    files[p] = {"sha": blob_sha(data), "text": data.decode("utf-8", "replace")}
os.makedirs("docs/data", exist_ok=True)
out = json.dumps({"files": files}, ensure_ascii=False, separators=(",", ":"))
path = "docs/data/results.json"
if not os.path.exists(path) or open(path, encoding="utf-8").read() != out:
    open(path, "w", encoding="utf-8").write(out)
print(f"bundled {len(files)} result files")
