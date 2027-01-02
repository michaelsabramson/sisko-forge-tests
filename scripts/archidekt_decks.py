"""Priors-database decks from Archidekt (Dec 13, 2026): real public Commander lists for the commanders the TopDeck lists
cover thinly. Archidekt's developer said on their Discord (Dec 12, 2026) that reading the API is fine as long as it causes
no problems, so this is slow on purpose: one request every DELAY seconds (default 2.5), every deck fetched once (the state
file remembers what was seen), and it stops for the day after repeated errors.

Targets: the commanders in backend/edhrec/top-commanders.json; up to PER_TOP real lists for the first TOP of them and
PER_REST for the rest, counting the TD- / EDH- / ARC- lists already in backend/decks. Each kept list:
  public Commander deck, updated in the last year, author bracket 3 or unset (never 1, 2, 4, 5), exactly the target
  commander(s) in the Commander category, 100 cards, every card known to Forge, passes the bracket 3 check
  (scripts/topdeck_probe.bracket3), and shares at most 85% of its cards with a list already kept for that commander.
Written to backend/decks/ARC-<name>-<n>.dck with the deck's Archidekt address (credit to Archidekt and the deck's owner;
no usernames are stored or printed: the run log is public).

Search: the public search page (archidekt.com/search/decks?commanderName=...&deckFormat=3&orderBy=-viewCount&page=N),
whose embedded Next.js data lists ~60 decks a page; decks: archidekt.com/api/decks/<id>/. Board rule (verified by others
against Archidekt's own counts): a card's first category decides; "Sideboard" is always out; otherwise in iff that category
is marked includedInDeck (or the card has no category); token entries are never in.

Runs for MINUTES (default 330) and saves its state, so the workflow chains runs until every commander is done.
    PYTHONPATH=scripts python3 scripts/archidekt_decks.py"""
import collections, glob, gzip, json, os, re, sys, time, urllib.parse, urllib.request
import topdeck_probe as tp

B = "backend"
DELAY = float(os.environ.get("DELAY", "2.5")); MINUTES = float(os.environ.get("MINUTES", "330"))
TOP = int(os.environ.get("TOP", "500")); PER_TOP = int(os.environ.get("PER_TOP", "15")); PER_REST = int(os.environ.get("PER_REST", "5"))
MAX_CMD = int(os.environ.get("MAX_COMMANDERS", "2000"))
# BRACKET=2 (Jan 2, 2027, user: "pull a bunch of b2 decks from arch for the db"): author bracket exactly 2, the bracket 2
# check (topdeck_probe.bracket2), files ARC2-<name>-<n>.dck, its own state file; the caps count only ARC2- lists
BRACKET = int(os.environ.get("BRACKET", "3")); SUF = "" if BRACKET == 3 else f"-b{BRACKET}"; PFX = "ARC-" if BRACKET == 3 else f"ARC{BRACKET}-"
UA = "DeckLab-research/1.0 (slow, cached; see archidekt.com/forum/thread/29244859)"
STATE = f"{B}/archidekt/state{SUF}.json"
t0 = time.time()
os.makedirs(f"{B}/archidekt", exist_ok=True)
st = json.load(open(STATE)) if os.path.exists(STATE) else {"seen": [], "pages": {}, "done": [], "made": 0, "requests": 0}
seen = set(st["seen"]); done = set(st["done"])

forge = {l.split("\t")[0].strip() for l in open("docs/forge-cards.txt", encoding="utf-8") if not l.startswith("#")}
SPLIT = json.load(open("decks/split-names.json"))
BACK = json.load(open("decks/backface-names.json")) if os.path.exists("decks/backface-names.json") else {}
def fx(n):
    n = n.replace("’", "'"); f = n.split(" // ")[0].strip(); f = BACK.get(f, f)
    return SPLIT.get(f, f) if f in forge else None

# ---- polite HTTP ----
last = [0.0]; errors = [0]
def get(url, as_json=True):
    for attempt in range(4):
        wait = DELAY - (time.time() - last[0])
        if wait > 0: time.sleep(wait)
        last[0] = time.time(); st["requests"] += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json, text/html"})
            with urllib.request.urlopen(req, timeout=40) as r:
                body = r.read().decode("utf-8", "replace")
            errors[0] = 0
            return json.loads(body) if as_json else body
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            errors[0] += 1
            time.sleep(30 * (attempt + 1) if e.code in (429, 503) else 10)
        except Exception:
            errors[0] += 1; time.sleep(10)
        if errors[0] >= 12:
            save(); sys.exit("stopping: Archidekt keeps answering with errors (12 in a row); try again later")
    return None

def save():
    st["seen"] = sorted(seen); st["done"] = sorted(done)
    json.dump(st, open(STATE, "w"))

# ---- what we have ----
def cmd_of(path):
    m = re.search(r"\[Commander\]\n((?:\d+ .+\n)+)", open(path, encoding="utf-8").read())
    return tuple(sorted(x.split(" ", 1)[1].split(" // ")[0] for x in m.group(1).strip().split("\n"))) if m else ()
have = collections.defaultdict(list)   # commander key -> [card name sets]
used = set()
for f in glob.glob(f"{B}/decks/*.dck"):
    nm = os.path.basename(f)[:-4]; used.add(nm)
    if BRACKET == 3 and not nm.startswith(("TD-", "EDH-", "ARC-")): continue
    if BRACKET != 3 and not nm.startswith(PFX): continue
    t = open(f, encoding="utf-8").read(); main = t.split("[Main]")[1] if "[Main]" in t else ""
    have[cmd_of(f)].append({x.split(" ", 1)[1] for x in main.strip().split("\n") if re.match(r"\d+ ", x)} - {"Plains", "Island", "Swamp", "Mountain", "Forest", "Wastes"})

