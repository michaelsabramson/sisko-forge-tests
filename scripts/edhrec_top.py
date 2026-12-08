"""EDHREC's most popular commanders (past year), in rank order, from its open commander index (a few requests, seconds
apart). Writes backend/edhrec/top-commanders.json [{rank, name, decks}] for the coverage report (export_priors.py)."""
import json, os, time, urllib.request
N = int(os.environ.get("N", "2000"))
UA = {"User-Agent": "sisko-forge-tests/1.0 (deck testing; low volume)"}
def get(u):
    for t in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30))
        except Exception as e: print("fetch failed:", u, e); time.sleep(5)
    return None
out = []; url = "https://json.edhrec.com/pages/commanders/year.json"; pages = 0
while url and len(out) < N and pages < 60:
    j = get(url); pages += 1
    if not j: break
    lists = (j.get("container", {}).get("json_dict", {}).get("cardlists") or []) if "container" in j else [j]
    nxt = None
    for cl in lists:
        for v in cl.get("cardviews") or []:
            out.append({"rank": len(out) + 1, "name": v.get("name"), "decks": v.get("num_decks") or v.get("inclusion")})
        nxt = nxt or cl.get("more")
    nxt = nxt or j.get("more")
    if pages == 1: print("page keys:", list(j)[:12], "| first list keys:", list(lists[0])[:12] if lists else None, "| more:", nxt)
    url = f"https://json.edhrec.com/pages/{nxt}" if nxt and not str(nxt).startswith("http") else nxt
    time.sleep(3)
seen = set(); top = []
for r in out:
    if r["name"] and r["name"] not in seen: seen.add(r["name"]); top.append({**r, "rank": len(top) + 1})
top = top[:N]
d = "backend/edhrec" if os.path.isdir("backend/.git") else "edhrec"; os.makedirs(d, exist_ok=True)
json.dump(top, open(f"{d}/top-commanders.json", "w"), indent=0)
print(f"{len(top)} commanders from {pages} pages -> {d}/top-commanders.json; last: {top[-1] if top else None}")
