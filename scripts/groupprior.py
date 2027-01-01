#!/usr/bin/env python3
"""Group priors for In Deck values (Jan 1, 2027).

Removal, counters, mana rocks and lands: each card's value in this ranking is pulled toward its general value across the
database (decks/groupprior.json), by how noisy it is. The same rule for every deck:
    prior  = the card's general value + this deck's offset (the deck's cards vs their general values, weighted)
    weight = deck_spread^2 + variance of the general value, against the card's own noise (reach_ci / 1.96)^2
    gp     = prior + weight / (weight + noise) * (own - prior)
Checked by splitting 6 rankings in halves (experiments/groupprior/splithalf.py in the backend): with priors, each half
predicted the other with about a third of the error of the cards' own values, in every deck.

attach(audit_cards) adds gp / gp_ci / gp_group to the cards that have In Deck (reach) and are in the table.
Usage (backfill): groupprior.py results/ranking_of_X.md [...]"""
import json, math, os, re, sys

TABLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'decks', 'groupprior.json')
_T = None


def table():
    global _T
    if _T is None:
        _T = json.load(open(TABLE)) if os.path.exists(TABLE) else {'cards': {}, 'deck_spread': 0}
    return _T


def attach(audit_cards):
    T = table(); P = T['cards']; td2 = T['deck_spread'] ** 2
    rows = [c for c in audit_cards if c.get('reach') is not None and c.get('reach_ci') and c['card'] in P]
    if not rows:
        return 0
    num = den = 0.0
    for c in rows:
        s2 = (c['reach_ci'] / 1.96) ** 2; g, val, var = P[c['card']]
        w = 1 / (s2 + var + td2); num += w * (c['reach'] - val); den += w
    off = num / den
    for c in rows:
        g, val, var = P[c['card']]; prior = val + off
        s2 = (c['reach_ci'] / 1.96) ** 2; pv = td2 + var
        k = pv / (pv + s2)
        c['gp'] = round(prior + k * (c['reach'] - prior), 2)
        c['gp_ci'] = round(1.96 * math.sqrt(1 / (1 / pv + 1 / s2)), 2)
        c['gp_group'] = g
    return len(rows)


if __name__ == '__main__':
    for md in sys.argv[1:]:
        txt = open(md).read(); m = re.search(r'<!-- data (.*) -->', txt)
        if not m:
            continue
        data = json.loads(m.group(1)); cards = data.get('audit', {}).get('cards')
        if not cards:
            continue
        n = attach(cards if isinstance(cards, list) else list(cards.values()))
        if n:
            open(md, 'w').write(txt[:m.start(1)] + json.dumps(data) + txt[m.end(1):])
        print(f'{md}: group priors on {n} cards')
