#!/usr/bin/env python3
"""Card values by starting depth (Dec 28, 2026, user): a causal estimate from the shuffle, next to "when seen".

Each ranking game records the audited deck's kept opening hand and library order at the first turn (LIB line, Run.java;
element [5] of each record in backend/games/<key>/*.json.gz). The shuffle puts every card at a random depth, so:
  - band effect  = win rate when the card started in that band - win rate when it started deep (DEEP and below: almost
    never reached, so "this card vs whatever else the deck would have drawn there");
  - card value   = the band effects averaged by how often the card starts in each band (no shape assumed: a card can be
    best early, best late, or neither);
  - timing profile = the band effects themselves.
"When seen" (the ranking's estimate) is computed from the same games for comparison. Both are centered on the deck's
average card. Cards with more than one copy (basic lands) are skipped. Tutor targets are understated (a deep card can
still be fetched, so deep isn't "absent" for them).

Usage: depthbands.py RECORDS.json.gz [...]   (one deck)"""
import gzip, json, math, sys
from collections import defaultdict

BANDS = [("hand", None, None), ("1-10", 0, 10), ("11-20", 10, 20), ("21-35", 20, 35), ("36-50", 35, 50)]
DEEP = 50          # library index from here down = the control ("not reached" in most games)

games, names = [], None
for f in [a for a in sys.argv[1:] if not a.startswith("--")]:
    d = json.load(gzip.open(f, "rt"))
    if names is None: names = d["cards"]
    elif d["cards"] != names:   # different card index tables: map by name
        m = {i: names.index(n) if n in names else (names.append(n) or len(names) - 1) for i, n in enumerate(d["cards"])}
        for g in d["games"]:
            g[3] = [m[i] for i in g[3]]; g[4] = [m[i] for i in g[4]]
            if len(g) > 5: g[5] = [m[i] if i >= 0 else -1 for i in g[5]]
    games += [g for g in d["games"] if len(g) > 5 and g[5]]
if not games: sys.exit("no games with library order (LIB) in these records")
print(f"{len(games)} games with library order, {len(names)} cards", file=sys.stderr)

# where each card started, per game: band name, "deep", or None (between the last band and DEEP: left out)
def band_of(g, c):
    if c in g[4]: return "hand"
    lib = g[5]
    if lib.count(c) != 1: return None
    k = lib.index(c)
    for b, lo, hi in BANDS[1:]:
        if lo <= k < hi: return b
    return "deep" if k >= DEEP else None

copies = defaultdict(int)
for c in games[0][4] + games[0][5]: copies[c] += 1
cards = [c for c in range(len(names)) if copies.get(c) == 1]

base = sum(g[2] for g in games) / len(games)
rows = []
for c in cards:
    st = defaultdict(lambda: [0, 0.0])
    for g in games:
        b = band_of(g, c)
        if b: st[b][0] += 1; st[b][1] += g[2]
    n_deep, w_deep = st["deep"]
    if n_deep < 100: continue
    p_deep = w_deep / n_deep
    prof = {}
    for b, _, _ in BANDS:
        n, w = st[b]
        if n < 30: prof[b] = None; continue
        p = w / n
        prof[b] = (100 * (p - p_deep), 196 * math.sqrt(p * (1 - p) / n + p_deep * (1 - p_deep) / n_deep), n)
    # In Deck: all games vs games where it started deep (= as if it weren't in the deck). Every position above DEEP is in
    # a band, so this is the band effects weighted by how often the card starts there.
    n_nd = sum(st[b][0] for b, _, _ in BANDS); w_nd = sum(st[b][1] for b, _, _ in BANDS)
    p_nd = w_nd / n_nd; share = n_nd / (n_nd + n_deep)
    eff = share * (p_nd - p_deep)
    var = share * share * (p_nd * (1 - p_nd) / n_nd + p_deep * (1 - p_deep) / n_deep)
    seen = [g[2] for g in games if c in g[3]]; unseen = [g[2] for g in games if c not in g[3]]
    ws = 100 * (sum(seen) / len(seen) - sum(unseen) / len(unseen)) if seen and unseen else None
    rows.append((names[c], 100 * eff, 196 * math.sqrt(var), ws, prof))

md = sum(r[1] for r in rows) / len(rows); ms = sum(r[3] for r in rows if r[3] is not None) / len(rows)
rows.sort(key=lambda r: r[1])
xs = [r[1] - md for r in rows]; ys = [r[3] - ms for r in rows]
mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
corr = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
print(f"deck win rate {100 * base:.1f}%; {len(rows)} cards; agreement of the two orders (Pearson) {corr:+.2f}\n")
if "--json" in sys.argv:
    json.dump([{"card": n, "indeck": round(e - md, 2), "ci": round(ci, 2), "gih_raw": round(ws - ms, 2),
                "bands": {b: (round(v[0], 1) if v else None) for b, v in prof.items()}} for n, e, ci, ws, prof in rows], sys.stdout)
    sys.exit()
print("| Card | In Deck | ± | When seen | Gap | hand | 1-10 | 11-20 | 21-35 | 36-50 |")
print("|---|---|---|---|---|---|---|---|---|---|")
for name, e, ci, ws, prof in rows:
    f = lambda b: "–" if not prof.get(b) else f"{prof[b][0]:+.0f}"
    print(f"| {name} | {e - md:+.1f} | {ci:.1f} | {ws - ms:+.1f} | {(ws - ms) - (e - md):+.1f} | {f('hand')} | {f('1-10')} | {f('11-20')} | {f('21-35')} | {f('36-50')} |")
