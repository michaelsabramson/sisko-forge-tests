"""How much Commander decklist data TopDeck.gg's API offers (formats "EDH" and "Casual EDH"), in aggregate only.
Prints counts, decklist coverage, commander popularity and a Game Changer based bracket estimate. No decklists or
player names are printed or saved (the run log is public). Needs TOPDECK_KEY. Data provided by TopDeck.gg."""
import collections, json, os, re, sys, time, urllib.request

KEY = os.environ["TOPDECK_KEY"].strip()
DAYS = int(os.environ.get("DAYS", "365"))
gc = {s["name"].split(" // ")[0] for s in json.load(open("decks/staples.json")) if s.get("gc")}

def post(body):
    req = urllib.request.Request("https://topdeck.gg/api/v2/tournaments", data=json.dumps(body).encode(),
                                 headers={"Authorization": KEY, "Content-Type": "application/json",
                                          "User-Agent": "sisko-forge-tests probe"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(20); continue
            print(f"HTTP {e.code}: {e.read()[:200]!r}"); return []
    return []

def deck_cards(row):
    """(commanders, mainboard names) from deckObj, else from the decklist text."""
    obj = row.get("deckObj") or {}
    if obj.get("Commanders") or obj.get("Mainboard"):
        return list((obj.get("Commanders") or {}).keys()), list((obj.get("Mainboard") or {}).keys())
    text = row.get("decklist") or ""
    if not isinstance(text, str) or "~~" not in text:
        return [], []
    cmd, main, sec = [], [], None
    for line in text.splitlines():
        m = re.match(r"~~(.*)~~", line.strip())
        if m: sec = m.group(1).lower(); continue
        m = re.match(r"\s*(\d+)\s+(.+?)\s*$", line)
        if not m: continue
        (cmd if sec and "commander" in sec else main).append(m.group(2))
    return cmd, main

now = int(time.time())
for fmt in ("Casual EDH", "EDH"):
    tours = players = lists = structured = links = 0
    sizes = collections.Counter(); cmdrs = collections.Counter(); gcs = collections.Counter()
    for k in range(0, DAYS, 30):
        end = now - k * 86400; start = end - 30 * 86400
        res = post({"game": "Magic: The Gathering", "format": fmt, "start": start, "end": end, "columns": ["decklist"]})
        time.sleep(13)   # 5 requests a minute on this endpoint
        for t in res or []:
            tours += 1
            st = t.get("standings") or []
            players += len(st); sizes[min(len(st) // 8 * 8, 64)] += 1
            for row in st:
                d = row.get("decklist")
                if not d: continue
                if isinstance(d, str) and d.startswith("http"): links += 1; continue
                c, m = deck_cards(row)
                if not c and not m: continue
                lists += 1; structured += bool(row.get("deckObj"))
                cmdrs[" + ".join(sorted(c)) or "?"] += 1
                gcs[min(sum(1 for x in m + c if x in gc), 4)] += 1
    print(f"\n=== {fmt}, last {DAYS} days ===")
    print(f"tournaments {tours}, players {players}, decklists {lists} ({structured} structured), deck links only {links}")
    print("tournament sizes (players, rounded down to 8):", dict(sorted(sizes.items())))
    print("Game Changers per deck (4 = 4 or more; bracket 3 allows up to 3):", dict(sorted(gcs.items())))
    print("distinct commanders:", len(cmdrs))
    for c, n in cmdrs.most_common(30): print(f"  {n:5d}  {c}")
