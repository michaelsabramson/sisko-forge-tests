"""Summarise removal/interaction targeting from an engine bench run with -Dsisko.removalLog=true (RMV lines).

    python3 bench/removal.py out

Every spell or ability that targets an opponent's permanent or spell, for all seats and for the tested deck (first in each
POD line): when it's cast, what kind of thing it hits, and whom: the opponent with the biggest board (creature power),
the one with the most permanents, the one on the lowest life, compared with picking an opponent at random.
"""
import glob, os, re, sys
from collections import Counter

def rnd(t): return (t - 1) // 4 + 1

def lines(folder):
    for path in sorted(glob.glob(os.path.join(folder, '**', 'b*_*.log'), recursive=True)):
        tracked = None
        for l in open(path, errors='ignore'):
            if l.startswith('POD ') and tracked is None:
                tracked = l[4:].strip().strip('[]').split(',')[0].strip().replace(' ', '_')
            elif l.startswith('RMV '):
                kv = dict(x.split('=', 1) for x in l.split()[1:] if '=' in x)
                opps = {}
                for o in kv['opps'].split(','):
                    n, life, pw, perms, hand = o.rsplit(':', 4); opps[n] = dict(life=int(life), pw=int(pw), perms=int(perms), hand=int(hand))
                tg = []
                for x in kv['tg'].split(','):
                    api, name, ctl, kind, pw, cmc, cmd = x.rsplit(':', 6)
                    tg.append(dict(api=api, name=name, ctl=ctl, kind=kind, pw=int(pw), cmc=int(cmc), cmd=cmd == '1'))
                yield dict(t=int(kv['t']), p=kv['p'], card=kv['card'], tg=tg, opps=opps, tracked=kv['p'] == tracked)

def pct(a, b): return f"{100 * a / b:.0f}%" if b else 'n/a'

def report(rows, title):
    c = Counter(); kinds = Counter(); apis = Counter(); rounds = Counter(); cards = Counter()
    for r in rows:
        o = r['opps']
        if not r['tg'] or len(o) < 2: continue
        t = r['tg'][0]; who = t['ctl']
        if who not in o: continue
        c['n'] += 1; c['rand'] += 1 / len(o); kinds[t['kind']] += 1; apis[t['api']] += 1; cards[r['card']] += 1
        rounds['1-4' if rnd(r['t']) <= 4 else '5-8' if rnd(r['t']) <= 8 else '9+'] += 1
        big = max(o, key=lambda n: o[n]['pw']); perm = max(o, key=lambda n: o[n]['perms']); low = min(o, key=lambda n: o[n]['life'])
        c['big'] += who == big; c['perm'] += who == perm; c['low'] += who == low
        c['cmd'] += t['cmd']
        # aimed at a small board while another opponent had at least twice the creature power (and 8+)
        if o[big]['pw'] >= 8 and o[big]['pw'] >= 2 * max(1, o[who]['pw']) and who != big: c['small'] += 1
        if t['kind'] == 'C':
            c['cre'] += 1; c['crePw'] += t['pw']; c['shareOfBoard'] += t['pw'] / max(1, o[who]['pw'])
    n = c['n']
    if not n: print(f"### {title}\n\nno targeted interaction\n"); return
    print(f"### {title}\n\n{n} targeted spells and abilities against opponents.\n")
    print(f"- when: " + ", ".join(f"rounds {k} {pct(v, n)}" for k, v in sorted(rounds.items())))
    print(f"- what: " + ", ".join(f"{dict(C='creature', P='planeswalker', A='artifact', E='enchantment', L='land', O='other', S='spell on the stack').get(k, k)} {pct(v, n)}" for k, v in kinds.most_common()))
    print(f"- a commander: {pct(c['cmd'], n)}; creature targets average power {c['crePw'] / max(1, c['cre']):.1f}, "
          f"{100 * c['shareOfBoard'] / max(1, c['cre']):.0f}% of their controller's creature power")
    print(f"- whom: the biggest board {pct(c['big'], n)}, the most permanents {pct(c['perm'], n)}, the lowest life {pct(c['low'], n)} "
          f"(an opponent at random: {pct(c['rand'], n)})")
    print(f"- hit a small board while another opponent had twice the creature power (8+): {pct(c['small'], n)}")
    print(f"- effects: " + ", ".join(f"{k} {v}" for k, v in apis.most_common(8)))
    print(f"- most used: " + ", ".join(f"{k} {v}" for k, v in cards.most_common(12)) + "\n")

def main(folder):
    rows = list(lines(folder))
    print("## Removal targeting\n")
    report(rows, 'All seats'); report([r for r in rows if r['tracked']], 'Tested deck')

main(sys.argv[1] if len(sys.argv) > 1 else 'out')
