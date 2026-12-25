"""Seat-and-opponents adjustment for Rank (audit) games (2026-12-25, user OK).

Much of a game's swing has nothing to do with the deck's cards: the seat (turn order) and which opponents were at the
table. Each game's result is corrected by how much its seat and opponents moved the expected result, so card
comparisons wobble less and reach the same precision with fewer games (measured on 13k games: 7-12% fewer).
Seat and opponents are dealt at random, so the correction removes noise without shifting any card's value.

Model: result = average + seat effect + sum of opponent effects, ridge-shrunk (an opponent seen in few games gets a
small effect). Each game is predicted by a model fit on the other folds (cross-fitting), so a game's own result never
feeds its own correction and the reported ranges stay honest.
"""

LAM = 5.0      # shrinkage, in games
FOLDS = 5
ITERS = 60


def _fit(rows):
    """rows: (seat, opps, y). Returns (mean, seat effects, opponent effects) by backfitting the ridge solution."""
    n = len(rows)
    if n == 0:
        return 0.0, {}, {}
    mu = sum(r[2] for r in rows) / n
    s, b = {}, {}
    for _ in range(ITERS):
        acc = {}
        for seat, opps, y in rows:
            res = y - mu - sum(b.get(o, 0.0) for o in opps)
            a = acc.setdefault(seat, [0.0, 0]); a[0] += res; a[1] += 1
        s = {k: v[0] / (v[1] + LAM) for k, v in acc.items()}
        # opponents: damped Jacobi step on the ridge equations (scaled by opponents per game so it can't overshoot)
        acc = {}
        for seat, opps, y in rows:
            res = y - mu - s.get(seat, 0.0) - sum(b.get(o, 0.0) for o in opps)
            k = max(1, len(opps))
            for o in opps:
                a = acc.setdefault(o, [0.0, 0.0]); a[0] += res; a[1] += k
        b = {o: b.get(o, 0.0) + (v[0] - LAM * b.get(o, 0.0)) / (v[1] + LAM) for o, v in acc.items()}
    return mu, s, b


def deltas(rows):
    """rows: (seat, opps, y) per game. Returns (per-game corrections to add to y, variance ratio adjusted/raw)."""
    n = len(rows)
    if n < 200:
        return [0.0] * n, 1.0
    ybar = sum(r[2] for r in rows) / n
    out = [0.0] * n
    for f in range(FOLDS):
        train = [r for i, r in enumerate(rows) if i % FOLDS != f]
        mu, s, b = _fit(train)
        for i in range(f, n, FOLDS):
            seat, opps, _ = rows[i]
            out[i] = -(s.get(seat, 0.0) + sum(b.get(o, 0.0) for o in opps) + mu - ybar)
    var = lambda xs: sum((x - sum(xs) / len(xs)) ** 2 for x in xs) / len(xs)
    raw = var([r[2] for r in rows])
    adj = var([r[2] + d for r, d in zip(rows, out)])
    ratio = adj / raw if raw > 0 else 1.0
    if ratio >= 1.0:   # nothing learned (tiny or odd run): leave the results alone
        return [0.0] * n, 1.0
    return out, ratio


def seat_and_opps(line, me):
    """From a 'G<n> winner=...  A=.. B=..' line: (seat index of me in turn order, sorted opponents) or None."""
    tail = line.split('ms', 1)[-1].split()
    players = [p.split('=')[0] for p in tail if '=' in p]
    if me not in players:
        return None
    return players.index(me), tuple(sorted(p for p in players if p != me))
