"""Priors-database decks from TopDeck.gg: for each commander named on the command line, the most typical bracket 3
list registered at a public event in the last year (the list whose cards appear most often across that commander's
other bracket 3 lists). Writes decks/ref/DB-<first name>.dck, credited to TopDeck.gg; no player names are kept.
Needs TOPDECK_KEY. Usage: topdeck_decks.py "Commander A" "Commander B" ...   Data provided by TopDeck.gg."""
import collections, json, os, re, sys, time
sys.argv, wanted = sys.argv[:1], sys.argv[1:]
REPORT = wanted == ["MISSING"]   # report the card names Forge lacks for commanders the pull skipped; writes nothing
WIDE = wanted == ["WIDE"]   # 2026-12-10: DAYS=1095; up to 3 lists for every commander, new commanders included, existing files kept
EXTRA = wanted == ["EXTRA"] or WIDE   # up to 2 more lists per commander next to each TD-<x> (2026-12-10): TD-<x>-b, TD-<x>-c
ALL = wanted == ["ALL"] or REPORT or EXTRA   # one-time pull: every commander with bracket 3 lists, written privately to backend/decks/TD-*.dck
os.environ.setdefault("DAYS", "365")
import topdeck_probe as tp   # API access, list parsing and the bracket 3 check (its report only runs as a script)

def counts(row):
    obj = row.get("deckObj") or {}
    out = {}
    for sec in ("Commanders", "Mainboard"):
        for name, v in (obj.get(sec) or {}).items():
            n = v.get("count", 1) if isinstance(v, dict) else (v if isinstance(v, int) else 1)
            out.setdefault(sec, {})[name] = int(n or 1)
    return out.get("Commanders", {}), out.get("Mainboard", {})

lists = collections.defaultdict(list)   # commander key -> [(event, commanders, mainboard)]
now = int(time.time())
for k in range(0, int(os.environ["DAYS"]), 30):
    end = now - k * 86400
    for t in tp.post({"game": "Magic: The Gathering", "format": "EDH", "start": end - 30 * 86400, "end": end, "columns": ["decklist"]}) or []:
        for row in t.get("standings") or []:
            c, m = counts(row)
            if not c: continue
            key = " + ".join(sorted(c))
            if (not ALL and key not in wanted) or tp.bracket3(list(m) + list(c)): continue
            if sum(m.values()) + sum(c.values()) != 100: continue
            if len(m) < 55: continue   # placeholder lists (e.g. "99 Forest", 2026-12-08) would score as the most typical
            lists[key].append((t.get("TID"), c, m))
    time.sleep(13)

if EXTRA:
    # the synthetic lists did not look like real decks (they shared 10-16% of a real list's cards, where two real lists of
    # one commander share 41%): more real lists instead. For each commander with a TD- list, the next most typical lists
    # that every card of which Forge has and that are not near copies (at most 85% of the 99 shared) of one already kept.
    forge = {l.split("\t")[0].strip() for l in open("docs/forge-cards.txt", encoding="utf-8") if not l.startswith("#")}
    SPLIT = json.load(open("decks/split-names.json"))
    BACK = json.load(open("decks/backface-names.json")) if os.path.exists("decks/backface-names.json") else {}
    def fx(n):
        n = re.sub(r"_+", "_____", n.replace("\u2019", "'"))
        f = n.split(" // ")[0].strip(); f = BACK.get(f, f)
        return SPLIT.get(f, f) if f in forge else None
    import glob
    have = {}   # TopDeck commander key -> [deck base name, [card sets already kept], free suffixes]
    used = set()
    for f in sorted(glob.glob("backend/decks/TD-*.dck")):
        nm = os.path.basename(f)[:-4]; used.add(nm)
        t = open(f).read(); m = re.search(r"Description=Bracket 3 (.+?) list from a public TopDeck", t)
        if not m: continue
        main = t.split("[Main]")[1] if "[Main]" in t else ""
        cards = {x.split(" ", 1)[1] for x in main.strip().split("\n") if re.match(r"\d+ ", x)}
        base = re.sub(r"-[bc]$", "", nm)
        h = have.setdefault(m.group(1), [base, [], ["", "-b", "-c"]])
        h[1].append(cards); sfx = nm[len(base):]
        if sfx in h[2]: h[2].remove(sfx)
    made = new_cmd = 0
    for key, L in lists.items():
        if key not in have:
            if not WIDE: continue
            short = re.sub(r"[^A-Za-z0-9]", "", key.split(",")[0].split(" ")[0]) or "X"
            base, k2 = f"TD-{short}", 2
            while base in used or f"{base}-b" in used: base = f"TD-{short}{k2}"; k2 += 1
            used.add(base); have[key] = [base, [], ["", "-b", "-c"]]; new_cmd += 1
        elif len(L) < 2: continue
        base, kept, free = have[key]
        freq = collections.Counter(n for _, _, m in L for n in m)
        k = 0
        for tid, c, m in sorted(L, key=lambda x: -sum(freq[n] for n in x[2]) / max(1, len(x[2]))):
            if not free: break
            cc = {fx(x): n for x, n in c.items()}; mm = {}
            for x, n in m.items():
                y = fx(x); mm[y] = mm.get(y, 0) + n
            if None in cc or None in mm: continue
            names = {x for x in mm if x not in ("Plains", "Island", "Swamp", "Mountain", "Forest", "Wastes")}
            if any(len(names & K) > 0.85 * max(1, len(names)) for K in kept): continue
            kept.append(names); sfx = free.pop(0); name = f"{base}{sfx}"; k += 1
            lines = ["[metadata]", f"Name={name}",
                     f"Description=Bracket 3 {key} list from a public TopDeck.gg event ({tid}); {'the most typical' if not sfx else 'a further distinct list'} of {len(L)} such lists (events of the last {int(os.environ['DAYS']) // 365} years). Data provided by TopDeck.gg (https://topdeck.gg).",
                     "[Commander]"] + [f"{n} {x}" for x, n in cc.items()] + ["[Main]"] + [f"{n} {x}" for x, n in sorted(mm.items())]
            open(f"backend/decks/{name}.dck", "w").write("\n".join(lines) + "\n"); made += 1
    json.dump({k: len(v) for k, v in lists.items()}, open("backend/topdeck-counts.json", "w"), indent=0)
    print(f"extra pull: {made} more lists, {new_cmd} new commanders; {len(have)} commanders now"); sys.exit(0)
