"""In Deck card values (Dec 28-30, 2026, user): a causal estimate from the shuffle.

Each ranking game records the audited deck's kept opening hand and the library order at the first turn (LIB line). The
shuffle puts every card at a random depth, so "the card started within reach" vs "it started deep (50+ cards down,
almost never reached)" is a fair coin-flip comparison: In Deck = win rate over all games where it started above the deep
cutoff minus the win rate where it started deep, times the share of games it starts above (= the band effects weighted
by how often the card starts in each band). Values are centred on the deck's average card, like the ranking's scores.
Cards with more than one copy (basic lands) get none; tutor targets are understated (a deep card can still be fetched).

compute(games, names) takes records in the games-file format: [seed, game, won, seen idx, hand idx, library idx (-1 =
not ranked), ...] and returns {card: {"indeck", "indeck_ci", "bands"}} (points of win rate; ci = 95% half-width).
"""
import math
from collections import defaultdict

BANDS = [("hand", None, None), ("1-10", 0, 10), ("11-20", 10, 20), ("21-35", 20, 35), ("36-50", 35, 50)]
DEEP = 50


def compute(games, names, min_deep=100):
    games = [g for g in games if len(g) > 5 and g[5]]
    if len(games) < 500:
        return {}
    copies = defaultdict(int)
    for c in games[0][4] + games[0][5]:
        copies[c] += 1
    rows = []
    for c in (c for c in range(len(names)) if copies.get(c) == 1):
        st = defaultdict(lambda: [0, 0.0])
        for g in games:
            if c in g[4]:
                b = "hand"
            else:
                lib = g[5]
                if lib.count(c) != 1:
                    continue
                k = lib.index(c)
                b = "deep" if k >= DEEP else next((n for n, lo, hi in BANDS[1:] if lo <= k < hi), None)
            if b:
                st[b][0] += 1; st[b][1] += g[2]
        n_deep, w_deep = st["deep"]
        if n_deep < min_deep:
            continue
        p_deep = w_deep / n_deep
        n_nd = sum(st[b][0] for b, _, _ in BANDS); w_nd = sum(st[b][1] for b, _, _ in BANDS)
        if not n_nd:
            continue
        p_nd = w_nd / n_nd; share = n_nd / (n_nd + n_deep)
        eff = 100 * share * (p_nd - p_deep)
        ci = 196 * share * math.sqrt(p_nd * (1 - p_nd) / n_nd + p_deep * (1 - p_deep) / n_deep)
        bands = {b: (round(100 * (st[b][1] / st[b][0] - p_deep), 1) if st[b][0] >= 30 else None) for b, _, _ in BANDS}
        rows.append((names[c], eff, ci, bands))
    if not rows:
        return {}
    mean = sum(r[1] for r in rows) / len(rows)
    return {n: {"indeck": round(e - mean, 2), "indeck_ci": round(ci, 2), "bands": b} for n, e, ci, b in rows}


def attach(audit_cards, gamerecs):
    """aggregate.py: add In Deck to the ranking's card rows from this run's raw game records (names, not indexes)."""
    names, ix = [], {}
    def i_(n):
        if n not in ix: ix[n] = len(names); names.append(n)
        return ix[n]
    games = [[r[0], r[1], r[2], [i_(n) for n in r[3]], [i_(n) for n in r[4]], [(-1 if n == '-' else i_(n)) for n in r[5]]]
             for r in gamerecs if len(r) > 5 and r[5]]
    vals = compute(games, names)
    for c in audit_cards:
        v = vals.get(c['card'])
        if v:
            c['indeck'] = v['indeck']; c['indeck_ci'] = v['indeck_ci']
    return len(vals)
