"""Card priors for Rank values (Dec 28, 2026; user's design: the gap between two cards learned from decks that run
both). OFF by default: switch in config/rank.json ("card_prior": true), with card draw as its own switch
("card_prior_draw"). Creatures and synergy cards never get it (user: too different, text heavy, synergy based).

data/cardprior.json holds each card's strength from within-deck gaps across the database runs, its standard error
and its role. For a Rank card in scope, the deck's own value is combined with its prior (the card's strength minus the
average strength of this deck's cards, so both sit on the deck's own centered scale), each weighted by how sure it
is: the prior's variance is tau^2 (how much a card's gap really varies from deck to deck, picked by cross-validation:
predicting a fresh Sisko ranking from a part of another, Dec 28) plus its standard error^2. With many games the deck's
own value dominates; with few, the prior pulls it in. The raw value is kept (raw_diff, raw_ci)."""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
SCOPE = ("land", "rock", "ramp", "counter", "removal")

def settings():
    try:
        return json.load(open(os.path.join(HERE, "..", "config", "rank.json")))
    except Exception:
        return {}

def apply(rows, cfg=None):
    """rows: Rank card rows (card, diff, ci), already centered. Returns a note dict, or None when off."""
    cfg = settings() if cfg is None else cfg
    if not cfg.get("card_prior"):
        return None
    try:
        P = json.load(open(os.path.join(HERE, "..", "data", "cardprior.json")))
    except Exception:
        return None
    C = P["cards"]; tau = float(cfg.get("card_prior_tau", P.get("tau", 4.0)))
    scope = SCOPE + (("draw",) if cfg.get("card_prior_draw") else ())
    known = [C[r["card"]][0] for r in rows if r["card"] in C]
    if len(known) < 20:
        return None
    m = sum(known) / len(known); n = 0
    for r in rows:
        c = C.get(r["card"])
        if not c or c[2] not in scope or not r.get("ci"):
            continue
        s = (r["ci"] / 1.96) ** 2; v = tau * tau + c[1] ** 2
        post = (r["diff"] / s + (c[0] - m) / v) / (1 / s + 1 / v)
        r["raw_diff"], r["raw_ci"] = r["diff"], r["ci"]
        r["diff"], r["ci"] = round(post, 2), round(1.96 * math.sqrt(1 / (1 / s + 1 / v)), 2)
        r["prior"] = round(c[0] - m, 2); n += 1
    return {"cards": n, "tau": tau, "scope": list(scope)}