top = json.load(open(f"{B}/edhrec/top-commanders.json"))[:MAX_CMD]
def target(t):
    parts = [p.strip() for p in t["name"].split(" // ")]
    # "A // B" is a partner pair when both halves are their own cards; otherwise a double-faced commander (front face)
    if len(parts) == 2 and all(fx(p) and fx(p) == p for p in parts) and not BACK.get(parts[1]): return parts
    return [parts[0]]

def board(deck):
    inc = {c["name"] for c in deck.get("categories") or [] if c.get("includedInDeck")}
    cmds, main = [], collections.Counter()
    for row in deck.get("cards") or []:
        oc = (row.get("card") or {}).get("oracleCard") or {}
        name = oc.get("name"); cats = row.get("categories") or []
        if not name or oc.get("layout") == "token": continue
        q = int(row.get("quantity") or 1)
        if "Commander" in cats: cmds.append(name); continue
        if cats and (cats[0] == "Sideboard" or cats[0] not in inc): continue
        main[name] += q
    return cmds, main

def slug(name):
    w = name.split(",")[0].split(" ")
    if len(w) > 1 and w[0] in ("The", "A", "An"): w = w[:2]   # "The Ur-Dragon" -> TheUrDragon, not "The"
    else: w = w[:1]
    s = re.sub(r"[^A-Za-z0-9]", "", "".join(w)) or "X"
    return s[:20]

year_ago = time.time() - 365 * 86400
made_now = 0
for i, t in enumerate(top):
    if time.time() - t0 > MINUTES * 60: break
    cmds = target(t); key = tuple(sorted(cmds)); fkey = tuple(sorted(fx(c) or "?" for c in cmds))
    if t["name"] in done: continue
    cap = PER_TOP if i < TOP else PER_REST
    kept = have.get(fkey, []) or have.get(key, [])
    if "?" in fkey or len(kept) >= cap: done.add(t["name"]); continue
    page = st["pages"].get(t["name"], 0); res = [None]
    while len(kept) < cap and time.time() - t0 < MINUTES * 60:
        page += 1
        q = urllib.parse.urlencode({"commanderName": cmds[0], "deckFormat": 3, "orderBy": "-viewCount", "page": page, "edhBracket": BRACKET}
                                   | ({"cardName": cmds[1]} if len(cmds) > 1 else {}))
        html = get(f"https://archidekt.com/search/decks?{q}", as_json=False)
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html or "", re.S)
        try: res = json.loads(m.group(1))["props"]["pageProps"]["deckResults"]["results"] if m else []
        except Exception: res = []
        if not res or page > 15: break
        for r in res:
            if len(kept) >= cap or time.time() - t0 > MINUTES * 60: break
            did = r.get("id")
            if did is None or did in seen: continue
            seen.add(did)
            if r.get("size") not in (None, 100, 101): continue
            up = r.get("updatedAt") or ""
            try:
                if time.mktime(time.strptime(up[:19], "%Y-%m-%dT%H:%M:%S")) < year_ago: continue
            except Exception: pass
            d = get(f"https://archidekt.com/api/decks/{did}/")
            if not d or d.get("deckFormat") != 3 or d.get("private") or d.get("unlisted"): continue
            if d.get("edhBracket") not in ((None, 0, 3) if BRACKET == 3 else (BRACKET,)): continue
            dc, main = board(d)
            if sorted(dc) != sorted(cmds): continue
            if sum(main.values()) + len(dc) != 100: continue
            cc = [fx(c) for c in dc]; mm = collections.Counter()
            for n, k in main.items():
                y = fx(n)
                if y is None: mm = None; break
                mm[y] += k
            if mm is None or None in cc: continue
            if (tp.bracket3 if BRACKET == 3 else tp.bracket2)(list(mm) + cc): continue
            names = set(mm) - {"Plains", "Island", "Swamp", "Mountain", "Forest", "Wastes"}
            if any(len(names & K) > 0.85 * max(1, len(names)) for K in kept): continue
            base = f"{PFX}{slug(cmds[0])}"; n = 1
            while f"{base}-{n}" in used: n += 1
            nm = f"{base}-{n}"; used.add(nm); kept.append(names)
            lines = ["[metadata]", f"Name={nm}",
                     f"Description=Bracket {BRACKET} {' + '.join(cmds)} list from Archidekt (https://archidekt.com/decks/{did}), author bracket {d.get('edhBracket') or 'unset'}. Deck data from Archidekt (https://archidekt.com); credit to the deck's owner.",
                     "[Commander]"] + [f"1 {c}" for c in cc] + ["[Main]"] + [f"{k} {x}" for x, k in sorted(mm.items())]
            open(f"{B}/decks/{nm}.dck", "w", encoding="utf-8").write("\n".join(lines) + "\n")
            made_now += 1; st["made"] += 1
        st["pages"][t["name"]] = page
    if len(kept) >= cap or page > 15 or not res: done.add(t["name"])
    have[fkey] = kept
    if i % 10 == 0: save()
save()
left = sum(1 for t in top if t["name"] not in done)
print(f"archidekt: {made_now} lists this run, {st['made']} in all; {len(done)} commanders done, {left} left; {st['requests']} requests so far")
open(f"{B}/archidekt/left{SUF}.txt", "w").write(str(left))
