"""Archetype tags for every database deck (TD-, EDH-, ARC-) from its cards, using Forge's card scripts, plus a
'cEDH-style' flag (fast mana, few lands, a known 2-card win combo). Writes backend/combined/archetypes.json and prints
the simulated win rate per archetype (from backend/combined/cards.json). Private: run with the backend cloned.
Usage: CARDS=<path to Forge cardsfolder> python3 scripts/archetypes.py"""
import collections, glob, gzip, json, os, re, statistics as st
CF = os.environ.get("CARDS", "forge/forge-gui/res/cardsfolder")
S = {}
for f in glob.glob(f"{CF}/*/*.txt"):
    t = open(f, errors="replace").read()
    m = re.search(r"^Name:(.+)$", t, re.M)
    if m: S.setdefault(m.group(1).strip(), t.split("\nALTERNATE")[0])
FAST = {"Sol Ring", "Mana Crypt", "Mana Vault", "Chrome Mox", "Mox Diamond", "Mox Opal", "Mox Amber", "Lotus Petal", "Jeweled Lotus",
        "Dark Ritual", "Cabal Ritual", "Rite of Flame", "Pyretic Ritual", "Desperate Ritual", "Seething Song", "Simian Spirit Guide",
        "Elvish Spirit Guide", "Grim Monolith", "Ancient Tomb", "Gemstone Caverns", "Springleaf Drum", "Culling the Weak",
        "Carpet of Flowers", "Elvish Mystic", "Llanowar Elves", "Fyndhorn Elves", "Birds of Paradise", "Gaea's Cradle", "Mox Tantalite",
        "Lion's Eye Diamond", "Chrome Mox", "Paradise Mantle", "Mana Drain", "Dockside Extortionist", "Mox of Opal"}
WIN = []
for l in gzip.open("decks/combos.txt.gz", "rt"):
    x = l.rstrip("\n").split("\t")
    if len(x) > 7 and x[-1] == "win":
        cards = [c.split("@")[0] for c in x[3].split(";")]
        if len(cards) == 2: WIN.append(frozenset(cards))
def feats(cards):
    f = collections.Counter()
    for n, k in cards.items():
        t = S.get(n, ""); ty = (re.search(r"^Types:(.+)$", t, re.M) or [None, ""])[1]
        if "Land" in ty: f["land"] += k; continue
        f["spells"] += k
        if "Instant" in ty or "Sorcery" in ty: f["instsorc"] += k
        if "Equipment" in ty or ("Aura" in ty and "Enchant creature" in t): f["voltron"] += k
        if "Creature" in ty: f["creature"] += k
        if n in FAST: f["fast"] += k
        if re.search(r"ReduceCost.*ValidCard\$ (Instant|Card\.Instant|Instant,Sorcery)", t) or "K:Storm" in t or re.search(r"Mode\$ SpellCast.*ValidCard\$ Instant", t): f["spellpay"] += k
        if "TokenScript" in t: f["tokens"] += k
        if re.search(r"Cost\$[^|]*Sac<1/(Creature|Permanent|Artifact\.Creature)", t) or re.search(r"Mode\$ ChangesZone[^\n]*Origin\$ Battlefield[^\n]*Destination\$ Graveyard[^\n]*ValidCard\$ Creature", t): f["aristo"] += k
        if re.search(r"ValidCard\$ Land[^\n]*Destination\$ Battlefield|Destination\$ Battlefield[^\n]*ValidCard\$ Land", t) or "AdjustLandPlays" in t: f["lands_m"] += k
        if re.search(r"Origin\$ Graveyard[^\n]*Destination\$ Battlefield", t): f["reanimate"] += k
        if re.search(r"\| CounterType\$ P1P1|PutCounter[^\n]*P1P1", t): f["counters"] += k
    names = set(cards)
    f["combo"] = sum(1 for c in WIN if c <= names)
    return f
def tag(f):
    sp = max(1, f["spells"]); tags = []
    if f["instsorc"] >= 30: tags.append("spellslinger")
    if f["voltron"] >= 10: tags.append("voltron")
    if f["aristo"] >= 8: tags.append("aristocrats")
    if f["tokens"] >= 15: tags.append("tokens")
    if f["lands_m"] >= 8: tags.append("lands")
    if f["reanimate"] >= 6: tags.append("reanimator")
    if f["counters"] >= 12: tags.append("counters")
    if f["combo"] >= 1: tags.append("combo")
    if not tags: tags.append("creatures" if f["creature"] >= 25 else "midrange")
    cedh = (f["land"] <= 30 and f["fast"] >= 4) or (f["land"] <= 28 and f["combo"] >= 1) or f["fast"] >= 8
    if f["land"] >= 50: tags = ["land-heavy gimmick"]   # Demonlord Belzenlok with 71 lands and the like
    return tags, cedh
B = "backend"
D = json.load(open(f"{B}/combined/cards.json"))["decks"]
out = {}
for p in sorted(glob.glob(f"{B}/decks/*.dck")):
    nm = os.path.basename(p)[:-4]
    if not nm.startswith(("TD-", "EDH-", "ARC-")): continue
    cards = collections.Counter()
    for l in open(p):
        m = re.match(r"(\d+) (.+?)(?:\|.*)?$", l.strip())
        if m: cards[m.group(2)] += int(m.group(1))
    f = feats(cards); tags, cedh = tag(f)
    out[nm] = {"tags": tags, "cedh": cedh, "lands": f["land"], "fast": f["fast"], "combos": f["combo"], "instsorc": f["instsorc"]}
json.dump(out, open(f"{B}/combined/archetypes.json", "w"), indent=0)
def row(label, names):
    w = [D[n]["win"] for n in names if n in D and D[n].get("n_eff", 0) > 300]
    if w: print(f"| {label} | {len(names)} | {len(w)} | {st.mean(w):.1f} | {st.median(w):.1f} |")
print("| Group | Decks | With games | Mean sim win % | Median |\n|---|---|---|---|---|")
row("all", list(out))
for src in ("TD-", "EDH-", "ARC-"): row(f"source {src}", [n for n in out if n.startswith(src)])
row("cEDH-style", [n for n, v in out.items() if v["cedh"]]); row("not cEDH-style", [n for n, v in out.items() if not v["cedh"]])
for t in sorted({t for v in out.values() for t in v["tags"]}):
    row(t, [n for n, v in out.items() if t in v["tags"] and not v["cedh"]])
print("\ncEDH-style by source:", collections.Counter(n.split("-")[0] for n, v in out.items() if v["cedh"]))
