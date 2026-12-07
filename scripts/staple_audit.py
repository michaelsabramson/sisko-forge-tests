"""Static AI audit of the Commander staples (decks/staples.json) against Forge's card scripts.

Flags, per staple, the things that usually mean Forge's AI misplays or never uses a card:
  missing      - no Forge script with this name
  ai-removed   - AI:RemoveDeck:All (Forge says its AI can't play it) / Random (plays it poorly)
  no-ai        - an ability whose effect type maps to CannotPlayAi (never used)
  pay-or       - "unless you pay" choices the card's own controller makes (Sylvan Library style)
  optional     - optional triggers / "you may" choices (AI decides; often declined)
  attach-death - equipment/aura with a death payoff (Skullclamp family; covered by sisko.clamp)
  protect-all  - protection-only mass pump (Heroic Intervention family; covered by sisko.protHold)
  ailogic      - the script has hand-written AI hints (AILogic, AIPreference...): a good sign, listed for context
Usage: staple_audit.py <forge cardsfolder> <forge SpellApiToAi.java> [out prefix]"""
import json, os, re, sys, collections

folder, apimap = sys.argv[1], sys.argv[2]
out = sys.argv[3] if len(sys.argv) > 3 else "results/staple-audit"

cannot = set(re.findall(r'ApiType\.(\w+),\s*CannotPlayAi\.class', open(apimap).read()))
always = set(re.findall(r'ApiType\.(\w+),\s*AlwaysPlayAi\.class', open(apimap).read()))

index = {}
for root, _, files in os.walk(folder):
    for f in files:
        if not f.endswith('.txt'): continue
        p = os.path.join(root, f)
        with open(p, errors='ignore') as fh:
            for l in fh:
                if l.startswith('Name:'):
                    index.setdefault(l[5:].strip().lower(), p); break

def script(name):
    for n in (name, name.split(' // ')[0]):
        p = index.get(n.lower())
        if p: return open(p, errors='ignore').read()
    return None

def audit(text):
    f = collections.OrderedDict()
    if re.search(r'^AI:RemoveDeck:All', text, re.M): f['ai-removed'] = 'All'
    elif re.search(r'^AI:RemoveDeck:Random', text, re.M): f['ai-removed'] = 'Random'
    apis = set(re.findall(r'(?:AB|SP|DB)\$\s*(\w+)', text))
    bad = sorted(apis & cannot)
    if bad: f['no-ai'] = ','.join(bad)
    weak = sorted(apis & always)
    if weak: f['always'] = ','.join(weak)
    if re.search(r'UnlessCost\$', text) and re.search(r'UnlessPayer\$\s*(You|TriggeredPlayer|Controller)', text):
        f['pay-or'] = ','.join(sorted(set(re.findall(r'UnlessCost\$\s*([A-Za-z]+)', text))))
    if re.search(r'OptionalDecider\$\s*You|Optional\$\s*True|\| Optional\$', text): f['optional'] = 1
    if re.search(r'ValidCard\$[^|]*(EquippedBy|AttachedBy|EnchantedBy)', text) and 'Destination$ Graveyard' in text \
            and re.search(r'AddToughness\$\s*-', text): f['attach-death'] = 1
    if re.search(r'SP\$\s*PumpAll[^\n]*ValidCards\$\s*Permanent\.YouCtrl[^\n]*KW\$[^\n]*Indestructible', text): f['protect-all'] = 1
    if re.search(r'AILogic\$|AIPreference|SVar:AI|AIPlayDecision|NeedsToPlay', text): f['ailogic'] = 1
    return f

staples = json.load(open('decks/staples.json'))
rows = []
for s in staples:
    t = script(s['name'])
    f = audit(t) if t is not None else {'missing': 1}
    rows.append({**s, 'flags': f})
json.dump(rows, open(out + '.json', 'w'), indent=0)

def count(k, v=None):
    return sum(1 for r in rows if k in r['flags'] and (v is None or r['flags'][k] == v))
nl = [r for r in rows if not r['land']]
lines = [f"# Staple AI audit (static)", "",
         f"{len(rows)} most-played commander cards ({len(nl)} nonland), checked against Forge's card scripts.", "",
         "| Flag | Cards | Meaning |", "|---|---|---|",
         f"| missing | {count('missing')} | no Forge script |",
         f"| ai-removed All | {count('ai-removed','All')} | Forge's own note: AI can't play it |",
         f"| ai-removed Random | {count('ai-removed','Random')} | Forge's own note: AI plays it poorly |",
         f"| no-ai | {count('no-ai')} | an ability the AI never uses |",
         f"| pay-or | {count('pay-or')} | 'unless you pay' choice for its controller |",
         f"| optional | {count('optional')} | optional trigger / may-choice |",
         f"| attach-death | {count('attach-death')} | Skullclamp family (fixed by sisko.clamp) |",
         f"| protect-all | {count('protect-all')} | Heroic Intervention family (fixed by sisko.protHold) |",
         f"| ailogic | {count('ailogic')} | has hand-written AI hints |", ""]
for flag, title in [('missing', 'Missing from Forge'), ('ai-removed', 'Forge marks the AI as unable / poor'),
                    ('no-ai', 'Abilities the AI never uses'), ('pay-or', '"Unless you pay" choices'),
                    ('attach-death', 'Skullclamp family'), ('protect-all', 'Heroic Intervention family')]:
    hits = [r for r in rows if flag in r['flags']]
    lines += [f"## {title} ({len(hits)})", "", "| Popularity rank | Card | Type | Detail |", "|---|---|---|---|"]
    for r in hits[:200]:
        lines.append(f"| {r['rank']} | {r['name']} | {r['type']} | {r['flags'][flag]} |")
    lines.append("")
open(out + '.md', 'w').write("\n".join(lines))
print("\n".join(lines[:16]))
