"""Staple gauntlet decks for the AI audit: every card of decks/staples.json lands in exactly one five-colour deck
(commander Kenrith, the Returned King), so a bench run with usage and decision logs sees each staple in play.
Nonland staples are dealt round-robin by popularity, so each deck gets a mix; staple lands likewise; basics fill to 99.
Not real decks: win rates mean nothing here, only how the AI uses each card.
Usage: gauntlet_decks.py <out dir> [nonland per deck]"""
import json, math, os, sys

out = sys.argv[1]; per = int(sys.argv[2]) if len(sys.argv) > 2 else 62
COMMANDER = "Kenrith, the Returned King"
BASICS = ["Plains", "Island", "Swamp", "Mountain", "Forest"]
staples = [s for s in json.load(open('decks/staples.json')) if s['name'] != COMMANDER
           and not any(s['type'].startswith(f"Basic Land") for _ in [0])]

def deckname(s):
    return s['name'] if s['layout'] == 'split' else s['name'].split(' // ')[0]

nonland = [s for s in staples if not s['land']]
lands = [s for s in staples if s['land']]
n = math.ceil(len(nonland) / per)
decks = [{'spells': [], 'lands': []} for _ in range(n)]
for i, s in enumerate(nonland): decks[i % n]['spells'].append(deckname(s))
for i, s in enumerate(lands): decks[i % n]['lands'].append(deckname(s))
os.makedirs(out, exist_ok=True)
for k, d in enumerate(decks, 1):
    name = f"Gauntlet{k:02d}"
    cards = d['spells'] + d['lands']
    fill = 99 - len(cards)
    basics = [BASICS[i % 5] for i in range(max(fill, 0))]
    lines = ["[metadata]", f"Name={name}", "[Commander]", f"1 {COMMANDER}", "[Main]"]
    lines += [f"1 {c}" for c in cards[:99]]
    for b in BASICS:
        if basics.count(b): lines.append(f"{basics.count(b)} {b}")
    open(f"{out}/{name}.dck", 'w').write("\n".join(lines) + "\n")
print(f"{n} decks: {len(nonland)} nonland staples (~{per} each), {len(lands)} staple lands, basics to 99")
