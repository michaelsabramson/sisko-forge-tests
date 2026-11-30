"""How few games can a Rank get away with? Reads a finished Rank's saved game logs (out/**/arm0_*.log) and checks:

  precision  the card scores from a random 45% / 25% of the games (what a ±3 / ±4 Rank would play) against the scores from
             the other games: how often the top and bottom cards agree, and the rank correlation
  luck       the same comparison for scores adjusted for luck of the draw: one regression of win on every card seen early,
             plus lands in the first 10 cards (and its square) and the kept hand size (mulligans). If adjusted scores from
             half the games agree with the other half better than plain scores do, fewer games give the same answer.

    python3 scripts/rankstudy.py out
Only normal shuffled games are used (no forced opening hands).
"""
import glob, math, os, random, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import landcurve

BASIC = landcurve.BASIC


def load(folder):
    games = []
    for f in glob.glob(os.path.join(folder, '**', 'arm0_*.log'), recursive=True):
        pod, fc, top = [], None, None
        for l in open(f, errors='ignore'):
            if l.startswith('POD '): pod = [x.strip() for x in l[4:].strip().strip('[]').split(',')]
            elif l.startswith('FORCE '): fc = l[6:].strip()
            elif l.startswith('TOP '): top = l[4:].rstrip('\n').split('|')
            else:
                m = re.match(r'G\d+ winner=(\S+)', l)
                if m:
                    if top and pod and fc in (None, '@natural'):
                        games.append((top, 1.0 if m.group(1) == pod[0] else 0.0))
                    fc, top = None, None
    return games


def plain(games, cards):
    """card -> win rate when seen early minus win rate when not (what a Rank reports)"""
    out = {}
    for c in cards:
        s = [w for t, w in games if c in t]; n = [w for t, w in games if c not in t]
        if len(s) >= 30 and len(n) >= 30: out[c] = 100 * (sum(s) / len(s) - sum(n) / len(n))
    return out


def adjusted(games, cards, lands):
    """card -> coefficient of a linear model of win on all cards seen early + lands in the first 10 (and squared) + hand size"""
    idx = {c: i for i, c in enumerate(cards)}; k = len(cards)
    X = np.zeros((len(games), k + 4)); y = np.zeros(len(games))
    for r, (t, w) in enumerate(games):
        for c in set(t):
            if c in idx: X[r, idx[c]] = 1
        nl = sum(1 for c in t if c in lands)
        X[r, k] = 1; X[r, k + 1] = nl; X[r, k + 2] = nl * nl; X[r, k + 3] = len(t) - 3   # kept hand size
        y[r] = w
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return {c: 100 * beta[i] for c, i in idx.items()}


def spearman(a, b):
    ks = [k for k in a if k in b]
    if len(ks) < 5: return float('nan')
    ra = {k: r for r, k in enumerate(sorted(ks, key=a.get))}; rb = {k: r for r, k in enumerate(sorted(ks, key=b.get))}
    n = len(ks); d2 = sum((ra[k] - rb[k]) ** 2 for k in ks)
    return 1 - 6 * d2 / (n * (n * n - 1))


def overlap(a, b, n=10):
    ks = [k for k in a if k in b]
    top = lambda d: set(sorted(ks, key=d.get, reverse=True)[:n]); bot = lambda d: set(sorted(ks, key=d.get)[:n])
    return len(top(a) & top(b)) / n, len(bot(a) & bot(b)) / n


def main(folder, reps=12, sizes=None):
    games = load(folder)
    if not games: print('no games found'); return
    names = sorted({c for t, _ in games for c in t})
    lands = landcurve.land_names(names) or {c for c in names if BASIC.match(c)}
    cards = [c for c in names if not BASIC.match(c) and sum(c in t for t, _ in games) >= 60]
    print(f"## Rank study\n\n{len(games):,} normal games, {len(cards)} cards scored, {len(lands)} land names.\n")
    rnd = random.Random(7)
    print("| Games per sample | Score | Rank correlation between two samples | Top 10 shared | Bottom 10 shared |")
    print("|---|---|---|---|---|")
    fracs = [n / len(games) for n in sizes if 2 * n <= len(games)] if sizes else [0.5, 0.35, 0.22, 0.1]
    for frac in fracs:   # two disjoint, equal-size samples of this share each
        for kind, fn in (("plain", lambda g: plain(g, cards)), ("luck-adjusted", lambda g: adjusted(g, cards, lands))):
            rs, ts, bs = [], [], []
            for _ in range(reps):
                g = games[:]; rnd.shuffle(g); cut = int(frac * len(g))
                a, b = fn(g[:cut]), fn(g[cut:2 * cut])
                rs.append(spearman(a, b)); t_, b_ = overlap(a, b); ts.append(t_); bs.append(b_)
            m = lambda v: sum(v) / len(v)
            print(f"| {int(frac * len(games)):,} | {kind} | {m(rs):.2f} | {100 * m(ts):.0f}% | {100 * m(bs):.0f}% |")
    print("\nEach row scores the deck twice from two separate samples of that many games and compares the two: how much a "
          "Rank of that size would change if run again. A luck-adjusted row matching a bigger plain row means the "
          "adjustment saves that many games.")


main(sys.argv[1] if len(sys.argv) > 1 else 'out', sizes=[int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else None)
