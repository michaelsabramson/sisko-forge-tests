"""Any-time Rank study: does scoring each card by "seen at any point in the game" (SEEN lines, -Dseenlog) give a better
Rank than the current "among the first 10 cards" split (TOP lines)? Reads a finished Rank's saved game logs.

For every card, both scores are the win rate in games where the card was seen minus the win rate where it wasn't, then
centred on the deck's average card (the length-of-game bias is shared by every card, since the library is shuffled, so it
cancels). Reported:
  stability  random half of the games vs the other half: rank correlation of the card scores (higher = less noise)
  per card   both scores with 95% intervals, and how often the card was seen at all (tutor targets are seen more often
             than chance, so their any-time score is read with caution)

    python3 scripts/seenstudy.py out [deck]
Only normal shuffled games are used (no forced opening hands).
"""
import glob, math, os, random, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import landcurve

BASIC = landcurve.BASIC


def load(folder):
    games = []
    for f in glob.glob(os.path.join(folder, '**', 'arm0_*.log'), recursive=True):
        pod, fc, top, seen = [], None, None, None
        for l in open(f, errors='ignore'):
            if l.startswith('POD '): pod = [x.strip() for x in l[4:].strip().strip('[]').split(',')]
            elif l.startswith('FORCE '): fc = l[6:].strip()
            elif l.startswith('TOP '): top = set(l[4:].rstrip('\n').split('|'))
            elif l.startswith('SEEN\t'):
                seen = {}
                for ent in l.rstrip('\n').split('\t')[1:]:
                    nm, t = ent.rsplit('~', 1); seen[nm] = int(t)
            else:
                m = re.match(r'G\d+ winner=(\S+)', l)
                if m:
                    if top is not None and seen is not None and pod and fc in (None, '@natural'):
                        games.append((top, seen, 1.0 if m.group(1) == pod[0] else 0.0))
                    fc, top, seen = None, None, None
    return games


def scores(games, cards, which):
    """card -> (diff in points, 95% half-width, games seen); which = 'top' or 'any'"""
    out = {}
    for c in cards:
        s = n = sw = nw = 0
        for top, seen, w in games:
            hit = c in top if which == 'top' else c in seen
            if hit: s += 1; sw += w
            else: n += 1; nw += w
        if s >= 30 and n >= 30:
            ps, pn = sw / s, nw / n
            out[c] = (100 * (ps - pn), 196 * math.sqrt(ps * (1 - ps) / s + pn * (1 - pn) / n), s)
    if out:
        avg = sum(v[0] for v in out.values()) / len(out)
        out = {c: (v[0] - avg, v[1], v[2]) for c, v in out.items()}
    return out


def ranks(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v)
    for k, i in enumerate(o): r[i] = k
    return r


def spearman(a, b):
    ra, rb = ranks(a), ranks(b); n = len(a); ma = sum(ra) / n; mb = sum(rb) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return num / den if den else 0.0


def main():
    games = load(sys.argv[1] if len(sys.argv) > 1 else 'out')
    if not games: print('No games with both TOP and SEEN lines.'); return
    cards = sorted(c for c in {c for g in games for c in g[1]} if not BASIC.match(c))
    n = len(games); wins = sum(g[2] for g in games)
    print(f'## Any-time Rank study\n\n{n:,} normal games, {100 * wins / n:.1f}% wins, {len(cards)} nonbasic cards.\n')
    # stability: split halves, 20 times
    rnd = random.Random(1); st = {'top': [], 'any': []}
    for _ in range(20):
        idx = list(range(n)); rnd.shuffle(idx); a = [games[i] for i in idx[:n // 2]]; b = [games[i] for i in idx[n // 2:]]
        for w in st:
            sa, sb = scores(a, cards, w), scores(b, cards, w); common = [c for c in sa if c in sb]
            if len(common) > 5: st[w].append(spearman([sa[c][0] for c in common], [sb[c][0] for c in common]))
    print('| Method | Half-vs-half rank agreement (higher = steadier) | Typical 95% interval |\n|---|---|---|')
    full = {w: scores(games, cards, w) for w in ('top', 'any')}
    for w, lab in (('top', 'First 10 cards (current)'), ('any', 'Seen at any point')):
        ci = sorted(v[1] for v in full[w].values()); med = ci[len(ci) // 2] if ci else float('nan')
        print(f'| {lab} | {sum(st[w]) / max(1, len(st[w])):.2f} | ±{med:.1f} |')
    common = [c for c in full['top'] if c in full['any']]
    print(f'\nAgreement between the two methods (rank correlation): {spearman([full["top"][c][0] for c in common], [full["any"][c][0] for c in common]):.2f}\n')
    print('| Card | First 10 | Any time | Seen in % of games | Median turn first seen |\n|---|---|---|---|---|')
    for c in sorted(common, key=lambda c: full['any'][c][0]):
        t, a = full['top'][c], full['any'][c]
        turns = sorted(s[c] for _, s, _ in games if c in s)
        print(f'| {c} | {t[0]:+.1f} ± {t[1]:.1f} | {a[0]:+.1f} ± {a[1]:.1f} | {100 * a[2] / n:.0f}% | {turns[len(turns) // 2]} |')


if __name__ == '__main__':
    main()
