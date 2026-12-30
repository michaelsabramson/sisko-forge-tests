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
    for r, g in zip([r for r in gamerecs if len(r) > 5 and r[5]], games):
        if len(r) > 7 and r[7]: g += [[], [(-1 if n == '-' else i_(n)) for n in r[7]]]
    return attach_games(audit_cards, games, names)


def attach_games(audit_cards, games, names):
    """Add both In Deck versions to a ranking's card rows (games in the games-file format, names = its card table)."""
    vals = compute(games, names)
    rv, src = compute_reach(games, names)
    for c in audit_cards:
        v = vals.get(c['card'])
        if v:
            c['indeck'] = v['indeck']; c['indeck_ci'] = v['indeck_ci']
        r = rv.get(c['card'])
        if r and not r['low']:
            c['reach'] = r['reach']; c['reach_ci'] = r['reach_ci']; c['reach_src'] = src
    return len(vals)


# ---- Reach-curve In Deck (Dec 30, 2026, user: "Test it and show me a preview" / "push this to the app") ----------------
# The plain In Deck above is diluted: below the top 10 cards, how deep a card starts barely changes whether it is seen
# (Sisko: kept hand 100%, top 5 73%, 6-10 30%, 11-20 18%, deeper 14%: tutors, search, fetchland shuffles). So each card
# is valued by how much the win rate rises per extra chance of seeing it, across starting depths, using that card's own
# reach by depth (an instrumental-variable slope: cov(win, reach(depth)) / cov(seen, reach(depth))). It is on GIH's scale
# (points of win rate per game you have the card) and still comes only from the shuffle; a card's own reach handles tutor
# targets (a fetchable dual is seen ~30% from the bottom). Agreement of card order between two Sisko rankings: 0.80,
# against 0.22 for the plain In Deck (experiments/reach/ in the backend).
# Depth comes from the order before the opening hand was dealt ([7], "DEAL", since Dec 30) where recorded - a pure coin
# flip, no mulligan selection - else from the kept hand and the library at the first turn ([4], [5]).
DEAL_B = [0, 7, 12, 17, 27, 42]          # first 7 dealt, then the next 5, 5, 10, 15, rest
KEPT_B = [5, 10, 20, 35]                 # library index cut points after the kept hand (bucket 0)


def _bucket_deal(pos):
    b = 0
    for i, lo in enumerate(DEAL_B):
        if pos >= lo: b = i
    return b


def compute_reach(games, names, min_games=500):
    deal = [g for g in games if len(g) > 7 and g[7]]
    kept = [g for g in games if len(g) > 5 and g[5]]
    use_deal = len(deal) >= max(min_games, 0.8 * len(kept))
    G = deal if use_deal else kept
    if len(G) < min_games:
        return {}, None
    first = G[0]
    copies = defaultdict(int)
    for c in (first[7] if use_deal else first[4] + first[5]):
        if c >= 0: copies[c] += 1
    out = {}
    for c in (c for c in range(len(names)) if copies.get(c) == 1):
        B, W, S = [], [], []
        for g in G:
            if use_deal:
                order = g[7]
                if order.count(c) != 1: continue
                b = _bucket_deal(order.index(c))
            else:
                if c in g[4]: b = 0
                else:
                    lib = g[5]
                    if lib.count(c) != 1: continue
                    k = lib.index(c); b = 1 + sum(k >= x for x in KEPT_B)
            B.append(b); W.append(g[2]); S.append(1.0 if c in g[3] else 0.0)
        n = len(B)
        if n < min_games: continue
        nb = max(B) + 1
        cnt = [0] * nb; hit = [0.0] * nb
        for b, s_ in zip(B, S): cnt[b] += 1; hit[b] += s_
        reach = [hit[i] / cnt[i] if cnt[i] else 0.0 for i in range(nb)]
        z = [reach[b] for b in B]
        mz = sum(z) / n; ms = sum(S) / n; mw = sum(W) / n
        czs = sum((zi - mz) * (si - ms) for zi, si in zip(z, S))
        if czs <= 1e-9: continue
        beta = sum((zi - mz) * (wi - mw) for zi, wi in zip(z, W)) / czs
        a = mw - beta * ms
        se = math.sqrt(sum(((wi - a - beta * si) * (zi - mz)) ** 2 for zi, wi, si in zip(z, W, S))) / abs(czs)
        floor = hit[-1] / cnt[-1] if cnt[-1] else None
        top = (hit[1] / cnt[1]) if nb > 1 and cnt[1] else None
        out[names[c]] = {"reach": 100 * beta, "reach_ci": 196 * se, "low": top is not None and floor is not None and top - floor < 0.1}
    if not out:
        return {}, None
    mean = sum(v["reach"] for v in out.values()) / len(out)
    for v in out.values():
        v["reach"] = round(v["reach"] - mean, 1); v["reach_ci"] = round(v["reach_ci"], 1)
    return out, ("deal" if use_deal else "kept")
