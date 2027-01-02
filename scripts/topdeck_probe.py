"""How much Commander decklist data TopDeck.gg's API offers (formats "EDH" and "Casual EDH"), in aggregate only.
Prints counts, decklist coverage, commander popularity and a Game Changer based bracket estimate. No decklists or
player names are printed or saved (the run log is public). Needs TOPDECK_KEY. Data provided by TopDeck.gg."""
import collections, json, os, re, sys, time, urllib.request

KEY = os.environ.get("TOPDECK_KEY", "").strip()
DAYS = int(os.environ.get("DAYS", "365"))
ST = json.load(open("decks/staples.json"))
gc = {s["name"].split(" // ")[0] for s in ST if s.get("gc")}
if os.path.exists("decks/gamechangers.txt"):   # the full list (scripts: .github/workflows/gamechangers.yml)
    gc |= {l.strip().split(" // ")[0] for l in open("decks/gamechangers.txt") if l.strip()}
MV = {s["name"].split(" // ")[0]: s.get("cmc", 0) for s in ST}
# every card's mana value (decks/mv.json, from Forge's card scripts): the staples list only knows ~1,500 cards, and a combo
# piece with no known mana value was treated as costing 9, so most two-card combos were never flagged (fixed 2026-12-08)
if os.path.exists("decks/mv.json"):
    MV.update({k.split(" // ")[0]: v for k, v in json.load(open("decks/mv.json")).items() if k.split(" // ")[0] not in MV})
# bracket 3 limits besides Game Changers (Wizards' bracket rules): no mass land denial, no chained extra turns, no early
# two-card infinite combos. Mass land denial per Wizards' list (approximate); extra-turn cards (chaining = 2 or more).
MLD = {"Armageddon", "Ravages of War", "Catastrophe", "Decree of Annihilation", "Jokulhaups", "Obliterate", "Ruination",
       "Sunder", "Wildfire", "Winter Orb", "Static Orb", "Back to Basics", "Blood Moon", "Magus of the Moon", "Epicenter",
       "Boom", "Destructive Force", "Global Ruin", "Impending Disaster", "Keldon Firebombers", "Numot, the Devastator",
       "Rising Waters", "Hokori, Dust Drinker", "Contamination", "Infernal Darkness", "Death Cloud", "Tectonic Break",
       "Cataclysm", "Ravages", "Thoughts of Ruin", "Apocalypse", "Devastation", "Myojin of Infinite Rage", "Burning of Xinye",
       "Sway of the Stars", "Acid Rain", "Flashfires", "Tsunami", "Boil", "Choke", "Stasis", "Rising Waters", "Mana Vortex",
       "Hall of Gemstone", "Opposition", "Tangle Wire", "Armageddon Clock"}
TURNS = {"Time Warp", "Temporal Manipulation", "Capture of Jingzhou", "Walk the Aeons", "Temporal Mastery", "Nexus of Fate",
         "Time Stretch", "Expropriate", "Karn's Temporal Sundering", "Alrund's Epiphany", "Medomai the Ageless",
         "Part the Waterveil", "Temporal Trespass", "Beacon of Tomorrows", "Final Fortune", "Last Chance", "Warrior's Oath",
         "Savor the Moment", "Time Walk", "Timestream Navigator", "Sage of Hours", "Lighthouse Chronologist",
         "Magistrate's Scepter", "Notorious Throng", "Seedtime", "Teferi, Master of Time", "Ral Zarek", "Emrakul, the Promised End",
         "Plea for Power", "Stitch in Time", "Temporal Extortion", "Time Vault", "Chance for Glory", "Twister of Fate",
         "Mu Yanling", "Search the City", "Gonti's Machinations", "Glorious Protector", "Lost Isle Calling", "Rise of the Eldrazi"}
