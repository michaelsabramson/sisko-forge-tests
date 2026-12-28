#!/usr/bin/env python3
"""Mulligan shadow scores (MPMULL3, Dec 27, 2026): how well does each hand score predict a win?
Usage: mull3_analyze.py DIR...  (experiment artifacts: game logs with MPMULL3 and G lines)
Per tracked player and game: its first hand (decision 0) and its kept hand (its last MPMULL3 line before the game's
result). Scores are ranked within each deck (decks have different scales), split into thirds, and pooled."""
import glob, os, re, sys, math, statistics as st
from collections import defaultdict
hands = []   # (deck, kind, scores dict, won)
for d in sys.argv[1:]:
    for f in glob.glob(os.path.join(d, '**', '*.log'), recursive=True):
        cur = {}
        for line in open(f, errors='replace'):
            if line.startswith('MPMULL3\t'):
                p = line.rstrip('\n').split('\t'); kv = dict(x.split('=', 1) for x in p[2:])
                sc = {k: float(kv[k]) for k in ('old', 'mine', 'dmg', 'mv')}
                sc['mine+dmg'] = sc['mine'] + sc['dmg']
                e = cur.setdefault(p[1], {})
                if kv['decision'] == '0': e['first'] = sc
                e['kept'] = sc; e['n'] = int(kv['decision']) + 1
            m = re.match(r'G\d+ winner=(\S+)', line)
            if m:
                for name, e in cur.items():
                    won = m.group(1) == name
                    for kind in ('first', 'kept'):
                        if kind in e: hands.append((name, kind, e[kind], won, e['n']))
                cur = {}
print(f"hands: {sum(1 for h in hands if h[1]=='kept')} games, {len({h[0] for h in hands})} decks, "
      f"win {100*st.mean(h[3] for h in hands if h[1]=='kept'):.1f}%, mulliganed at least once {100*st.mean(h[4]>1 for h in hands if h[1]=='kept'):.0f}%")
for kind in ('kept', 'first'):
    print(f"\n== {kind} hands: win % by thirds of each score (ranked within deck), and the within-deck correlation with winning")
    for key in ('old', 'mine', 'dmg', 'mine+dmg', 'mv'):
        bins = [[], [], []]; zs = []
        by = defaultdict(list)
        for h in hands:
            if h[1] == kind: by[h[0]].append((h[2][key], h[3]))
        for deck, xs in by.items():
            if len(xs) < 6: continue
            order = sorted(range(len(xs)), key=lambda i: xs[i][0])
            for r, i in enumerate(order): bins[min(2, 3 * r // len(xs))].append(xs[i][1])
            vals = [x for x, _ in xs]; sd = st.pstdev(vals)
            if sd > 0:
                mu = st.mean(vals); zs += [((x - mu) / sd, w) for x, w in xs]
        n = len(zs)
        if n < 10: print(f"{key:9s} too few"); continue
        mw = st.mean(w for _, w in zs); sw = math.sqrt(mw * (1 - mw))
        r = sum(z * (w - mw) for z, w in zs) / n / sw if sw else 0
        lo, mid, hi = (100 * st.mean(b) if b else float('nan') for b in bins)
        print(f"{key:9s} bottom {lo:5.1f}%  middle {mid:5.1f}%  top {hi:5.1f}%  (top-bottom {hi-lo:+5.1f}, +/- {196*math.sqrt(st.mean(bins[0])*(1-st.mean(bins[0]))/len(bins[0])+st.mean(bins[2])*(1-st.mean(bins[2]))/len(bins[2])):.1f})  r={r:+.3f}  n={n}")
