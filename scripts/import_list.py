"""Check and file a decklist pasted by hand (EDHREC deck page, Moxfield or Archidekt text export) for the priors database.
    python3 scripts/import_list.py <pasted.txt> "<Commander name>" <name, e.g. EDH-Edgar-1> [source id/url]
Accepts "1 Sol Ring", "1x Sol Ring", "1 Sol Ring (CMM) 400 *F*", section headers (Commander / Deck / Mainboard / Sideboard /
Maybeboard; side and maybe boards are dropped). Checks: every card in Forge, exactly 100 cards with the commander,
bracket 3 rules (Game Changers, mass land denial, chained extra turns, early two-card combos). Writes the .dck into
backend/decks/ (private) when it passes, else prints why not."""
import json, os, re, sys
sys.argv, (src, cmdr, name, *rest) = sys.argv[:1], sys.argv[1:]
sys.path.insert(0, "scripts")
import topdeck_probe as tp   # bracket 3 rules (no network use on import)
forge = set()
for l in open("docs/forge-cards.txt", encoding="utf-8"):
    if l.startswith("#"): continue
    forge.add(l.split("\t")[0].strip())
SPLIT = json.load(open("decks/split-names.json")) if os.path.exists("decks/split-names.json") else {}   # face -> "A // B"
def fix(n):
    n = n.strip().replace("’", "'")
    if n in forge: return SPLIT.get(n, n)
    f = n.split(" // ")[0].split(" / ")[0].strip()
    return SPLIT.get(f, f) if f in forge else None   # Forge names split cards and Rooms by both halves
CMDRS = [c.strip() for c in cmdr.split(" + ")]   # partners: "A + B"
sec, cards, cmd_seen, bad = "deck", {}, [], []
for raw in open(src, encoding="utf-8"):
    l = raw.strip()
    if not l or l.startswith("//"): continue
    h = l.rstrip(":").lower()
    if h in ("commander", "commanders"): sec = "cmd"; continue
    if h in ("deck", "main", "mainboard", "main deck", "creatures", "lands", "instants", "sorceries", "artifacts", "enchantments",
             "planeswalkers", "battles", "other") or re.match(r"^[a-z ]+ \(\d+\)$", h): sec = "deck" if sec != "skip" or h in ("deck", "main", "mainboard") else sec; continue
    if h in ("sideboard", "maybeboard", "considering", "tokens"): sec = "skip"; continue
    m = re.match(r"^(\d+)\s*x?\s+(.+?)(\s+\([A-Za-z0-9]{2,6}\)(\s+\S+)?)?(\s+\*[A-Z]\*)*\s*$", l)
    if not m or sec == "skip": continue
    q, n = int(m.group(1)), m.group(2)
    f = fix(n)
    if not f: bad.append(n); continue
    if sec == "cmd" or f in CMDRS: cmd_seen.append(f); continue
    cards[f] = cards.get(f, 0) + q
cs0 = [fix(c) for c in CMDRS]; c0 = cs0[0]
problems = []
if not all(cs0): problems.append(f"commander {cmdr!r} not in Forge")
if bad: problems.append(f"not in Forge: {bad[:10]}")
tot = sum(cards.values()) + len(CMDRS)
if tot != 100: problems.append(f"{tot} cards with the commander, not 100")
if len(cards) < 55: problems.append(f"only {len(cards)} different cards (placeholder list?)")
br = tp.bracket3(list(cards) + [c for c in cs0 if c])
if br: problems.append(f"not bracket 3: {br}")
if problems:
    print(f"{name}: REJECTED -> " + "; ".join(problems)); sys.exit(1)
out = "backend/decks" if os.path.isdir("backend/.git") else "decks/private"; os.makedirs(out, exist_ok=True)
srcid = rest[0] if rest else ""
open(f"{out}/{name}.dck", "w").write("\n".join(["[metadata]", f"Name={name}",
    f"Description=Bracket 3 {' + '.join(cs0)} list copied by hand{(' from ' + srcid) if srcid else ''}.", "[Commander]"] + [f"1 {c}" for c in cs0] + ["[Main]"]
    + [f"{q} {n}" for n, q in sorted(cards.items())]) + "\n")
print(f"{name}: OK, {tot} cards, {sum(1 for c in cards if c in tp.gc)} Game Changers -> {out}/{name}.dck")
