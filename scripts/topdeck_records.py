"""Real event records for the database's TopDeck lists (Dec 13, 2026): how the decks did at the events they came from, to
compare with how the pilot does with them (by archetype: is a low simulated win rate the deck or the pilot?).
Pulls the same public EDH events as scripts/topdeck_decks.py (last DAYS days) with each entry's wins, losses and draws, and
writes backend/topdeck-records.json:
  commanders: {commander key: [entries, wins, losses, draws]} over every bracket 3 entry (as topdeck_decks.py picks them)
  decks:      {TD- deck name: [wins, losses, draws]} for the entry whose list is the deck (same event, same 99)
No player names or lists are kept or printed (the run log is public). Needs TOPDECK_KEY. Data provided by TopDeck.gg."""
import collections, glob, json, os, re, sys, time
os.environ.setdefault("DAYS", "1095")
import topdeck_probe as tp

def counts(row):
    obj = row.get("deckObj") or {}
    out = {}
    for sec in ("Commanders", "Mainboard"):
        for name, v in (obj.get(sec) or {}).items():
            n = v.get("count", 1) if isinstance(v, dict) else (v if isinstance(v, int) else 1)
            out.setdefault(sec, {})[name] = int(n or 1)
    return out.get("Commanders", {}), out.get("Mainboard", {})

def norm(n):
    return n.replace("’", "'").split(" // ")[0].strip().lower()

def fp(names):   # a list's fingerprint: its nonbasic card names (front faces), as a sorted tuple
    basics = {"plains", "island", "swamp", "mountain", "forest", "wastes"}
    return tuple(sorted({norm(n) for n in names} - basics))

# our TopDeck decks: event id and fingerprint
want = {}
for f in glob.glob("backend/decks/TD-*.dck"):
    t = open(f).read(); m = re.search(r"public TopDeck\.gg event \(([^)]+)\)", t)
    if not m or "[Main]" not in t: continue
    main = [x.split(" ", 1)[1] for x in t.split("[Main]")[1].strip().split("\n") if re.match(r"\d+ ", x)]
    want[(m.group(1), fp(main))] = os.path.basename(f)[:-4]
print(f"{len(want)} TopDeck decks to find")

def rec(row):
    w, l, d = (row.get(k) for k in ("wins", "losses", "draws"))
    if w is None and isinstance(row.get("record"), str):   # "3-1-1" style, if that is what the API returns
        p = [int(x) for x in re.findall(r"\d+", row["record"])] + [0, 0, 0]
        w, l, d = p[:3]
    return [int(w or 0), int(l or 0), int(d or 0)] if w is not None or l is not None else None

cmd = collections.defaultdict(lambda: [0, 0, 0, 0]); decks = {}; rows = norec = 0; keys = collections.Counter()
now = int(time.time())
for k in range(0, int(os.environ["DAYS"]), 30):
    end = now - k * 86400
    for t in tp.post({"game": "Magic: The Gathering", "format": "EDH", "start": end - 30 * 86400, "end": end,
                      "columns": ["decklist", "wins", "losses", "draws"]}) or []:
        for row in t.get("standings") or []:
            keys.update(row.keys())
            c, m = counts(row)
            if not c or tp.bracket3(list(m) + list(c)): continue
            if sum(m.values()) + sum(c.values()) != 100 or len(m) < 55: continue
            r = rec(row); rows += 1
            if r is None: norec += 1; continue
            e = cmd[" + ".join(sorted(c))]; e[0] += 1; e[1] += r[0]; e[2] += r[1]; e[3] += r[2]
            name = want.get((t.get("TID"), fp(m)))
            if name: decks[name] = r
    time.sleep(13)
print(f"bracket 3 entries: {rows:,} ({norec:,} without a record); fields seen: {', '.join(k for k, _ in keys.most_common(25))}")
print(f"commanders: {len(cmd):,}; our decks matched to their entry: {len(decks):,} of {len(want):,}")
if rows and norec < rows:
    json.dump({"days": int(os.environ["DAYS"]), "made": time.strftime("%Y-%m-%d"), "commanders": cmd, "decks": decks},
              open("backend/topdeck-records.json", "w"), indent=0)
    W = sum(v[1] for v in cmd.values()); G = sum(v[1] + v[2] + v[3] for v in cmd.values())
    print(f"overall: {W:,} wins in {G:,} games ({100 * W / max(1, G):.1f}%)")
else:
    print("no records in the response: nothing written (see the fields above)"); sys.exit(1)
