"""Compare tail Ranks: how much two runs of the same method agree on the weakest cards, and how well each matches a full Rank.

    python3 scripts/tailcompare.py results/ranking_of_siskofinal_8.md results/tail_a.md results/tail_b.md [...]
The first file is the reference (a full Rank). For every tail run: its bottom 10 by pooled score, the share it has in common
with the reference's bottom 10 and with each other tail run, its confirmed drags, and how often targeted cards landed early.
"""
import itertools, json, re, sys

BASIC = re.compile(r'^(Snow-Covered )?(Plains|Island|Swamp|Mountain|Forest|Wastes)$')


def data(path):
    return json.loads(re.search(r'<!-- data (.*) -->', open(path).read()).group(1))


def bottom(scores, n=10):
    return [k for k in sorted(scores, key=scores.get) if not BASIC.match(k)][:n]


def main(ref, runs):
    rd = data(ref); rs = {c['card']: c['diff'] for c in rd['audit']['cards']}
    rb = bottom(rs)
    print(f"Reference: {ref} ({rd['arms'][0]['games']:,} games). Bottom 10: {', '.join(rb)}\n")
    tb = {}
    for p in runs:
        d = data(p); t = d['audit'].get('tail', {})
        sc = {r['card']: r['diff'] for r in t.get('rows', [])} or {c['card']: c['diff'] for c in d['audit']['cards']}
        tb[p] = bottom(sc)
        drags = [r['card'] for r in t.get('rows', []) if r['verdict'] == 'drag']
        pe = t.get('placed_early', {}); tg = sum(v[1] for v in pe.values()); te = sum(v[0] for v in pe.values())
        print(f"- {d['name']}: {t.get('normal_games', 0):,} normal + {tg:,} targeted games; placed early {100 * te / max(1, tg):.0f}%; "
              f"bottom 10 shared with the reference {len(set(tb[p]) & set(rb)) * 10}%; drags: {', '.join(drags) or 'none'}")
        print(f"  bottom 10: {', '.join(tb[p])}")
    for a, b in itertools.combinations(runs, 2):
        print(f"\n{data(a)['name']} vs {data(b)['name']}: bottom 10 in common {len(set(tb[a]) & set(tb[b])) * 10}%")


main(sys.argv[1], sys.argv[2:])