import gzip
COMBO2 = []   # two-card winning (or one-opponent) combos from Commander Spellbook (decks/combos.txt.gz): (a, b)
for line in gzip.open("decks/combos.txt.gz", "rt"):
    f = line.rstrip("\n").split("\t")
    # "win": wins the game; "one": knocks out one opponent each time (Painter's Servant + Grindstone). Both count as
    # two-card combos for bracket 3 (decided 2026-12-08).
    if len(f) < 4 or not (f[-1].startswith("win") or f[-1].startswith("one")): continue
    pieces = [x.split("@")[0] for x in f[3].split(";") if x]
    if len(pieces) == 2: COMBO2.append(tuple(pieces))
by_piece = collections.defaultdict(list)
for a, b in COMBO2: by_piece[a].append(b)

# combo pieces that need several turns of setup before they work (quest counters and the like): a pair with one of these
# can't go off early whatever it costs, so the cheap-pair rule skips it (bracket 3 allows two-card combos after turn 6)
SLOW = {"Bloodchief Ascension"}
# pairs whose loop needs much more mana than the two cards cost (here: equip + a creature that connects + {3}{R}{R} per
# combat), so they come online around turn 6 or later
SLOW_PAIRS = {frozenset({"Sword of Feast and Famine", "Aggravated Assault"})}

def bracket3(cards):
    """None if the deck fits bracket 3, else the first rule it breaks."""
    cs = set(cards)
    if sum(1 for c in cs if c in gc) > 3: return "4+ Game Changers"
    if cs & MLD: return "mass land denial"
    if len(cs & TURNS) >= 2: return "chained extra turns"
    for a in cs:
        for b in by_piece.get(a, ()):
            if b in cs and MV.get(a, 9) + MV.get(b, 9) <= 6 and not ({a, b} & SLOW) and frozenset({a, b}) not in SLOW_PAIRS:   # cheap enough to assemble early
                return "early two-card combo"
    return None

def bracket2(cards):
    """None if the deck fits bracket 2 (Jan 2, 2027), else the first rule it breaks: no Game Changers, no mass land
    denial, no chained extra turns, no two-card winning combo at any cost or speed."""
    cs = set(cards)
    if any(c in gc for c in cs): return "Game Changer"
    if cs & MLD: return "mass land denial"
    if len(cs & TURNS) >= 2: return "chained extra turns"
    for a in cs:
        for b in by_piece.get(a, ()):
            if b in cs: return "two-card combo"
    return None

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
        except (ValueError, OSError) as e:   # a response cut off mid-way (big months): try again
            print(f"retrying after: {str(e)[:80]}"); time.sleep(20); continue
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
for fmt in (("Casual EDH", "EDH") if __name__ == "__main__" else ()):
    tours = players = lists = structured = links = 0
    sizes = collections.Counter(); cmdrs = collections.Counter(); gcs = collections.Counter()
    why = collections.Counter(); b3 = collections.Counter(); b3events = collections.defaultdict(set)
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
                key = " + ".join(sorted(c)) or "?"
                cmdrs[key] += 1
                gcs[min(sum(1 for x in m + c if x in gc), 4)] += 1
                w = bracket3(m + c); why[w or "fits bracket 3"] += 1
                if not w: b3[key] += 1; b3events[key].add(t.get("TID"))
    print(f"\n=== {fmt}, last {DAYS} days ===")
    print(f"tournaments {tours}, players {players}, decklists {lists} ({structured} structured), deck links only {links}")
    print("tournament sizes (players, rounded down to 8):", dict(sorted(sizes.items())))
    print("Game Changers per deck (4 = 4 or more; bracket 3 allows up to 3):", dict(sorted(gcs.items())))
    print("distinct commanders:", len(cmdrs))
    print("bracket 3 check:", dict(why.most_common()))
    print(f"bracket 3 decks: {sum(b3.values())}, distinct commanders {len(b3)}, with 20+ decks {sum(1 for v in b3.values() if v >= 20)}")
    print("most common bracket 3 commanders (decks, events):")
    for c, n in b3.most_common(50): print(f"  {n:5d} {len(b3events[c]):5d}  {c}")
