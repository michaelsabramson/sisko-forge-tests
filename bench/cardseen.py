"""Win rate of the tested deck in games where a given card was seen, per bench process, plus a paired comparison of the
fixed candidate (b2) against the unfixed one (b3) on the same seeded games. Usage: cardseen.py out Card1 Card2 ..."""
import glob, re, sys, collections, math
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
pair = collections.defaultdict(lambda: [0, 0, 0, 0])   # (deck, card) -> [paired games seen in both, b2 wins, b3 wins, games with different results]
for f0 in sorted(glob.glob(f'{root}/**/b0_*.log', recursive=True)):
    runs = {b: games(f0.replace('b0_', f'b{b}_')) for b in range(4)}
    for b, gs in runs.items():
        for g, (deck, won, seen) in gs.items():
            for c in cards:
                if c in seen:
                    per[b][(deck, c)][0] += 1; per[b][(deck, c)][1] += won
    for g in set(runs[2]) & set(runs[3]):
        d2, w2, s2 = runs[2][g]; d3, w3, s3 = runs[3][g]
        for c in cards:
            if c in s2 and c in s3:
                pair[(d2, c)][0] += 1; pair[(d2, c)][1] += w2; pair[(d2, c)][2] += w3; pair[(d2, c)][3] += w2 != w3

print("### Tested deck's win rate in games where the card was seen (b0/b1 current, b2 fixed pilot, b3 unfixed candidate)")
print("| Deck | Card | current | current again | fixed pilot | unfixed |")
print("|---|---|---|---|---|---|")
for key in sorted({k for b in per for k in per[b]}):
    cells = []
    for b in range(4):
        n, w = per[b][key]
        cells.append(f"{100*w/n:.1f}% of {n}" if n else "-")
    print(f"| {key[0]} | {key[1]} | " + " | ".join(cells) + " |")
print()
print("### Paired: same seeded game, card seen by both; fixed pilot (b2) minus unfixed (b3)")
print("| Deck | Card | games | fixed won | unfixed won | difference | ± (95%) |")
print("|---|---|---|---|---|---|---|")
tot = [0, 0, 0, 0]
for key, (n, a, b, disc) in sorted(pair.items()):
    tot[0] += n; tot[1] += a; tot[2] += b; tot[3] += disc
    d = (a - b) / n if n else 0
    # paired difference: its variance comes from the games whose results differ (discordant pairs)
    se = math.sqrt(max(disc - (a - b) ** 2 / n, 1)) / n if n else 0
    print(f"| {key[0]} | {key[1]} | {n} | {a} | {b} | {100*d:+.1f} | {196*se:.1f} |")
n, a, b, disc = tot
if n:
    print(f"| all | all | {n} | {a} | {b} | {100*(a-b)/n:+.1f} | {196*math.sqrt(max(disc-(a-b)**2/n,1))/n:.1f} |")
