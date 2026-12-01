"""Why the AI doesn't cast a card (AIDBGSUM lines from -Daidbg=@ bench runs): for each card of each tested deck, how often
the AI considered casting it and what it decided (WillPlay or the reason it held it), counted per evaluation, so a card
considered every priority pass weighs more. Cards that the AI never or rarely chose to play come first.
    python3 bench/why.py out [min_evaluations]
"""
import collections, glob, re, sys
LANDS = set()

root = sys.argv[1] if len(sys.argv) > 1 else 'out'; MIN = int(sys.argv[2]) if len(sys.argv) > 2 else 200
tally = collections.defaultdict(lambda: collections.Counter())   # (deck, card) -> decision -> count
phase = collections.defaultdict(lambda: collections.Counter())
for f in glob.glob(root + '/**/b*_*.log', recursive=True):
    deck = None
    for l in open(f, errors='ignore'):
        if l.startswith('POD '): deck = deck or l[4:].strip().strip('[]').split(',')[0].strip()
        if l.startswith('AIDBGSUM '):
            card, dec, ph, n = l[9:].rstrip('\n').rsplit('|', 3)
            tally[(deck, card)][dec] += int(n); phase[(deck, card, dec)][ph] += int(n)
sys.path.insert(0, 'scripts')
try:
    import landcurve; LANDS = landcurve.land_names({k[1] for k in tally}) or set()
except Exception: pass
print('## Why the AI holds cards\n\nPer card: how often the AI considered casting it, the share it decided to play, and its main reasons not to.\n')
rows = []
for (deck, card), c in tally.items():
    tot = sum(c.values())
    if tot < MIN: continue
    if set(c) <= {'CantPlayAi'} and (' Token' in card or card in LANDS): continue   # lands and treasures: mana abilities, not casts
    rows.append((c['WillPlay'] / tot, deck, card, tot, c))
print('| Deck | Card | Times considered | Decided to play | Main reasons held (share, main phase) |\n|---|---|---|---|---|')
for share, deck, card, tot, c in sorted(rows)[:150]:
    why = ', '.join(f'{d} {100 * n / tot:.0f}% ({phase[(deck, card, d)].most_common(1)[0][0]})' for d, n in c.most_common() if d != 'WillPlay')[:220]
    print(f'| {deck} | {card} | {tot:,} | {100 * share:.1f}% | {why} |')
