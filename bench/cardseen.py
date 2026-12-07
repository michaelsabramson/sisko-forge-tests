"""Win rate of the tested deck in games where a given card was seen, per bench process, plus a paired comparison of the
fixed candidate (b2) against the unfixed one (b3) on the same seeded games. Usage: cardseen.py out Card1 Card2 ..."""
import glob, os, re, sys, collections, math
pat = re.compile(r'^G(\d+) winner=(\S+)')
root, cards = sys.argv[1], sys.argv[2:]

def games(f):
    """{game number: (tested deck, won, set of seen cards)}"""
    out, seen, pod = {}, set(), None
    for l in open(f, errors='ignore'):
        if l.startswith('SEEN\t'):
            seen = {x.split('~')[0] for x in l.rstrip('\n').split('\t')[1:]}
        elif l.startswith('POD '):
            pod = l[4:].strip().strip('[]').split(',')[0].strip()
        else:
            m = pat.match(l)
            if m and pod:
                out[int(m.group(1))] = (pod, m.group(2) == pod, seen)
                seen = set()
    return out

per = {b: collections.defaultdict(lambda: [0, 0]) for b in range(4)}   # (deck, card) -> [seen games, wins]
pair = collections.defaultdict(lambda: [0, 0, 0, 0])   # (b, deck, card) -> [paired games, wins b, wins b0, games whose results differ]
for f0 in sorted(glob.glob(f'{root}/**/b0_*.log', recursive=True)):
    runs = {b: games(f0.replace('b0_', f'b{b}_')) for b in range(4)}
    for b, gs in runs.items():
        for g, (deck, won, seen) in gs.items():
            for c in cards:
                if c in seen:
                    per[b][(deck, c)][0] += 1; per[b][(deck, c)][1] += won
    for b in (1, 2, 3):
        for g in set(runs[0]) & set(runs[b]):
            d0, w0, s0 = runs[0][g]; db, wb, sb = runs[b][g]
            for c in cards:
                if c in s0 and c in sb:
                    k = pair[(b, d0, c)]; k[0] += 1; k[1] += wb; k[2] += w0; k[3] += wb != w0

label = {0: os.environ.get('B0', 'b0'), 1: os.environ.get('B1', 'b1'), 2: os.environ.get('B2', 'b2'), 3: os.environ.get('B3', 'b3')}
print("### Tested deck's win rate in games where the card was seen")
print("| Deck | Card | " + " | ".join(label[b] for b in range(4)) + " |")
print("|---|---|---|---|---|---|")
for key in sorted({k for b in per for k in per[b]}):
    cells = []
    for b in range(4):
        n, w = per[b][key]
        cells.append(f"{100*w/n:.1f}% of {n}" if n else "-")
    print(f"| {key[0]} | {key[1]} | " + " | ".join(cells) + " |")
print()
print(f"### Paired against {label[0]}: same seeded game, card seen in both")
print("| Version | Deck | Card | games | its wins | " + label[0] + " wins | games that differ | difference | ± (95%) |")
print("|---|---|---|---|---|---|---|---|---|")
for (b, deck, c), (n, a, z, disc) in sorted(pair.items()):
    d = (a - z) / n if n else 0
    se = math.sqrt(max(disc - (a - z) ** 2 / n, 1)) / n if n else 0
    print(f"| {label[b]} | {deck} | {c} | {n} | {a} | {z} | {disc} | {100*d:+.1f} | {196*se:.1f} |")
