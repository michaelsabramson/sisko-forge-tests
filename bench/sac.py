"""Sacrifice-in-response diagnostics (SAC lines, -Dsisko.sacLog=true): when an opponent's removal or wipe threatened a
creature whose controller had a usable sac outlet, did the AI sacrifice it in response?
  sacked     sacrificed before the removal resolved (the right play, in almost every case)
  leftother  left the battlefield anyway (died/exiled/bounced by the removal itself): a missed sacrifice
  onboard    still there after it resolved (survived the damage, the spell was countered, ...): not counted
    python3 bench/sac.py out
"""
import collections, glob, re, sys

rows = []
for f in glob.glob((sys.argv[1] if len(sys.argv) > 1 else 'out') + '/**/b*_*.log', recursive=True):
    for l in open(f, errors='ignore'):
        if l.startswith('SAC '):
            d = dict(kv.split('=', 1) for kv in l.split()[1:] if '=' in kv)
            rows.append(d)
dead = [r for r in rows if r['result'] in ('sacked', 'leftother')]
print(f'## Sacrifice in response\n\n{len(rows)} threatened creatures with a usable sac outlet; {len(dead)} of them left the battlefield.\n')
if not dead: sys.exit()
sk = sum(r['result'] == 'sacked' for r in dead)
print(f'**Sacrificed in response: {sk} of {len(dead)} ({100 * sk / len(dead):.0f}%).**\n')


def table(title, key):
    g = collections.defaultdict(lambda: [0, 0])
    for r in dead:
        for k in key(r): g[k][0] += 1; g[k][1] += r['result'] == 'sacked'
    print(f'| {title} | Threatened and lost | Sacrificed in response |\n|---|---|---|')
    for k, (n, s) in sorted(g.items(), key=lambda x: -x[1][0])[:15]: print(f'| {k} | {n} | {s} ({100 * s / n:.0f}%) |')
    print()


table('Deck', lambda r: [re.sub(r'\(.*', '', r['p'])])
table('Removal type', lambda r: [r['kind']])
table('Outlet (kind of ability)', lambda r: sorted(set(r['outlets'].split(','))))
table('Outlet ability type', lambda r: sorted({o.split('/')[-1] for o in r['outlets'].split(',')}))
