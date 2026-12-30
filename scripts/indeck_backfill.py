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
vals = indeck.compute(games, names); n = 0
for c in cards:
    v = vals.get(c['card'])
    if v: c['indeck'] = v['indeck']; c['indeck_ci'] = v['indeck_ci']; n += 1
open(md, 'w').write(txt[:m.start(1)] + json.dumps(data) + txt[m.end(1):])
print(f"{md}: In Deck for {n} of {len(cards)} cards ({len(games)} games)")
