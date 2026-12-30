#!/usr/bin/env python3
"""Add In Deck values to a finished ranking's results file from its game records (Dec 30, 2026).
Usage: indeck_backfill.py results/NAME.md GAMES.json.gz [...]   (records of that ranking, from the backend)"""
import gzip, json, re, sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import indeck
md, gz = sys.argv[1], sys.argv[2:]
txt = open(md).read(); m = re.search(r'<!-- data (.*) -->', txt)
data = json.loads(m.group(1)); cards = data['audit']['cards']
names, games = None, []
for f in gz:
    d = json.load(gzip.open(f, 'rt'))
    if names is None: names = d['cards']
    elif d['cards'] != names: sys.exit("different card tables; pass one ranking's file")
    games += d['games']
def forge_lands(ns, root='/tmp/prodwt/forge-gui/res/cardsfolder'):
    # lands by Forge's card scripts (the workspace can't reach Scryfall); None if the scripts aren't there
    import glob as g_, os as o_
    if not o_.path.isdir(root): return None
    out = set()
    for n in ns:
        fn = re.sub(r"[^a-z0-9 ]", "", n.lower().split(' // ')[0]).replace(' ', '_')
        f = g_.glob(f'{root}/{fn[:1]}/{fn}.txt')
        if f and re.search(r'^Types:.*\bLand\b', open(f[0]).read(), re.M): out.add(n)
    return out
indeck.attach_games(cards, games, names, forge_lands(names), data['audit']); n = sum(1 for c in cards if 'reach' in c)
open(md, 'w').write(txt[:m.start(1)] + json.dumps(data) + txt[m.end(1):])
print(f"{md}: one more land {data['audit'].get('lands_reach')}; reach In Deck for {n} of {len(cards)} cards ({len(games)} games)")
