"""Equipment diagnostics (EQUIP / EQUIPCHK / EQUIPFIRE lines, -Dsisko.equipLog=<card name>): how the AI uses a piece of
equipment such as Helm of the Host.
  combats       beginnings of combat on its controller's turn with the equipment on the battlefield
  equipped      of those, how often it was attached, and to what
  idle w/ mana  not attached although 5+ lands were untapped (a turn the equip cost was plausibly affordable)
  equips        every attach, by target and by phase
  fires         resolved triggers of the equipment (Helm: token copies made)
    python3 bench/equip.py out
"""
import collections, glob, sys
rows = collections.defaultdict(list)
for f in glob.glob((sys.argv[1] if len(sys.argv) > 1 else 'out') + '/**/b*_*.log', recursive=True):
    for l in open(f, errors='ignore'):
        for tag in ('EQUIP ', 'EQUIPCHK ', 'EQUIPFIRE '):
            if l.startswith(tag):
                rows[tag.strip()].append(dict(kv.split('=', 1) for kv in l.split()[1:] if '=' in kv))
chk, eq, fire = rows['EQUIPCHK'], rows['EQUIP'], rows['EQUIPFIRE']
print('## Equipment use\n')
if not chk and not eq:
    print('No equipment lines.'); sys.exit()
for card in sorted({r['card'] for r in chk + eq}):
    c = [r for r in chk if r['card'] == card]; e = [r for r in eq if r['card'] == card]; fi = [r for r in fire if r['card'] == card]
    on = collections.Counter(r['on'] for r in c)
    idle = sum(1 for r in c if r['on'] == 'none' and int(r.get('untapped', 0)) >= 5)
    print(f'### {card}\n\n- beginnings of combat with it on the battlefield: {len(c)}; attached at that moment: '
          f'{len(c) - on["none"]} ({100 * (len(c) - on["none"]) / max(1, len(c)):.0f}%)')
    print(f'- not attached with 5+ untapped lands: {idle} ({100 * idle / max(1, len(c)):.0f}% of those combats)')
    print(f'- triggers resolved (copies made, for Helm): {len(fi)}\n')
    print('| Attached to at combat | Times |\n|---|---|')
    for k, n in on.most_common(10): print(f'| {k} | {n} |')
    print('\n| Equipped to | Times | | Phase of the equip | Times |\n|---|---|---|---|---|')
    tg = collections.Counter(r['target'] for r in e).most_common(10); ph = collections.Counter(r['phase'] for r in e).most_common(10)
    for i in range(max(len(tg), len(ph))):
        a = tg[i] if i < len(tg) else ('', ''); b = ph[i] if i < len(ph) else ('', '')
        print(f'| {a[0]} | {a[1]} | | {b[0]} | {b[1]} |')
    print()
