"""Staple gauntlet report: how the AI used each staple, from bench logs of the Gauntlet decks (bench/run.sh with
-Daidbg=@ -Dusage=1). Reads SEEN, USE, AIDBGSUM, PLAYED and DECIDE lines; joins decks/staples.json (popularity) and
results/staple-audit.json (static flags). Writes results/staple-gauntlet.md and .json.
Usage: staplegauntlet.py <bench out dir>"""
import collections, glob, json, re, sys

root = sys.argv[1]
st = {s['name'].split(' // ')[0]: s for s in json.load(open('decks/staples.json'))}
try: static = {r['name'].split(' // ')[0]: r['flags'] for r in json.load(open('results/staple-audit.json'))}
except Exception: static = {}

seen = collections.Counter(); held = collections.Counter(); cast = collections.Counter(); afford = collections.Counter()
evals = collections.defaultdict(collections.Counter)      # card or "card {Api}" -> decision -> count
played = collections.defaultdict(collections.Counter)     # card -> kind/timing -> count
decide = collections.defaultdict(collections.Counter)     # card -> "kind=result" -> count
games = 0
for f in glob.glob(f'{root}/**/b*_*.log', recursive=True):
    for l in open(f, errors='ignore'):
        l = l.rstrip('\n')
        if l.startswith('SEEN\t'):
            games += 1
            for x in l.split('\t')[1:]: seen[x.split('~')[0]] += 1
        elif l.startswith('USE\t'):
            for x in l.split('\t')[1:]:
                p = x.split('~')
                if len(p) < 6: continue
                # name~first turn held~turns affordable while held~cast (0/1)~cast turn~turns held (runner/Run.java)
                c = p[0]
                if int(p[2]) > 0:   # only games where it could have been cast
                    held[c] += 1; cast[c] += int(p[3]) > 0
        elif l.startswith('AIDBGSUM '):
            parts = l[9:].split('|')
            if len(parts) >= 4:
                evals[parts[0].strip()][parts[1].strip()] += int(parts[-1])
        elif l.startswith('PLAYED\t'):
            p = l.split('\t')
            kind = 'spell' if p[2] == 'spell' else 'ability'
            played[p[1]][kind] += 1
            played[p[1]][f"{kind}:{p[5]}"] += 1
            played[p[1]][f"{kind}:{p[3]}"] += 1
        elif l.startswith('DECIDE\t'):
            p = l.split('\t')
            decide[p[2]][f"{p[1]}={p[4]}"] += 1

rows = []
for name, s in st.items():
    if s['land'] and name not in seen: continue
    flags = []
    n = seen[name]
    if n < 8:
        flags.append('rarely seen')
    sp = played[name]['spell']; ab = played[name]['ability']
    if not s['land'] and held[name] >= 10 and cast[name] / held[name] < 0.35:
        flags.append(f"dead in hand: cast in {cast[name]}/{held[name]} games it was affordable")
    # mana abilities are used through mana payment, never "played", so they can't be judged from these logs
    abil = {k: v for k, v in evals.items() if k.startswith(name + ' {') and k not in (name + ' {Mana}', name + ' {ManaReflected}')}
    if abil and sum(sum(c.values()) for c in abil.values()) >= 20 and ab == 0:
        flags.append("ability never used: " + ", ".join(f"{k[len(name)+1:]} {dict(c.most_common(2))}" for k, c in abil.items()))
    for k in ('optional trigger', 'pay to prevent', 'may'):
        yes, no = decide[name][f"{k}=true"], decide[name][f"{k}=false"]
        if yes + no >= 6 and (yes == 0 or no == 0):
            flags.append(f"{k}: always {'yes' if no == 0 else 'no'} ({yes + no}x)")
    if 'Instant' in s['type'] and sp >= 6:
        resp = played[name]['spell:in response']
        flags.append(f"instant cast in response {resp}/{sp}")
    rows.append({'rank': s['rank'], 'name': name, 'type': s['type'], 'seen': n, 'held': held[name], 'cast': cast[name],
                 'spell': sp, 'ability': ab, 'flags': flags, 'static': static.get(name, {}),
                 'evals': {k: dict(v.most_common(4)) for k, v in evals.items() if k == name or k.startswith(name + ' {')},
                 'decide': dict(decide[name])})
rows.sort(key=lambda r: r['rank'])
json.dump(rows, open('results/staple-gauntlet.json', 'w'), indent=0)
real = lambda r: [f for f in r['flags'] if not f.startswith('instant cast') and f != 'rarely seen']
flagged = [r for r in rows if real(r)]
L = ["# Staple gauntlet: how the AI used each staple", "",
     f"{games} games of the Gauntlet decks. {len(rows)} staples; {len(flagged)} flagged; "
     f"{sum('rarely seen' in r['flags'] for r in rows)} seen in fewer than 8 games.", "",
     "| Popularity | Card | Seen | Affordable / cast | Played (spell, ability) | Flags | Forge note |", "|---|---|---|---|---|---|---|"]
for r in flagged:
    note = r['static'].get('ai-removed', '')
    L.append(f"| {r['rank']} | {r['name']} | {r['seen']} | {r['held']}/{r['cast']} | {r['spell']}, {r['ability']} | "
             f"{'; '.join(real(r))} | {note} |")
L += ["", "## Instants: how often cast in response", "", "| Popularity | Card | Cast | In response |", "|---|---|---|---|"]
for r in rows:
    for f in r['flags']:
        if f.startswith('instant cast'):
            a, b = f.split()[-1].split('/'); L.append(f"| {r['rank']} | {r['name']} | {b} | {a} |")
open('results/staple-gauntlet.md', 'w').write("\n".join(L) + "\n")
print("\n".join(L[:6]))