if ALL:
    # Forge names: split cards and Rooms, modal and adventure cards by both halves; lists with cards Forge lacks are skipped
    forge = {l.split("\t")[0].strip() for l in open("docs/forge-cards.txt", encoding="utf-8") if not l.startswith("#")}
    SPLIT = json.load(open("decks/split-names.json"))
    BACK = json.load(open("decks/backface-names.json")) if os.path.exists("decks/backface-names.json") else {}
    def fx(n):
        n = re.sub(r"_+", "_____", n.replace("\u2019", "'"))   # Un-cards: TopDeck's blanks vary in length, Forge uses 5
        f = n.split(" // ")[0].strip(); f = BACK.get(f, f)   # a back face listed alone -> the card's front face
        return SPLIT.get(f, f) if f in forge else None
    out = "backend/decks" if os.path.isdir("backend/.git") else "decks/private"; os.makedirs(out, exist_ok=True)
    used, made, skipped = set(), 0, 0
    for key, L in sorted(lists.items(), key=lambda kv: -len(kv[1])):
        freq = collections.Counter(n for _, _, m in L for n in m); sub = None
        for tid, c, m in sorted(L, key=lambda x: -sum(freq[n] for n in x[2]) / max(1, len(x[2]))):
            cc = {fx(x): n for x, n in c.items()}; mm = {}
            for x, n in m.items():
                y = fx(x); mm[y] = mm.get(y, 0) + n
            if None not in cc and None not in mm: break
        else:
            # only the 99 has a card Forge lacks (at most two): play the most typical such list with those cards as a basic land
            sub = None
            for tid, c, m in sorted(L, key=lambda x: -sum(freq[n] for n in x[2]) / max(1, len(x[2]))):
                cc = {fx(x): n for x, n in c.items()}
                miss = [x for x in m if fx(x) is None]
                if None in cc or len(miss) > 2: continue
                basics = [x for x in m if x in ("Plains", "Island", "Swamp", "Mountain", "Forest", "Wastes")]
                land = max(basics, key=lambda x: m[x]) if basics else "Wastes"
                mm = {}
                for x, n in m.items():
                    y = fx(x) or land; mm[y] = mm.get(y, 0) + n
                sub = (miss, land); break
            if sub is None:
                skipped += 1
                bad = collections.Counter(x for _, c, m in L for x in list(c) + list(m) if fx(x) is None)
                print(f"{key}: every list has a card Forge lacks: " + "; ".join(f"{x!r} x{n}" for x, n in bad.most_common(6))); continue
            print(f"{key}: {', '.join(sub[0])} (not in Forge) played as {sub[1]}")
        if REPORT: continue
        short = re.sub(r"[^A-Za-z0-9]", "", key.split(",")[0].split(" ")[0]) or "X"
        name = f"TD-{short}"; k = 2
        while name in used: name = f"TD-{short}{k}"; k += 1
        used.add(name)
        lines = ["[metadata]", f"Name={name}",
                 f"Description=Bracket 3 {key} list from a public TopDeck.gg event ({tid}); the most typical of {len(L)} such lists."
                 + (f" {', '.join(sub[0])} (not in Forge) played as {sub[1]}." if sub else "") + " Data provided by TopDeck.gg (https://topdeck.gg).",
                 "[Commander]"] + [f"{n} {x}" for x, n in cc.items()] + ["[Main]"] + [f"{n} {x}" for x, n in sorted(mm.items())]
        if REPORT: continue
        open(f"{out}/{name}.dck", "w").write("\n".join(lines) + "\n"); made += 1
    if REPORT: print(f"report only: {skipped} commanders skipped"); sys.exit(0)
    json.dump({k: len(v) for k, v in lists.items()}, open(f"{out}/../topdeck-counts.json" if out.startswith("backend") else "topdeck-counts.json", "w"), indent=0)
    print(f"one-time pull: {made} commanders written to {out}, {skipped} skipped (cards Forge lacks)"); sys.exit(0)
os.makedirs("decks/ref", exist_ok=True)
for key in wanted:
    L = lists.get(key, [])
    if not L:
        print(f"{key}: no bracket 3 lists found"); continue
    freq = collections.Counter(n for _, _, m in L for n in m)
    tid, c, m = max(L, key=lambda x: sum(freq[n] for n in x[2]) / max(1, len(x[2])))
    short = re.sub(r"[^A-Za-z0-9]", "", key.split(",")[0].split(" ")[0])
    name = f"DB-{short}"
    lines = ["[metadata]", f"Name={name}",
             f"Description=Bracket 3 {key} list from a public TopDeck.gg event ({tid}); the most typical of {len(L)} such lists. Data provided by TopDeck.gg (https://topdeck.gg).",
             "[Commander]"] + [f"{n} {x}" for x, n in c.items()] + ["[Main]"] + [f"{n} {x}" for x, n in sorted(m.items())]
    open(f"decks/ref/{name}.dck", "w").write("\n".join(lines) + "\n")
    print(f"{name}: {key}, typical of {len(L)} bracket 3 lists, {sum(m.values()) + sum(c.values())} cards")
