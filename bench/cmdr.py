"""Summarise commander diagnostics from an engine bench run with -Dsisko.cmdrLog=true (CMDR lines).

    python3 bench/cmdr.py out [process prefix, default all]

For the tested deck (first in each POD line): when its commander first comes down, how often it is recast, how often it
attacks, what happens on its attack turns (noncreature artifacts sacrificed, artifacts put onto the battlefield from the
library), how it leaves the battlefield, and the deck's win rate by how much its commander did.
"""
import glob, os, re, sys
from collections import Counter

def rnd(t): return (t - 1) // 4 + 1

def games(folder, proc):
    for path in sorted(glob.glob(os.path.join(folder, '**', proc + '*_*.log'), recursive=True)):
        tracked = None; ev = []
        for line in open(path, errors='ignore'):
            if line.startswith('POD ') and tracked is None:
                tracked = line[4:].strip().strip('[]').split(',')[0].strip().replace(' ', '_')
            elif line.startswith('CMDR '):
                kv = dict(x.split('=', 1) for x in line.split()[1:] if '=' in x)
                ev.append((int(kv['t']), kv['p'], kv['ev']))
            elif re.match(r'^G\d+ ', line):
                m = re.search(r'winner=(\S+)', line)
                yield tracked, ev, (m.group(1).replace(' ', '_') if m else None)
                ev = []

def pct(a, b): return f"{100 * a / b:.0f}%" if b else 'n/a'

def main(folder, proc=''):
    c = Counter(); first = Counter(); leave = Counter(); pairs = Counter(); fetched = Counter(); byatt = {}; chosen = Counter()
    for me, ev, win in games(folder, proc):
        if not me: continue
        c['games'] += 1; won = win == me; c['won'] += won
        mine = [(t, e) for t, p, e in ev if p == me]
        for t, e in mine:
            if e.startswith('chosen:'): chosen[e[7:]] += 1
        enters = [t for t, e in mine if e.startswith('enter:')]
        if enters: first[min(6, rnd(enters[0]))] += 1; c['recasts'] += len(enters) - 1
        else: first['never'] += 1
        for t, e in mine:
            if e.startswith('leave:'): leave[e.split('>')[-1]] += 1
        att = sorted({t for t, e in mine if e.startswith('attack:')})
        c['attacks'] += len(att)
        for t in att:
            sac = [e for tt, e in mine if tt == t and e.startswith('artdies:')]; got = [e for tt, e in mine if tt == t and e.startswith('fetch:')]
            if got: c['upgraded'] += 1; fetched[got[0].split(':')[1]] += 1
            if sac and got: pairs[f"{sac[0].split(':')[1]} ({sac[0].split(':')[2]}) -> {got[0].split(':')[1]} ({got[0].split(':')[2]})"] += 1
        # how much it attacked by the end of round 8
        k = sum(1 for t in att if rnd(t) <= 8); b = '0' if k == 0 else '1-2' if k <= 2 else '3+'
        g, w = byatt.get(b, (0, 0)); byatt[b] = (g + 1, w + won)
        # turns alive with the commander on the battlefield (own turns, approx: rounds from first entry to first leave)
        if enters:
            lv = [t for t, e in mine if e.startswith('leave:')]
            end = lv[0] if lv else max([t for t, _, _ in ev] or [enters[0]])
            c['cmdrRounds'] += max(0, rnd(end) - rnd(enters[0]) + 1)
    n = c['games']
    if not n: print('no games'); return
    print(f"## Commander diagnostics\n\n{n} games of the tested deck, won {pct(c['won'], n)}.\n")
    print("- first on the battlefield by round: " + ", ".join(f"{'6+' if k == 6 else k} {pct(v, n)}" for k, v in sorted(first.items(), key=lambda x: (str(x[0]) == 'never', x[0] if x[0] != 'never' else 99))))
    print(f"- recast {c['recasts'] / n:.2f} times per game; left the battlefield to: " + ", ".join(f"{k} {v}" for k, v in leave.most_common()))
    print(f"- attacked on {c['attacks']} turns ({c['attacks'] / n:.1f} per game; {c['attacks'] / max(1, c['cmdrRounds']):.0%} of the rounds it was out, roughly)")
    print(f"- attack turns with an artifact put onto the battlefield from the library (the upgrade): {pct(c['upgraded'], c['attacks'])}")
    print("- most common upgrades: " + "; ".join(f"{k} x{v}" for k, v in pairs.most_common(12)))
    if chosen: print("- creature types named as cards entered: " + "; ".join(f"{k} x{v}" for k, v in chosen.most_common(12)))
    print("- win rate by commander attacks by the end of round 8: " + ", ".join(f"{k}: {pct(w, g)} of {g}" for k, (g, w) in sorted(byatt.items())))

main(sys.argv[1] if len(sys.argv) > 1 else 'out', sys.argv[2] if len(sys.argv) > 2 else '')
