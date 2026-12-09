"""Pick EDHREC bracket 3 decklists for the user to copy by hand (EDHREC blocks scripted access to the card lists
themselves, so only its open deck index is read here: one request per commander, a few seconds apart).
1. the most popular commanders of the past year; 2. their bracket 3 deck counts; 3. for the top N, three typical
bracket 3 lists (recently saved, usual land count, middle price, type mix closest to the bracket 3 median).
Writes backend/edhrec/picks.json and picks.md (links), or edhrec/ when there is no backend checkout."""
import json, os, statistics, sys, time, urllib.request
N = int(os.environ.get("N", "10")); PER = int(os.environ.get("PER", "3")); POOL = int(os.environ.get("POOL", "40")); SKIP = int(os.environ.get("SKIP", "0")); TAG = os.environ.get("TAG", "")
UA = {"User-Agent": "sisko-forge-tests/1.0 (deck testing; low volume)"}
def get(u):
    for t in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30))
        except Exception as e: print("fetch failed:", u.split('/pages/')[-1], e); time.sleep(5)
    return None
top = get("https://json.edhrec.com/pages/commanders/year.json") or {}
views = []
for cl in (top.get("container", {}).get("json_dict", {}).get("cardlists") or []):
    views += cl.get("cardviews") or []
cands = [(v.get("name"), v.get("sanitized") or v.get("url", "").split("/")[-1]) for v in views][:POOL]
# NAMES="A;B;C": these commanders instead of the most popular ones (e.g. gaps in the database's coverage)
import re as _re
if os.environ.get("NAMES"):
    slug_ = lambda n: _re.sub(r"[^a-z0-9]+", "-", n.lower().replace("'", "").replace(",", "")).strip("-")
    cands = [(n.strip(), slug_(n.strip())) for n in os.environ["NAMES"].split(";") if n.strip()]
print(f"{len(cands)} popular commanders")
counts = []
for name, slug in cands:
    time.sleep(3); j = get(f"https://json.edhrec.com/pages/decks/{slug}.json")
    if not j: continue
    b3 = int((j.get("bracket_counts") or {}).get("3", 0)); counts.append((b3, name, slug))
counts.sort(reverse=True); picks = []
for b3, name, slug in (counts[:N] if os.environ.get("NAMES") else counts[SKIP:SKIP + N]):   # named: skip only tags the file
    time.sleep(3); j = get(f"https://json.edhrec.com/pages/decks/{slug}/upgraded.json")
    rows = [r for r in (j or {}).get("table") or [] if r.get("bracket") == 3]
    recent = sorted(rows, key=lambda r: r.get("savedate", ""), reverse=True)[:400] or rows
    T = ["creature", "instant", "sorcery", "artifact", "enchantment", "planeswalker", "land"]
    med = {k: statistics.median(r.get(k, 0) for r in recent) for k in T + ["price"]}
    ok = [r for r in recent if 33 <= r.get("land", 0) <= 38 and 0.5 * med["price"] <= r.get("price", 0) <= 2 * med["price"]]
    ok.sort(key=lambda r: sum(abs(r.get(k, 0) - med[k]) for k in T))
    chosen = ok[:PER]
    picks.append({"commander": name, "slug": slug, "bracket3_decks": b3,
                  "lists": [{"id": r["urlhash"], "url": f"https://edhrec.com/deckpreview/{r['urlhash']}", "saved": r.get("savedate"),
                             "price": r.get("price"), "land": r.get("land"), "tags": r.get("tags")} for r in chosen]})
    print(f"{name}: {b3} bracket 3 decks, picked {len(chosen)}")
out = "backend/edhrec" if os.path.isdir("backend/.git") else "edhrec"; os.makedirs(out, exist_ok=True)
json.dump(picks, open(f"{out}/picks{TAG}.json", "w"), indent=1)
md = ["# EDHREC bracket 3 lists to copy\n", "Open each link, copy the decklist (or open the original on Moxfield/Archidekt: Export -> Text), paste it to Claude.\n"]
for p in picks:
    md.append(f"\n## {p['commander']} ({p['bracket3_decks']:,} bracket 3 decks)\n")
    for k, l in enumerate(p["lists"], 1): md.append(f"{k}. {l['url']}  (saved {l['saved']}, ${l['price']}, {l['land']} lands)")
open(f"{out}/picks{TAG}.md", "w").write("\n".join(md) + "\n"); print("written", out)
