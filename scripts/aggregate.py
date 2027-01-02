import glob, json, math, re, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cache
import pace

PEEK = bool(os.environ.get("PEEK"))
req = json.load(open('tests/request.json')); arms = req['arms']
# private runs (the priors database): full results only in the private backend repo; the public repo gets a stub
PRIV = bool(req.get('private') or req.get('record_all') or any(str(a.get('deck', '')).startswith(('DB-', 'EDH-', 'TD-', 'SYN-', 'ARC-')) for a in arms))
new = [[0, 0] for _ in arms]   # wins, games played in this run
crashes = [0 for _ in arms]   # games the engine crashed in: left out (no result)
adjwin = [0.0 for _ in arms]   # seat/opponents adjustment to each arm's wins (Rank card comparisons only)
armpace = [[] for _ in arms]   # natural lists (nothing dealt early): (won, round, stall) per game, for each list's win curve
stl = [[0, 0] for _ in arms]   # this run: games cut off at the time limit (stalls), clean wins (won with nobody else alive)
speed = [[0, 0] for _ in arms]   # games, total game milliseconds (per process, so games per process-minute)
usage_rows = None
usage = {}                     # usage runs: card -> how the AI handled it
seen = {}                      # audit: card -> [games where it was seen at any point (SEEN line; else the first 10 cards), wins in those games]
side = [[{}, 0, 0] for _ in arms]   # other modes, per arm: same card tallies, games and wins with a logged opening (feeds the Rank)
tops = []                      # audit: (first 10 cards, won) per game, for the land curve
early_g = {}                   # tail Rank: card -> [games dealt it early, wins, games where it was among the first 10, wins]
forced_g = {}                  # adaptive Rank: card -> [games where the plan forced it into the opening hand, wins]
partally = {"games": 0, "seats": 0, "won": [0] * len(pace.ROUNDS), "rounds": pace.ROUNDS}   # opponents' wins by round (for the pool's par line)
cutoffs = {"opp": {}, "alive": {}, "me_alive": 0, "n": 0, "life": [], "why": {}, "opp_why": {}, "ms": []}   # round-cap draws: who/what was left
allrecs = []                   # record_all: every game with every seat (pod, winner, round, each seat's shares, kept hand, cards seen)
usep = {}                      # record_all: this game's USEP lines (cards cast/played, ability activations)
handp, seenp = {}, {}          # record_all: this game's HANDP / SEENP lines, by player
dealp = {}                     # record_all: DEALP lines (deck order before the deal, Dec 30, 2026)
openm = {}                     # per arm: untapped mana sources at the end of the tested deck's own turns (HOLD lines, -Dsisko.stateLog), Dec 30, 2026
ansuse = {}                    # per arm: counterspell use by the tested deck (CTR/CTRO lines), Dec 30, 2026
gamerecs = []                  # audit: [seed, game number, won, cards seen] per game (cache/games/, for slot-test replays)
boards = {}                    # largest-board bucket -> [games, wall ms] (GSTAT lines)
adjrec = []                    # audit: (seat, opponents, result, arm, cards tallied) per game, for the seat/opponents adjustment
import adjust
paced = []                     # audit: (won, round, stall) per game, for the speed curve (scripts/pace.py)
import pace
pgames = [dict() for _ in arms]   # paired games: (pair index, game number) -> result, per list
for f in glob.glob('out/**/arm*_*.log', recursive=True):
    i = int(re.match(r'arm(\d+)_', os.path.basename(f)).group(1)); me = arms[i].get('play_as') or arms[i]['deck']; top = None; fc = None; ec = None; anyset = None; handl = None; libl = None; ctrl = []; deall = None
    # paired games: this process's pair index (scripts/dispatch.py "pairk", by runner slot)
    _pk = re.match(r'arm\d+_(\d+)\.log$', os.path.basename(f))
    pkey = req['pairk'][int(_pk.group(1))] if req.get('paired') and _pk and int(_pk.group(1)) < len(req.get('pairk', [])) else None
    # Rank games are kept one by one (seed, game number, result, cards seen) so slot tests can replay them: a batch's seed
    # is the request's seedbase + its shard number (+100000 per relaunch), as scripts/shard.sh sets it
    _sm = re.match(r'arm\d+_(\d+)(?:r(\d+))?\.log$', os.path.basename(f))
    gseed = (int(req.get('seedbase', 7000)) + int(_sm.group(1)) + 100000 * int(_sm.group(2) or 0)) if _sm else None
    pod = []; handp, seenp, usep, dealp = {}, {}, {}, {}; seat6 = []
    for l in open(f, errors='ignore'):
        if l.startswith('POD '): pod = [x.strip() for x in l[4:].strip().strip('[]').split(',')]
        if l.startswith('FORCE '): fc = l[6:].rstrip('\n'); continue
        if l.startswith('EARLY '): ec = l[6:].rstrip('\n'); continue
        if l.startswith('TOP '): topl = l[4:].rstrip('\n').split('|'); top = set(topl); continue
        # Rank: every card of the deck seen at any point in the game (kept hand, drawn, tutored, cast or put into play)
        if l.startswith('HANDP\t'): x_ = l.rstrip('\n').split('\t'); handp[x_[1]] = x_[2:]; continue
        if l.startswith('DEALP\t'): x_ = l.rstrip('\n').split('\t'); dealp[x_[1]] = x_[2:]; continue
        # board-model refit (Jan 1, 2027): every live seat's seat-model inputs at the end of each round
        if l.startswith('SEAT6\t'):
            x_ = l.rstrip('\n').split('\t')
            try: seat6.append([int(x_[1]), x_[2], [float(v_) for v_ in x_[3].split(',')]])
            except (ValueError, IndexError): pass
            continue
        if l.startswith('USEP\t'):
            x_ = l.rstrip('\n').split('\t'); u_ = {}
            for e_ in x_[2:]:
                p_ = e_.rsplit('~', 2)
                if len(p_) == 3: u_[p_[0]] = [None if p_[1] == '-' else int(p_[1]), int(p_[2])]
            usep[x_[1]] = u_; continue
        if l.startswith('SEENP\t'): x_ = l.rstrip('\n').split('\t'); seenp[x_[1]] = sorted({e.rsplit('~', 1)[0] for e in x_[2:]} - {''}); continue
        if l.startswith('PLACE ') and allrecs and allrecs[-1].get('_f') == f and 'place' not in allrecs[-1]:
            allrecs[-1]['place'] = l[6:].split(); continue
        if l.startswith('HAND\t'): handl = l.rstrip('\n').split('\t')[1:]; continue   # Rank: the kept opening hand
        if l.startswith('LIB\t'): libl = l.rstrip('\n').split('\t')[1:]; continue   # Rank: the library order then, top first ('-' = not ranked)
        if l.startswith('DEAL\t'): deall = l.rstrip('\n').split('\t')[1:]; continue
        if l.startswith('HOLD\t'):
            x_ = l.rstrip('\n').split('\t')
            if len(x_) > 3 and x_[2] == me:
                for f_ in x_[3:]:
                    p_ = f_.split(' ')
                    if p_[0] == me and len(p_) > 1 and p_[1].isdigit():
                        om = openm.setdefault(i, [0, 0, 0]); om[0] += 1; om[1] += int(p_[1]); om[2] += int(p_[1]) >= 3
            continue   # Rank: the library order before the opening hand was dealt (Dec 30, 2026)
        if l.startswith('CTR'): ctrl.append(l.rstrip('\n').split('\t')); continue
        if l.startswith('STAKES ' + me + ' ') and (req.get('keep_stakes') or 'sisko.stakes.trace=true' in (arms[i].get('flags') or '')): ctrl.append(['STAKES', l.rstrip('\n')[7 + len(me) + 1:]]); continue   # counter diagnostic (Dec 30, 2026): the tested deck's answer decisions, with -Dsisko.stakes.trace   # Rank: counterspell casts (CTR) and chances (CTRO), Dec 28, 2026
        if l.startswith('SEEN\t'): anyset = {e.rsplit('~', 1)[0] for e in l.rstrip('\n').split('\t')[1:]} - {''}; continue   # '' = a face-down card
        if l.startswith('USE\t'):
            for ent in l.rstrip('\n').split('\t')[1:]:
                if ent.count('~') < 5: break   # -Dsisko.stateLog prints its own USE lines (turn, player, spell): not usage (Dec 30, 2026)
                nm, first, held, cast, cturn, inhand = ent.rsplit('~', 5)
                u = usage.setdefault(nm, {"games": 0, "cast": 0, "held": [], "stuck": 0, "inhand": 0})
                u["games"] += 1; u["cast"] += int(cast); u["inhand"] += int(inhand)
                if int(cast): u["held"].append(int(held))
                elif int(held) >= 3: u["stuck"] += 1
            continue
        if l.startswith('GSTAT\t'):   # per game: wall ms, largest board (permanents, creatures), most stack items (runner/Run.java)
            try:
                _, _, ms_, pm_, cr_, st_ = l.rstrip('\n').split('\t')[:6]
                b_ = '0-40' if int(pm_) <= 40 else '41-80' if int(pm_) <= 80 else '81-120' if int(pm_) <= 120 else '121+'
                e_ = boards.setdefault(b_, [0, 0]); e_[0] += 1; e_[1] += int(ms_)
                if allrecs and allrecs[-1].get('_f') == f and 'ms' not in allrecs[-1]:
                    allrecs[-1].update({'ms': int(ms_), 'perm': int(pm_), 'crt': int(cr_), 'stack': int(st_)})
            except Exception:
                pass
            continue
        m = re.match(r'G\d+ winner=(\S+)', l)
        if m and m.group(1) == 'Crash' and not req.get('count_crashes'):
            # a game the engine crashed in has no result (Dec 30, 2026, user OK): it used to count as a loss for the tested
            # deck, which pulled win rates down and penalized cards whose own bugs crashed games (Panharmonicon)
            crashes[i] += 1
            top = None; fc = None; ec = None; anyset = None; handp, seenp, usep, dealp = {}, {}, {}, {}; handl = None; libl = None; ctrl = []; deall = None
            continue
        if m:
            so_ = adjust.seat_and_opps(l, me) if arms[i]['card'] == '@audit' else None
            t = re.search(r' (\d+)ms', l)
            if t: speed[i][0] += 1; speed[i][1] += int(t.group(1)); cutoffs["ms"].append(int(t.group(1)))
            won = m.group(1) == me
            for o in pod[1:]: cutoffs["opp"].setdefault(o, [0, 0])[0] += 1
            # par: how fast the opponents win (the average opponent's share of games won by each round), from this run's games
            if pod:
                partally["games"] += 1; partally["seats"] += len(pod) - 1
                if m.group(1) in pod[1:]:
                    pw = pace.game(l, m.group(1))
                    if pw and pw[0]:
                        for k_, b_ in enumerate(pace.ROUNDS):
                            if pw[1] < b_ + 1: partally["won"][k_] += 1
            if m.group(1) == 'Draw' and (req.get('round_cap') or req.get('game_timeout')):
                # a game cut off unfinished (time limit, or a round cap if one is set) is a draw shared by the players still in it
                alive = [p.split('=')[0] for p in l.split('ms', 1)[-1].split() if '=' in p and not p.endswith('x')
                         and p.split('=')[1].lstrip('-').isdigit() and int(p.split('=')[1]) > 0]
                won = 1 / len(alive) if me in alive else 0
                if not alive and pod:
                    # everyone lost at once: Forge's infinite-loop rule (CR 104.4b) drew the game for all players, so
                    # it's an even split of the table, not a loss
                    won = 1 / len(pod)
                # cut-off diagnostics: which opponents were at the table, how many players were left, their life
                for o in pod[1:]: cutoffs["opp"].setdefault(o, [0, 0])[1] += 1
                cutoffs["alive"][len(alive)] = cutoffs["alive"].get(len(alive), 0) + 1
                ms_ = int(t.group(1)) if t else 0; rd_ = re.search(r'\(round ([\d.]+)\)', l)
                why = "loop" if not alive else "time" if ms_ >= 0.98 * 1000 * float(req.get('game_timeout') or 240) else \
                      "cap" if rd_ and req.get('round_cap') and float(rd_.group(1)) >= float(req['round_cap']) else "other"
                cutoffs["why"][why] = cutoffs["why"].get(why, 0) + 1
                for o in pod[1:]: cutoffs["opp_why"].setdefault(o, {}).setdefault(why, 0); cutoffs["opp_why"][o][why] += 1
                cutoffs["me_alive"] += me in alive; cutoffs["n"] += 1
                for p_ in l.split('ms', 1)[-1].split():
                    if '=' in p_ and not p_.endswith('x') and p_.split('=')[1].lstrip('-').isdigit():
                        cutoffs["life"].append(int(p_.split('=')[1]))
            if arms[i]['card'] == '@audit' and top is None: top = None; fc = None; ec = None; anyset = None; continue   # no draw log: skip the game for audits
            if arms[i]['card'] == '@audit' and ec:
                # tail Rank, targeted game: the card was dealt among the first 10 cards. It only counts for that card's own
                # "seen early" side, so every other card's comparison (and the headline win rate) stays on normal games
                e = early_g.setdefault(ec, [0, 0, 0, 0]); e[0] += 1; e[1] += won
                if ec in top: e[2] += 1; e[3] += won
                top = None; fc = None; ec = None; anyset = None; continue
            if arms[i]['card'] == '@audit' and fc:
                # adaptive Rank, targeted game: the forced card's result goes to its verdict and the game is left out of
                # that card's own comparison; every other card in the opening counts normally
                e = forced_g.setdefault(fc, [0, 0]); e[0] += 1; e[1] += won
                new[i][1] += 1; new[i][0] += won
                for c in (anyset if anyset is not None else top) - {fc}: e = seen.setdefault(c, [0, 0]); e[0] += 1; e[1] += won
                if so_: adjrec.append((so_[0], so_[1], won, i, tuple((anyset if anyset is not None else top) - {fc})))
                top = None; fc = None; anyset = None; continue
            if (req.get('record_all') or req.get('feed_db')) and pod:   # feed_db: Rankings add their games to the database
                # every seat's share of the win: 1 for the winner; a game cut off unfinished is split by the players still in it
                alive_ = [p_.split('=')[0] for p_ in l.split('ms', 1)[-1].split() if '=' in p_ and not p_.endswith('x')
                          and p_.split('=')[1].lstrip('-').isdigit() and int(p_.split('=')[1]) > 0]
                w_ = m.group(1)
                shares_ = {d_: (1.0 if d_ == w_ else 0.0) for d_ in pod} if w_ in pod else \
                          {d_: (1 / len(alive_) if d_ in alive_ else 0.0) for d_ in pod} if alive_ else {d_: 1 / len(pod) for d_ in pod}
                rd_ = re.search(r'\(round ([\d.]+)\)', l); gm_ = re.match(r'G(\d+) ', l)
                allrecs.append({"_f": f, "seed": gseed, "g": int(gm_.group(1)) - 1 if gm_ else None, "arm": i, "pod": pod,
                                "winner": w_, "round": float(rd_.group(1)) if rd_ else None, "shares": shares_,
                                "hand": {d_: handp.get(d_, []) for d_ in pod}, "seen": {d_: seenp.get(d_, []) for d_ in pod},
                                **({"deal": {d_: dealp[d_] for d_ in pod if d_ in dealp}} if dealp else {}),
                                **({"use": {d_: usep.get(d_, {}) for d_ in pod}} if usep else {}),
                                **({"seat6": seat6} if seat6 else {})})
            handp, seenp, usep, dealp = {}, {}, {}, {}; seat6 = []
            if arms[i]['card'] == '@audit':
                pg = pace.game(l, me)
                if pg: paced.append(pg)
            new[i][1] += 1; new[i][0] += won
            if pkey is not None and pkey >= 0:
                gm_ = re.match(r'G(\d+) ', l)
                if gm_: pgames[i][(pkey, int(gm_.group(1)))] = won
            pg2 = pace.game(l, me)
            if pg2: stl[i][0] += pg2[2]; stl[i][1] += pg2[0]
            if pg2 and arms[i]['card'] == '': armpace[i].append(pg2)
            if top is not None and arms[i]['card'] != '@audit':
                sd = side[i]; sd[1] += 1; sd[2] += won
                for c in top: e = sd[0].setdefault(c, [0, 0]); e[0] += 1; e[1] += won
            if arms[i]['card'] == '@audit' and i == 0 and anyset is not None and gseed is not None:
                gm = re.match(r'G(\d+) ', l)
                if gm: gamerecs.append([gseed, int(gm.group(1)) - 1, round(won, 4), sorted(anyset), handl or []] + ([libl or [], ctrl] + ([deall] if deall else []) if (libl or ctrl or deall) else []))   # the log counts games from 1; [5] = library order (Dec 28, 2026)
            if ctrl and re.match(r'G\d+ winner=', l):   # answer use (user, Dec 30: "counter usage will increase ... stuck with the paid")
                au = ansuse.setdefault(i, {"games": 0, "free": 0, "paid": 0, "free_games": 0, "stuck": 0})
                au["games"] += 1
                casts = [x for x in ctrl if x[0] == 'CTR' and len(x) > 7]; offs = [x for x in ctrl if x[0] == 'CTRO']
                fr = [int(x[1]) for x in casts if x[7] == 'free']; pd = [int(x[1]) for x in casts if x[7] == 'paid']
                au["free"] += len(fr); au["paid"] += len(pd)
                if fr:
                    au["free_games"] += 1; t0 = min(fr)
                    if any(int(x[1]) > t0 for x in offs) and not any(t > t0 for t in pd): au["stuck"] += 1
            handl = None; libl = None; ctrl = []; deall = None
            if top is not None:
                for c in (anyset if anyset is not None and arms[i]['card'] == '@audit' else top): e = seen.setdefault(c, [0, 0]); e[0] += 1; e[1] += won
                if arms[i]['card'] == '@audit': tops.append((topl, won))
                if so_: adjrec.append((so_[0], so_[1], won, i, tuple(anyset if anyset is not None else top)))
            top = None; fc = None; ec = None; anyset = None
# Seat-and-opponents adjustment (2026-12-25, user OK; scripts/adjust.py): each Rank game's result is corrected for its
# seat and opponents before the card comparisons, so card values carry less luck and reach the target range with ~8-9%
# fewer games. The headline win rate stays the raw one. Off with "adjust": false in the request.
adj_info = None
if adjrec and req.get('mode') == 'audit' and req.get('adjust', True):
    dl_, ratio_ = adjust.deltas([(a_, b_, y_) for a_, b_, y_, _, _ in adjrec])
    if ratio_ < 1.0:
        for (a_, b_, y_, i_, cs_), d_ in zip(adjrec, dl_):
            adjwin[i_] += d_
            for c in cs_: seen[c][1] += d_
        adj_info = {"games": len(adjrec), "ratio": round(ratio_, 4)}
        print(f"seat/opponents adjustment: {len(adjrec)} games, variance x{ratio_:.3f}")
# totals include games reused from the cache (recorded in the request when the run was dispatched)
res = [[new[i][0] + a.get('prior_wins', 0), new[i][1] + a.get('prior_games', 0)] for i, a in enumerate(arms)]
if PEEK and sum(g for _, g in new) == 0:
    # early read requested before the runners saved any games: nothing to report yet
    print("no games saved yet; skipping early read"); sys.exit(0)

def p(i): w, n = res[i]; return w / max(1, n), n
intro = ("Natural draws: nothing forced into the opening hand; every card is scored from the hands and draws it actually came up in." if req.get('mode') == 'audit'
         else "Same list piloted by different Forge AI profiles (opponents on Default), nothing forced into the opening hand." if req.get('mode') == 'pilot'
         else "Whole lists compared, nothing forced into the opening hand." if req.get('mode') == 'decks'
         else ("Natural draws: nothing forced into the opening hand; each new card is dealt where the card it replaces would have been, and the AI keeps or mulligans its real hand." + (" Paired games: every list played the same games." if req.get('paired') else "")) if req.get('natural')
         else "Package swap: each game forces one card of the package (or of the cards it replaces) into the opening hand, rotating through them." if req.get('mode') == 'package'
         else f"Swapped card forced into opening hand (band {req.get('band', 0)}).")
reused = sum(a.get('prior_games', 0) for a in arms)
if req.get('profile'): intro += (f" Every player on Forge's {req['profile']} AI." if req.get('opp_profile') == req['profile'] else f" Tested lists piloted by Forge's {req['profile']} AI (opponents on {req.get('opp_profile', 'Default')})." )
t = [f"# {req['name']}\n\n{intro} Same opponents for every list."
     + (f" {reused:,} games reused from earlier runs with identical settings." if reused else "") + "\n",
     "| List | Card | Games | Wins | Win rate | Reused |", "|---|---|---|---|---|---|"]
for i, a in enumerate(arms):
    pi, n = p(i)
    t.append(f"| {a['deck']} | {a.get('label') or a['card']} | {n} | {res[i][0]} | {100*pi:.1f}% | {a.get('prior_games', 0)} |")
pairs = req.get('compare') or [[0, i] for i in range(1, len(arms))]
t.append("\nGaps (95% interval):\n")
lab = lambda a: a.get('label') or a['card'] or a['deck']
settled = bool(pairs)   # early stop: every gap clear of zero at 99%
paired_gaps = {}
def paired_gap(b, i):
    # paired games: the mean of the per-game differences over the games both lists played (same seed and game number)
    ks = [k for k in pgames[i] if k in pgames[b]]
    if len(ks) < 30: return None
    ds = [pgames[i][k] - pgames[b][k] for k in ks]; m = sum(ds) / len(ds)
    v = sum((x - m) ** 2 for x in ds) / (len(ds) - 1)
    same = sum(1 for k in ks if pgames[i][k] == pgames[b][k])
    return m, math.sqrt(v / len(ds)), len(ks), same
for b, i in pairs:
    p0, n0 = p(b); pi, n = p(i); se = math.sqrt(p0*(1-p0)/max(1, n0) + pi*(1-pi)/max(1, n))
    pg_ = paired_gap(b, i) if req.get('paired') else None
    if pg_:
        d_, se_, n_, same_ = pg_
        paired_gaps[f"{b},{i}"] = {"diff": round(100 * d_, 3), "ci": round(196 * se_, 3), "games": n_, "same": same_, "unpaired_ci": round(196 * se, 3)}
        t.append(f"- **{lab(arms[i])} vs {lab(arms[b])}: {100*d_:+.1f} ± {196*se_:.1f} points** (paired over {n_:,} games both lists played;"
                 f" {100*same_/n_:.0f}% came out the same for both; unpaired the range would be ± {196*se:.1f})")
        settled = settled and abs(d_) > 2.576 * se_
        swapped_ = [x for x in (arms[i].get('swap'), arms[b].get('swap')) if x and x.get('out') != x.get('in')]
        if swapped_ and n_ >= 200 and same_ == n_:
            # Dec 28, 2026: a changed list that never once changes a result means the change wasn't played (the slot map
            # was dropped before the fix that day): don't trust or stop on it
            t.append("  - ⚠️ Every paired game came out the same for both lists: the change may not have been played. Check before trusting this gap.")
            settled = False
        continue
    t.append(f"- **{lab(arms[i])} vs {lab(arms[b])}: {100*(pi-p0):+.1f} ± {196*se:.1f} points**")
    settled = settled and abs(pi - p0) > 2.576 * se
tail_rows = None
if req.get('mode') == 'tail':
    # tail check: each card vs the typical reference card; done when every card's verdict is settled (scripts/tail.py)
    import tail as tailmod
    m = req.get('tail', {}).get('margin', 2.0); po = req.get('tail', {}).get('p_outlier', {}); tail_rows = []
    for b, i in pairs:
        p0, n0 = p(b); pi, n = p(i); se = math.sqrt(p0*(1-p0)/max(1, n0) + pi*(1-pi)/max(1, n))
        v = tailmod.verdict(100*(pi-p0), 100*se, m)
        tail_rows.append({"card": arms[i]['card'], "gap": round(100*(pi-p0), 2), "ci": round(196*se, 2), "verdict": v,
                          **({"p_outlier": po[arms[i]['card']]} if arms[i]['card'] in po else {})})
    settled = all(r['verdict'] in tailmod.SETTLED for r in tail_rows)
    t.append(f"\nTail check: each card forced into the opening hand vs a typical card ({arms[0]['card']}). The Rank's outlier line sits {m:.1f} points below a typical card.\n")
    t.append("| Card | Rank's chance it's an outlier | Gap vs typical card | ± (95%) | Verdict |"); t.append("|---|---|---|---|---|")
    for r in tail_rows:
        t.append(f"| {r['card']} | {round(100*r['p_outlier']) if 'p_outlier' in r else '-'}% | {r['gap']:+.1f} | {r['ci']:.1f} | {tailmod.LABEL[r['verdict']]} |")
# slot tests stop early once the answer is settled: every gap clear at 99% (stricter than the 95% shown, because the run
# is checked several times) and every arm at least a quarter of its planned games in. The early read leaves stop.flag;
# peek.yml turns it into the ref refs/stop/<run>, which the runners watch for.
# Dec 27, 2026 (user OK): a stop needs the answer settled at two early reads in a row and every arm at least half its
# planned games in (was one read and a quarter). One read stopped the Sisko package test on a lucky high: +5.9 +/- 4.1
# at the read, +3.2 +/- 3.5 once the games still being played were in, while the report said the gap was clear.
STOPPED = bool(os.environ.get("STOPPED"))
SWAP_RUN = os.environ.get('RANK_RUN') if PEEK else os.environ.get('GITHUB_RUN_ID')
def last_read():
    # this run's previous early read (its data block): from this checkout, else from main (the final tally's checkout
    # is the run's own commit, which predates its early reads)
    def parse(txt):
        m_ = re.search(r'<!-- data (\{.*\}) -->', txt or '')
        try: d_ = json.loads(m_.group(1)) if m_ else {}
        except ValueError: d_ = {}
        return d_ if SWAP_RUN and d_.get('swap_run') == SWAP_RUN else {}
    try: d_ = parse(open(f"results/{req['name']}_peek.md").read())
    except OSError: d_ = {}
    if not d_ and not PEEK:
        try:
            subprocess.run(["git", "fetch", "-q", "--depth=1", "origin", "main"], capture_output=True, timeout=60)
            d_ = parse(subprocess.run(["git", "show", f"origin/main:results/{req['name']}_peek.md"], capture_output=True, text=True, timeout=30).stdout)
        except Exception: d_ = {}
    return d_
prev_read = last_read() if (PEEK or STOPPED) and req.get('mode') != 'audit' else {}
games_now = sum(r[1] for r in res)
stop_read = prev_read.get('stop_read')
if PEEK and req.get('earlystop') and settled and prev_read.get('settled_read') and all(new[i][1] >= 0.5 * a.get('target_new', 0) for i, a in enumerate(arms)):
    open('stop.flag', 'w').write('1'); print("settled at two reads in a row: asking the runners to stop")
    stop_read = {"games": games_now}
if STOPPED and req.get('mode') != 'audit':
    share = 100*sum(new[i][1] for i in range(len(arms)))/max(1, sum(a.get('target_new', 0) for a in arms))
    at = f" at {stop_read['games']:,} games" if stop_read else ""
    if settled:
        t[0] += (f"\nStopped early{at}: the gap was clear at 99% confidence at two early reads in a row, and it still is with all"
                 f" {games_now:,} games in ({share:.0f}% of the planned run)."
                 + (" Every card's verdict is settled." if tail_rows is not None else " The winner is settled; the size of the gap is less precise than a full run.") + "\n")
    else:
        t[0] += (f"\nStopped early{at}, when the gap looked clear at 99% confidence. With all {games_now:,} games in ({share:.0f}% of the"
                 f" planned run), it no longer is: the games played after the stop pulled it back. Treat the winner as likely, not settled.\n")
audit = None
if req.get('mode') == 'audit':
    # every card: win rate when it was in the kept hand or the next 3 draws, vs games where it wasn't
    a0 = arms[0]; prior = cache.load().get(a0.get('key'), {}).get('cards', {})
    cards = {k: [v[0], v[1]] for k, v in prior.items() if k}   # '' was a face-down card in early any-time Ranks
    for k, v in seen.items(): e = cards.setdefault(k, [0, 0]); e[0] += v[0]; e[1] += v[1]
    W, N = res[0]; WA = W + adjwin[0]; rows = []; excl = {k: list(v) for k, v in cache.load().get(a0.get('key'), {}).get('excl', {}).items()}
    for k, (g_, w_) in forced_g.items(): e = excl.setdefault(k, [0, 0]); e[0] += g_; e[1] += w_
    # the adjustment's variance ratio covers this run's games; games reused from the cache count at full variance
    VR = 1.0 if not adj_info else (adj_info["games"] * adj_info["ratio"] + max(0, N - adj_info["games"])) / max(1, N)
    for k, (n1, w1) in cards.items():
        xn, xw = excl.get(k, [0, 0])   # slot-test games where this card was forced into the hand
        n0, w0 = N - xn - n1, WA - xw - w1
        if n1 < 30 or n0 < 30: continue
        p1, p0 = w1 / n1, w0 / n0
        q1, q0 = min(1.0, max(0.0, p1)), min(1.0, max(0.0, p0))
        se = math.sqrt((q1 * (1 - q1) / n1 + q0 * (1 - q0) / n0) * VR)
        rows.append({"card": k, "seen": n1, "wins": w1, "diff": round(100 * (p1 - p0), 2), "ci": round(196 * se, 2)})
    # against the deck's average card: seeing a card at any point goes with longer games, an offset every card shares
    if rows:
        mean = sum(r["diff"] for r in rows) / len(rows)
        for r in rows: r["diff"] = round(r["diff"] - mean, 2)
    import cardprior   # Dec 28, 2026: functional cards' database prior, behind a switch (config/rank.json), off by default
    prior_note = cardprior.apply(rows)
    rows.sort(key=lambda r: r["diff"])
    for r in rows: r["wins"] = round(r["wins"], 3)
    audit = {"cards": rows, "tallies": cards, "excl": excl, **({"adjusted": adj_info} if adj_info else {}), **({"card_prior": prior_note} if prior_note else {})}
    # mid-run tutor calibration: an early read of a Rank hands the running games its card values so far
    # (calib/<deck>.json -> peek.yml -> refs/calib/<run>/<n> -> shard.sh -> -Dsisko.tutorValuesLive); a new deck's tutors
    # then pick by this deck's own values instead of the default choice. Cards need 30+ games seen either way (above).
    # Jan 2, 2027 (user: 'Do it'): a deck with a saved snapshot (decks/values/<deck>.json) keeps it for the whole Rank, so
    # every game of the Rank uses one tutor policy (the replay check found a new deck's Rank mixing default tutor picks in
    # its first ~20 games per process, 14.6% won, with calibrated picks later, ~16.6%)
    _snap = os.path.exists(f"decks/values/{arms[0]['deck']}.json")
    if PEEK and rows and req.get('mode') == 'audit' and not _snap:
        os.makedirs('calib', exist_ok=True)
        json.dump({r["card"]: r["diff"] for r in rows}, open(f"calib/{arms[0]['deck']}.json", "w"), indent=0)
    # ...and a finished Rank saves its card values as the deck's tutor snapshot, so later tests and Ranks of the deck tutor
    # the same way from the first game. Private decks (EDH-/TD-/SYN-/ARC-) never get a public file; replay checks and
    # other audit runs that aren't Ranks don't overwrite it.
    if (not PEEK and rows and req.get('mode') == 'audit' and not re.match(r'(EDH|TD|SYN|ARC)-', arms[0]['deck'])
            and 'ranking' in (str(req.get('name', '')) + str(req.get('title', ''))).lower() and not req.get('keep_values')):
        # written at exit: this run's cache keys (below) must still see the snapshot its games were played with
        import atexit
        # card values are private: the snapshot lives in the private backend (backend/values/<deck>.json, saved by
        # backend.sh save); decks/values/ is git-ignored here and only ever holds staged or decrypted copies
        def _save_values(d_=arms[0]['deck'], v_={r["card"]: r["diff"] for r in rows}):
            for dir_ in ('decks/values', 'backend/values') if os.path.isdir('backend') else ('decks/values',):
                os.makedirs(dir_, exist_ok=True)
                with open(f"{dir_}/{d_}.json", "w") as fh_:
                    json.dump(v_, fh_, indent=0)
            print(f"tutor values saved for {d_} ({len(v_)} cards){'' if os.path.isdir('backend') else ' (no backend: not kept)'}")
        atexit.register(_save_values)
    # Rank sized by precision: stop once the typical card's 95% range is within the target (req target_ci), with at
    # least a quarter of the planned games in. The plan is sized for the slowest decks (a card seen in 10% of games);
    # decks that see more of their cards get there sooner. The early read leaves stop.flag (see slot tests above).
    if rows and req.get('target_ci'):
        cis = sorted(r['ci'] for r in rows); med_ci = cis[len(cis) // 2]
        audit["median_ci"] = med_ci
        if PEEK and med_ci <= float(req['target_ci']) and new[0][1] >= 0.25 * arms[0].get('target_new', 0):
            open('stop.flag', 'w').write('1'); print(f"precision reached (typical card ±{med_ci:.2f}): asking the runners to stop")
        elif PEEK and new[0][1] > 0 and req.get('started'):
            # Projected stop (2026-12-06): early reads come every 5-10 minutes and take a few more to run, and in that time
            # a wide run plays thousands of games past the target (Norin 12: target ±2.0, stopped at ±1.62 = ~50% more
            # games than needed). A range shrinks with the square root of the games, so project when the target will be
            # reached at this run's pace and tell the runners that time (stopat.txt -> refs/stopat/<run>/<read>_<time>);
            # the next read refines it. Never before a quarter of the planned games, plus 5% margin.
            import calendar
            now_ = time.time(); t0 = calendar.timegm(time.strptime(req['started'], '%Y-%m-%dT%H:%M:%SZ'))
            rate = new[0][1] / max(60.0, now_ - t0)                       # this run's new games per second so far
            need = 1.05 * N * ((med_ci / float(req['target_ci'])) ** 2 - 1)  # more games until the typical card is in range
            need = max(need, 0.25 * arms[0].get('target_new', 0) - new[0][1])
            eta = now_ + need / rate
            if eta - now_ <= 30 * 60:   # only once it's close: early projections are rough, and each read replaces the last
                open('stopat.txt', 'w').write(str(int(eta)))
                print(f"precision ±{float(req['target_ci']):.1f} projected in {(eta - now_) / 60:.0f} min (typical card ±{med_ci:.2f} now)")
        if STOPPED:
            t[0] += f"\nStopped once the typical card's range reached ±{med_ci:.1f} points (target ±{float(req['target_ci']):.1f}), after {N:,} games.\n"

    # land curve: win rate by lands in the first 10 cards, basics counted by copies (scripts/landcurve.py)
    import landcurve
    prior_l = cache.load().get(a0.get('key'), {}).get('lands', {})
    L = landcurve.land_names({n for tl, _ in tops for n in tl} | set(cards))
    if L is not None:
        lt = landcurve.tally(tops, L, {k: list(v) for k, v in prior_l.items()})
        audit["land_tallies"] = lt; audit["lands"] = landcurve.summarize(lt)
    prior_p = cache.load().get(a0.get('key'), {}).get('pace')
    pt = pace.tally(paced, pace.prior(prior_p))   # an older tally on other rounds is not mixed in
    audit["pace_tallies"] = pt; audit["pace"] = pace.summarize(pt)
    t.append(f"\nDeck audit: {N:,} games, {100*W/max(1,N):.1f}% wins. Each card's change in win rate when it was seen at any point in the game (kept opening hand, drawn, tutored, cast or put into play), vs games where it never was, shown against the deck's average card (weakest first):\n")
    if adj_info: t.append(f"Card values are corrected for each game's seat and opponents ({adj_info['games']:,} games; ranges {100 * (1 - VR ** 0.5):.0f}% narrower).\n")
    t.append("| Card | Games seen | Win rate seen | Change | ± |"); t.append("|---|---|---|---|---|")
    for r in rows: t.append(f"| {r['card']} | {r['seen']} | {100*r['wins']/r['seen']:.1f}% | {r['diff']:+.1f} | {r['ci']:.1f} |")
if usage:
    rows = []
    for nm, u in usage.items():
        if u["games"] < 20: continue
        h = sorted(u["held"]); med = h[len(h) // 2] if h else None
        rows.append((u["stuck"] / u["games"], nm, u["games"], u["cast"] / u["games"], med, u["stuck"] / u["games"]))
    rows.sort(reverse=True)
    t.append(f"\nCard usage: how the AI handled each spell it held. 'Stuck' = held 3+ turns with enough lands to cast it and never cast (colors not checked).\n")
    t.append("| Card | Games held | Cast rate | Median affordable turns before casting | Stuck |"); t.append("|---|---|---|---|---|")
    for _, nm, g, cr, med, st in rows: t.append(f"| {nm} | {g} | {100*cr:.0f}% | {med if med is not None else '-'} | {100*st:.0f}% |")
    usage_rows = [{"card": nm, "games": g, "cast": round(cr, 3), "median_wait": med, "stuck": round(st, 3)} for _, nm, g, cr, med, st in rows]
# how batch claiming went (claims.log per runner): claims made, retries after "slow down", batches played unclaimed
batching = None
logs = glob.glob('out/**/claims.log', recursive=True)
if logs:
    lines = [l for f in logs for l in open(f, errors='ignore')]
    batching = {"runners": len(logs), "claimed": sum('claimed' in l for l in lines),
                "retries": sum('attempt' in l for l in lines), "unclaimed": sum('without a claim' in l for l in lines)}
if req.get('mode') == 'audit' and req.get('tail_rank') and audit:
    # tail Rank: find the cards that drag the deck down, narrowing on a halving curve (below). Targeted games deal a
    # suspect into the first 10 cards, so its "seen early" side fills up fast; the "not seen" side stays on normal games.
    # Verdicts (99%): drag = surely below a typical card; fine = surely no more than TAIL_MARGIN below it; else open.
    TAIL_N0, TAIL_MAX, TAIL_MARGIN, TAIL_NATURAL = 1500, 12, 1.5, 0.25
    run_id = os.environ.get('RANK_RUN') or os.environ.get('GITHUB_RUN_ID', 'local'); pf = f"plans/{run_id}.json"
    W, N = res[0]; byc = {c['card']: c for c in audit["cards"]}
    diffs = sorted(c['diff'] for c in audit["cards"]); med = diffs[len(diffs) // 2] if diffs else 0.0
    trows = []
    import landcurve as _lc
    for c in audit["cards"]:
        k = c['card']; eg = early_g.get(k, [0, 0, 0, 0])
        if _lc.BASIC.match(k): continue   # basic lands: many copies, not a cut candidate
        n1, w1 = c['seen'] + eg[2], c['wins'] + eg[3]; n0, w0 = N - c['seen'], W - c['wins']
        if n1 < 30 or n0 < 30: continue
        p1, p0 = w1 / n1, w0 / n0; se = math.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
        d, ci = 100 * (p1 - p0), 196 * se; z = 2.576 * 100 * se   # verdicts at 99%: ~60 cards are checked, several times
        v = "drag" if d + z < med else "fine" if d - z > med - TAIL_MARGIN else "open"
        if v == "drag" and eg[2] < 150: v = "open"   # a drag is only called once targeted games have confirmed it
        trows.append({"card": k, "natural": c['seen'], "targeted": eg[2], "rank_diff": c['diff'], "diff": round(d, 2), "ci": round(ci, 2), "verdict": v})
        if eg[2]: c.update(rank_diff=c['diff'], rank_ci=c['ci'], diff=round(d, 2), ci=round(ci, 2))
    trows.sort(key=lambda r: r['diff'])
    # halving curve: the run's budget in TAIL_STAGES equal parts. Part 1 is normal games (every card); then the targeted
    # games go to the bottom half of the cards by their current (pooled) score, then the bottom quarter, eighth, ...
    # A part keeps TAIL_NATURAL normal games so every card's "not seen" side keeps growing.
    TAIL_STAGES = 5
    total = arms[0].get('target_new') or 0
    played = N + sum(e[0] for e in early_g.values())
    stage = min(TAIL_STAGES - 1, int(played * TAIL_STAGES / total)) if total else 0
    if req.get('tail_n0'):
        # first block of normal games (tail_n0 per process): every process waits for the plan after it, so the first early
        # read always starts targeting
        stage = max(1, stage)
    open_ = []
    if stage >= 1 and req.get('tail_method') == 'ci':
        # evidence-based narrowing: after the first part (normal games), every card stays a suspect until its own 99%
        # range clears it (surely no more than TAIL_MARGIN below a typical card) or confirms it as a drag
        open_ = [r['card'] for r in trows if r['verdict'] == 'open']
    elif stage >= 1:
        open_ = [r['card'] for r in trows][:max(2, math.ceil(len(trows) / 2 ** stage))]
    plan = {"weights": {"@natural": 1.0}, "stage": stage}
    if open_:
        plan["weights"] = {"@natural": TAIL_NATURAL, **{k: round((1 - TAIL_NATURAL) / len(open_), 4) for k in open_}}
    plan["open"] = open_
    audit['tail'] = {"median": round(med, 2), "margin": TAIL_MARGIN, "normal_games": N, "stage": stage, "suspects": open_,
                     "placed_early": {k: [e[2], e[0]] for k, e in early_g.items()}, "rows": trows}
    t.append(f"\nTail check: the cards that drag the deck down. A typical card scores {med:+.1f}; a card is a drag when it is surely (99%) "
             f"below that, fine when it is surely no more than {TAIL_MARGIN:.1f} below it. Targeted games deal a suspect among the first "
             f"10 cards, {"every card its 99% range hasn't cleared yet" if req.get('tail_method') == 'ci' else "the bottom half of the deck, then the bottom quarter, ..."} (stage {stage}/{TAIL_STAGES - 1}, {len(open_)} suspects); {N:,} normal games{', ' + str(sum(e[0] for e in early_g.values())) + ' targeted' if early_g else ''}.\n")
    if early_g:
        tg, te = sum(e[0] for e in early_g.values()), sum(e[2] for e in early_g.values())
        t.append(f"Targeted games where the card really was among the first 10 cards: {100 * te / max(1, tg):.0f}% of {tg:,}.\n")
    t.append("| Card | Normal games seen | Targeted games seen | Normal score | Pooled score | Verdict |"); t.append("|---|---|---|---|---|---|")
    for r in trows:
        if r['verdict'] != 'fine' or r['targeted']:
            t.append(f"| {r['card']} | {r['natural']:,} | {r['targeted']:,} | {r['rank_diff']:+.1f} | {r['diff']:+.1f} ± {r['ci']:.1f} | {r['verdict']} |")
    if PEEK:
        os.makedirs('plans', exist_ok=True); json.dump(plan, open(pf, 'w'), indent=1)
if req.get('mode') == 'audit' and req.get('adaptive') and not req.get('tail_rank') and audit:
    # adaptive Rank (one job, two phases): normal shuffled games until SPLIT of the run's games are in, then the early
    # reads publish a plan that also forces the Rank's uncertain cards into the opening hand (each against a typical
    # card, as in a tail check: scripts/tail.py). Settled cards drop out and their games go to the close calls.
    import tail as tailmod, subprocess
    SPLIT, NATURAL = 0.5, 0.25
    run_id = os.environ.get('RANK_RUN') or os.environ.get('GITHUB_RUN_ID', 'local'); pf = f"plans/{run_id}.json"
    plan = {}
    try: plan = json.load(open(pf))
    except Exception:
        if PEEK: plan = {}   # early reads run on main: no file there means no plan yet
        else:
          try:   # the final tally runs on the commit the run started from: the early reads' plan is on main
            subprocess.run(['git', 'fetch', '-q', 'origin', 'main'], check=True, timeout=120)
            plan = json.loads(subprocess.run(['git', 'show', f'FETCH_HEAD:{pf}'], capture_output=True, text=True, check=True).stdout)
          except Exception: plan = {}
    # switch once half of the run's total (games reused from earlier runs included) are normal games: a Rank that
    # already has many games targets its uncertain cards from the first early read
    nat_all = res[0][1] - sum(g_ for g_, _ in forced_g.values())
    if not plan.get('targets') and nat_all >= SPLIT * ((arms[0].get('target_new') or 0) + arms[0].get('prior_games', 0)) > 0:
        pick = tailmod.select(arms[0]['deck'], audit["cards"], res[0][1])
        if pick:   # chosen once, then fixed so the forced games add up; no candidates yet = ask again at the next read
            plan = {"targets": pick["cards"], "ref": pick["ref"], "margin": pick["margin"], "tau": pick["tau"], "p_outlier": pick["p_outlier"]}
    if plan.get('targets'):
        def fp(k): g_, w_ = forced_g.get(k, [0, 0]); return (w_ + 1) / (g_ + 2), g_   # lightly smoothed
        pr, nr = fp(plan['ref']); vrows = []
        # both kinds of evidence count: the forced games say how the card compares with the typical (reference) card;
        # adding the reference card's own Rank score puts that on the Rank's scale, and it is then pooled with the card's
        # normal Rank score by precision. The verdict and the card's place on the ladder use the pooled score.
        byc = {c['card']: c for c in audit["cards"]}; tt = tailmod.tiers(audit["cards"]); med = tt["median"] if tt else 0.0
        refc = byc.get(plan['ref'])
        for k in plan['targets']:
            pk, nk = fp(k); se = math.sqrt(pk*(1-pk)/max(1, nk) + pr*(1-pr)/max(1, nr))
            c = byc.get(k); row = {"card": k, "games": nk, "gap": round(100*(pk-pr), 2), "ci": round(196*se, 2),
                                   "p_outlier": plan.get('p_outlier', {}).get(k)}
            if c and refc and min(nk, nr) >= 200:
                s1 = c['ci'] / 1.96; s2 = math.hypot(100*se, refc['ci'] / 1.96); f_ = refc['diff'] + 100*(pk-pr)
                w1, w2 = 1/s1**2, 1/s2**2; comb = (c['diff']*w1 + f_*w2) / (w1 + w2); sc = (1/(w1 + w2)) ** .5
                row.update(rank_diff=c['diff'], rank_ci=c['ci'], diff=round(comb, 2), diff_ci=round(1.96*sc, 2),
                           verdict=tailmod.verdict(comb - med, sc, plan['margin']))
            else:
                row["verdict"] = "unclear"
            vrows.append(row)
        open_ = [r['card'] for r in vrows if r['verdict'] not in tailmod.SETTLED]
        if open_:
            share = (1 - NATURAL) / (len(open_) + math.sqrt(len(open_)))
            plan['weights'] = {"@natural": NATURAL, plan['ref']: round(share * math.sqrt(len(open_)), 4), **{k: round(share, 4) for k in open_}}
        else:
            plan['weights'] = {"@natural": 1.0}
        plan['verdicts'] = vrows; audit['targeted'] = {"ref": plan['ref'], "ref_games": nr, "margin": plan['margin'], "median": round(med, 2), "rows": vrows}
        if not PEEK:   # the ladder shows the pooled score for the double-checked cards (their normal score kept as rank_diff)
            for r in vrows:
                if 'diff' in r and r['card'] in byc:
                    byc[r['card']].update(rank_diff=byc[r['card']]['diff'], rank_ci=byc[r['card']]['ci'], diff=r['diff'], ci=r['diff_ci'])
        t.append(f"\nTargeted games: the Rank's uncertain cards forced into the opening hand, each against a typical card ({plan['ref']}, {nr:,} games). The outlier line sits {plan['margin']:.1f} points below a typical card.\n")
        t.append("| Card | Rank score | Forced games | Gap vs typical card | Pooled score | Verdict |"); t.append("|---|---|---|---|---|---|")
        for r in vrows:
            t.append(f"| {r['card']} | {byc[r['card']].get('rank_diff', byc[r['card']]['diff']):+.1f} | {r['games']:,} | {r['gap']:+.1f} ± {r['ci']:.1f} | "
                     + (f"{r['diff']:+.1f} ± {r['diff_ci']:.1f}" if 'diff' in r else "-") + f" | {tailmod.LABEL[r['verdict']]} |")
    if PEEK and plan:
        os.makedirs('plans', exist_ok=True); json.dump(plan, open(pf, 'w'), indent=1)
# each natural list's win curve: this run's games plus the curve tallies cached with its earlier games
armpace_t = [None] * len(arms); armpace_sum = [None] * len(arms)
for i_, a_ in enumerate(arms):
    if a_['card'] != '' or not (armpace[i_] or a_.get('key')): continue
    pp = cache.load().get(a_.get('key'), {}).get('pace')
    armpace_t[i_] = pace.tally(armpace[i_], pace.prior(pp))
    armpace_sum[i_] = pace.summarize(armpace_t[i_])
dbr = None
if req.get('record_all') and allrecs and not req.get('no_ranks'):
    # database ladder: every seat of every game is a Rank game for that seat's deck (seen at any point vs not, centred on
    # the deck's average card, 30+ games each side), so one pool-only run ranks every deck in it and gives par too
    dbr = {}
    rank_ = set(req['focus']) if req.get('focus_ranks_only') and req.get('focus') else None   # big pools: focus decks only
    for d_ in sorted({d_ for r_ in allrecs for d_ in r_['pod']} & rank_ if rank_ is not None else {d_ for r_ in allrecs for d_ in r_['pod']}):
        W_ = N_ = 0; tal_ = {}; use_ = {}
        for r_ in allrecs:
            if d_ not in r_['pod']: continue
            w1_ = r_['shares'][d_]; N_ += 1; W_ += w1_
            for c_ in r_['seen'][d_]: e_ = tal_.setdefault(c_, [0, 0]); e_[0] += 1; e_[1] += w1_
            for c_, (t_, n_) in (r_.get('use') or {}).get(d_, {}).items():
                u2_ = use_.setdefault(c_, [0, 0]); u2_[0] += t_ is not None; u2_[1] += n_
        rows_ = []
        for k_, (n1, w1) in tal_.items():
            n0, w0 = N_ - n1, W_ - w1
            if n1 < 30 or n0 < 30: continue
            p1, p0 = w1 / n1, w0 / n0; se_ = math.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
            rows_.append({"card": k_, "seen": n1, "wins": round(w1, 2), "diff": round(100 * (p1 - p0), 2), "ci": round(196 * se_, 2),
                          **({"used": use_.get(k_, [0, 0])[0], "acts": use_.get(k_, [0, 0])[1]} if use_ else {})})
        if rows_:
            mu_ = sum(r_["diff"] for r_ in rows_) / len(rows_)
            for r_ in rows_: r_["diff"] = round(r_["diff"] - mu_, 2)
        rows_.sort(key=lambda r_: r_["diff"])
        cis_ = sorted(r_['ci'] for r_ in rows_)
        dbr[d_] = {"games": N_, "wins": round(W_, 2), "cards": rows_, "median_ci": cis_[len(cis_) // 2] if cis_ else None}
    if PEEK:
        # mid-run tutor calibration for every deck at once (same path as a Rank's: calib/ -> peek.yml -> refs/calib)
        os.makedirs('calib', exist_ok=True)
        for d_, v_ in dbr.items():
            if v_["cards"]: json.dump({r_["card"]: r_["diff"] for r_ in v_["cards"]}, open(f"calib/{d_}.json", "w"), indent=0)
        tci_ = req.get('target_ci')
        fd_ = req.get('focus') or list(dbr)   # a top-up only waits for its new decks
        if tci_ and all(dbr.get(d_, {}).get("median_ci") is not None and dbr[d_]["median_ci"] <= float(tci_) for d_ in fd_):
            open('stop.flag', 'w').write('1'); print(f"every deck's typical card within ±{float(tci_):.1f}: asking the runners to stop")
    flags_ = sorted(((d_, r_) for d_, v_ in dbr.items() for r_ in v_["cards"] if "used" in r_ and r_["seen"] >= 200
                     and r_["used"] < 0.25 * r_["seen"] and r_["acts"] < 0.25 * r_["seen"]), key=lambda x: x[1]["used"] / x[1]["seen"])
    t.append(f"\nDatabase ladder: every seat recorded ({len(allrecs):,} games, {sum(len(r_['pod']) for r_ in allrecs):,} deck-games).\n")
    t.append("| Deck | Games | Win rate | Cards ranked | Typical card ± |"); t.append("|---|---|---|---|---|")
    for d_, v_ in dbr.items():
        t.append(f"| {d_} | {v_['games']} | {100 * v_['wins'] / max(1, v_['games']):.1f}% | {len(v_['cards'])} | {v_['median_ci'] if v_['median_ci'] is not None else '-'} |")
    if flags_:
        # cards the AI draws but rarely casts, plays or activates: candidates for AI fixes (lands and dead draws aside)
        t.append("\nDrawn but rarely used (seen in 200+ games, cast/played or activated in under 25% of them):\n")
        t.append("| Deck | Card | Seen | Used | Activations |"); t.append("|---|---|---|---|---|")
        for d_, r_ in flags_[:40]: t.append(f"| {d_} | {r_['card']} | {r_['seen']} | {r_['used']} | {r_['acts']} |")
if any(crashes): print(f"crashed games left out (no result): {crashes}")
# In Deck (Dec 30, 2026, user: "add the in deck results to the app"): the shuffle-based value next to each card's score
if audit and audit.get("cards") and req.get('mode') == 'audit' and gamerecs:
    try:
        import indeck
        _L = None
        try: _L = L
        except NameError: pass
        print(f"In Deck: {indeck.attach(audit['cards'], gamerecs, _L, audit)} cards")
    except Exception as e_:
        print("In Deck: skipped:", e_)
    # group priors (Jan 1, 2027, user: "Go"): removal, counters, rocks and lands pulled toward the database's values
    try:
        import groupprior
        print(f"Group priors: {groupprior.attach(audit['cards'])} cards")
    except Exception as e_:
        print("Group priors: skipped:", e_)
if ansuse: print("answer use by arm:", json.dumps(ansuse))
if openm: print("mana left open at the end of own turns by arm [turns, untapped sum, turns with 3+]:", json.dumps(openm))
data = {**({"ms_per_game": [round(x[1] / x[0]) if x[0] else None for x in speed]} if any(x[0] for x in speed) else {}), **({"open_mana": {str(k): {"turns": v[0], "avg_untapped": round(v[1] / max(1, v[0]), 2), "share_3plus": round(v[2] / max(1, v[0]), 3)} for k, v in openm.items()}} if openm else {}), **({"answer_use": {str(k): v for k, v in ansuse.items()}} if ansuse else {}),**({"crashes": crashes} if any(crashes) else {}), "name": req['name'], "title": req.get('title'), "mode": req.get('mode', 'swap'), "run_id": os.environ.get('GITHUB_RUN_ID'), "swap_run": SWAP_RUN, "settled_read": bool(settled) if req.get('mode') != 'audit' else None, **({"stop_read": stop_read} if stop_read else {}),
        "finished": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        "arms": [{**({"pace": armpace_sum[i]} if armpace_sum[i] else {}), "deck": a['deck'], "card": a['card'], "games": res[i][1], "wins": res[i][0],
                  **({"run_games": new[i][1], "run_stalls": stl[i][0], "run_clean_wins": stl[i][1]} if new[i][1] else {}),
                  "reused": a.get('prior_games', 0), **({"profile": a['profile']} if a.get('profile') else {}), **({"mc": a['mc']} if a.get('mc') else {}), **({"label": a['label']} if a.get('label') else {}),
                  **({"swap": a['swap']} if a.get('swap') else {})} for i, a in enumerate(arms)],
        "batching": batching, **({"profile": req['profile']} if req.get('profile') else {}), **({"opp_profile": req['opp_profile']} if req.get('opp_profile') else {}), **({"hidden": True} if req.get('hidden') else {}), **({"stopped": True} if STOPPED else {}),
        "compare": pairs, "opponents": req.get('opponents'), **({"paired": True, "paired_gaps": paired_gaps} if req.get('paired') else {}),
        **({"cutoffs": {"n": cutoffs["n"], "alive": cutoffs["alive"], "me_alive": cutoffs["me_alive"],
                        "median_life": sorted(cutoffs["life"])[len(cutoffs["life"]) // 2] if cutoffs["life"] else None,
                        "opp": cutoffs["opp"], "why": cutoffs["why"], "opp_why": cutoffs["opp_why"],
                        "game_seconds": {q: round(sorted(cutoffs["ms"])[min(len(cutoffs["ms"]) - 1, int(q / 100 * len(cutoffs["ms"])))] / 1000)
                                         for q in (50, 75, 90, 95, 98, 99)} if cutoffs["ms"] else None}} if cutoffs["n"] else {}),
        **({"par_tally": {**partally, "opponents": sorted(req.get('opponents') or []), "round_cap": req.get('round_cap', 0),
                          "decks": sorted({a.get('deck') for a in req.get('arms', [])}), "mode": req.get('mode'),
                          "game_timeout": req.get('game_timeout')}} if partally["games"] else {}),
        "speed": round(sum(x[0] for x in speed) / max(1e-9, sum(x[1] for x in speed) / 60000), 3) if sum(x[0] for x in speed) else None,
        **({"boards": {k: {"games": v[0], "minutes": round(v[1] / 60000, 1)} for k, v in sorted(boards.items())}} if boards else {}),
        **({"tail": {"deck": arms[0]['deck'], "ref": arms[0]['card'], "rows": tail_rows, **req.get('tail', {})}} if tail_rows is not None else {}),
        **({"usage": {"deck": arms[0]['deck'], "cards": usage_rows, "forced": [x['card'] for x in arms if x.get('usage')]}} if usage_rows else {}),
        **({"db_ranks": dbr} if dbr else {}),
        **({"audit": {"deck": arms[0]['deck'], "cards": audit["cards"], "chunk": req.get('chunk'), "partial": bool(req.get('capped')),
                      **({"lands": audit["lands"]} if audit.get("lands") else {}),
                      **({"pace": audit["pace"]} if audit.get("pace") else {}),
                      **({"median_ci": audit["median_ci"]} if audit.get("median_ci") is not None else {}), "scoring": "any",
                      **({"targeted": audit["targeted"]} if audit.get("targeted") else {}),
                      **({"adjusted": audit["adjusted"]} if audit.get("adjusted") else {})}} if audit else {})}
t.append("\n<!-- data " + json.dumps(data) + " -->")
txt = "\n".join(t) + "\n"
if all(res[i][1] for pr in pairs for i in pr) and PRIV:
    if os.path.isdir('backend/.git'):
        os.makedirs('backend/results', exist_ok=True)
        open(f"backend/results/{req['name']}{'_peek' if PEEK else ''}.md", 'w').write(txt)
    stub = {"name": req['name'], "title": req.get('title'), "mode": req.get('mode', 'swap'), "run_id": os.environ.get('GITHUB_RUN_ID'),
            "finished": data.get('finished'), "private": True, "hidden": True,
            "arms": [{"deck": a['deck'], "card": a['card'], "games": res[i][1]} for i, a in enumerate(arms)]}
    os.makedirs('results', exist_ok=True)
    open(f"results/{req['name']}.md", 'w').write(f"# {req['name']}\n\nPrivate database run: results are kept in the private backend.\n"
                                                 f"\n<!-- data {json.dumps(stub)} -->\n")
    print(f"private run: {sum(r[1] for r in res):,} games; full results in the backend only")
elif all(res[i][1] for pr in pairs for i in pr):
    os.makedirs('results', exist_ok=True); open(f"results/{req['name']}.md", 'w').write(txt); print(txt)
else:
    print("a compared list has no games (run cancelled early?): no result written")

# add this run's new games to the cache (final aggregation only, never for early reads)
if not PEEK:
    if audit and audit.get("cards") and req.get('mode') == 'audit':
        try:
            import priors, landcurve
            priors.record(arms[0]['deck'], audit["cards"], res[0][1], f"{req['name']}:{os.environ.get('GITHUB_RUN_ID', 'local')}",
                          time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), cache.engine_sig(),
                          req.get('opponents') or cache.DEFAULT_OPP, str(req.get('bracket', 3)),
                          landcurve.land_names([r["card"] for r in audit["cards"]]))
        except Exception as e_:
            print("priors: not recorded:", e_)
    if dbr:
        try:
            import priors, landcurve
            for d_, v_ in dbr.items():
                if v_["cards"]:
                    priors.record(d_, v_["cards"], v_["games"], f"{req['name']}:{os.environ.get('GITHUB_RUN_ID', 'local')}:{d_}",
                                  time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), cache.engine_sig(),
                                  [o_ for o_ in dbr if o_ != d_], str(req.get('bracket', 3)), landcurve.land_names([r_["card"] for r_ in v_["cards"]]))
        except Exception as e_:
            print("priors: not recorded:", e_)
    if allrecs:
        # the full game records (every seat), so par, Ranks or anything else can be recomputed from these games later
        import gzip, priors as _pr
        root_ = 'backend' if os.path.isdir('backend/.git') else 'cache'
        os.makedirs(f"{root_}/games/ladder", exist_ok=True)
        names_ = []; ix_ = {}
        def _ix2(n_):
            if n_ not in ix_: ix_[n_] = len(names_); names_.append(n_)
            return ix_[n_]
        recs_ = [{k_: v_ for k_, v_ in r_.items() if k_ != '_f'} for r_ in allrecs]
        for r_ in recs_:
            r_['seen'] = {d_: [_ix2(c_) for c_ in cs_] for d_, cs_ in r_['seen'].items()}
            r_['hand'] = {d_: [_ix2(c_) for c_ in cs_] for d_, cs_ in r_['hand'].items()}
            if 'deal' in r_: r_['deal'] = {d_: [(-1 if c_ == '-' else _ix2(c_)) for c_ in cs_] for d_, cs_ in r_['deal'].items()}
            if 'use' in r_: r_['use'] = {d_: {str(_ix2(c_)): v_ for c_, v_ in u_.items()} for d_, u_ in r_['use'].items()}
        gp_ = f"{root_}/games/ladder/{_pr.safe(req['name'] + ':' + os.environ.get('GITHUB_RUN_ID', 'local'))}.json.gz"
        with gzip.open(gp_, 'wt') as fh: json.dump({"name": req['name'], "engine": cache.engine_sig(), "recorded": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), "round_cap": req.get('round_cap', 0),
                                                     "game_timeout": req.get('game_timeout'), "seedbase": req.get('seedbase', 7000),
                                                     "cards": names_, "games": recs_}, fh, separators=(',', ':'))
        print(f"game records: {len(recs_)} games -> {gp_}")
    if gamerecs and arms and arms[0].get('key'):
        import gzip
        if os.path.isdir('backend/.git'):   # private repo (scripts/backend.sh): one file per run, so reruns overwrite and runs never conflict
            import priors as _pr
            gd = f"backend/games/{arms[0]['key']}"; os.makedirs(gd, exist_ok=True)
            gp = f"{gd}/{_pr.safe(req['name'] + ':' + os.environ.get('GITHUB_RUN_ID', 'local'))}.json.gz"
            gold = {"deck": arms[0]['deck'], "cards": [], "games": []}
        else:
            os.makedirs('cache/games', exist_ok=True); gp = f"cache/games/{arms[0]['key']}.json.gz"
            try: gold = json.load(gzip.open(gp, 'rt'))
            except Exception: gold = {"deck": arms[0]['deck'], "cards": [], "games": []}
        names = gold["cards"]; ix = {n: k for k, n in enumerate(names)}
        def _ix(n):
            if n not in ix: ix[n] = len(names); names.append(n)
            return ix[n]
        for rec_ in gamerecs:
            sd_, g_, w_, cs_, hd_ = rec_[:5]
            # seed, game, won, seen, kept hand, and since Dec 28, 2026 the library order then (top first; -1 = a card that isn't ranked)
            gold["games"].append([sd_, g_, w_, [_ix(n) for n in cs_], [_ix(n) for n in hd_]] + ([[(-1 if n == '-' else _ix(n)) for n in rec_[5]]] if len(rec_) > 5 else []) + ([rec_[6]] if len(rec_) > 6 and (rec_[6] or len(rec_) > 7) else []) + ([[(-1 if n == '-' else _ix(n)) for n in rec_[7]]] if len(rec_) > 7 else []))   # [6] = counterspell lines; [7] = order before the deal (Dec 30)
        with gzip.open(gp, 'wt') as fh: json.dump(gold, fh, separators=(',', ':'))
    c = cache.load(); changed = False
    for i, a in enumerate(arms):
        if not a.get('key') or new[i][1] == 0 or PRIV: continue   # private runs: nothing in the public cache
        e = c.setdefault(a['key'], {"deck": a['deck'], "card": a['card'], "games": 0, "wins": 0, "runs": []})
        e["games"] += new[i][1]; e["wins"] += new[i][0]
        e["runs"].append(f"{req['name']}:{os.environ.get('GITHUB_RUN_ID', 'local')}"); changed = True
        if audit and i == 0 and not PRIV:   # private runs keep card tallies in the backend only
            e["cards"] = audit["tallies"]
            if audit.get("excl"): e["excl"] = audit["excl"]
            if audit.get("land_tallies"): e["lands"] = audit["land_tallies"]
            if audit.get("pace_tallies"): e["pace"] = audit["pace_tallies"]
        if a['card'] == '' and armpace_t[i] and armpace_t[i]["games"]: e["pace"] = armpace_t[i]
    # slot tests, head-to-heads and pilots also play each list naturally apart from one forced card: add their opening-card
    # tallies to that list's Rank (same list, opponents, engine and AI settings). The forced card itself is left out
    # (it was in every hand) and its games noted in "excl", so its own comparison only uses games where it was dealt.
    if req.get('mode', 'swap') in ('swap', 'decks', 'pilot', 'tail'):
        opps_l = req.get('opponents') or cache.DEFAULT_OPP; eng = cache.engine_sig()
        for i, a in enumerate(arms):
            tal, g, w = side[i]
            if not g or a['card'] == '@audit': continue
            rk = cache.full_key({"deck": a['deck'], "card": "@audit"}, opps_l, req.get('band', 0), eng,
                                a.get('profile') or req.get('profile'), req.get('opp_profile'), a.get('mc') or req.get('mc'), req.get('opp_mc'), (str(req['game_timeout']) + (f"r{req['round_cap']}" if req.get('round_cap') else "")) if req.get('game_timeout') else None)
            e = c.setdefault(rk, {"deck": a['deck'], "card": "@audit", "games": 0, "wins": 0, "runs": []})
            e["games"] += g; e["wins"] += w; e["runs"].append(f"{req['name']}:{os.environ.get('GITHUB_RUN_ID', 'local')}:side")
            ct = e.setdefault("cards", {}); forced = a['card'] if req.get('mode', 'swap') in ('swap', 'tail') else ''
            for k, (n1, w1) in tal.items():
                if k == forced: continue
                x = ct.setdefault(k, [0, 0]); x[0] += n1; x[1] += w1
            if forced:
                x = e.setdefault("excl", {}).setdefault(forced, [0, 0]); x[0] += g; x[1] += w
            changed = True
    if changed: cache.save(c)
    # remember how fast games actually ran (games per process-minute), so the dispatcher sizes future runs from it
    try:
        sp = json.load(open('cache/speed.json'))
    except Exception:
        sp = {}
    opps = ",".join(req.get('opponents') or cache.DEFAULT_OPP)
    for i, a in enumerate(arms):
        if speed[i][0] < 20: continue
        prof = a.get('profile') or req.get('profile')
        prof = None if prof == "Default" else prof
        if a.get('mc') or req.get('opp_mc'):   # lookahead games run at their own speed: keep them out of the plain-AI figures
            prof = (prof or "Default") + "+mc"
        if int(req.get('ppr', 4)) != 4:   # games per process-minute depend on how many games a runner plays at once
            prof = (prof or "Default") + "+p" + str(int(req['ppr']))
        for k in ((a['deck'] + "|" + opps + "|" + prof, "*|" + prof) if prof else (a['deck'] + "|" + opps, "*")):
            sp[k] = (sp.get(k, []) + [speed[i]])[-6:]   # recent measurements only: the engine and decks change
    json.dump(sp, open('cache/speed.json', 'w'), indent=1)

# After a finished Rank, queue its tail check (scripts/tail.py): the cards whose outlier call is uncertain, plus the
# clearest outliers to confirm them, each forced into the opening hand against a typical card. Same list, opponents
# and AI settings as the Rank. Hidden (experimental) Ranks don't queue one unless they ask ("tail": true).
AUTO_TAIL = False   # off since 2026-11-25: more Rank games instead of targeted follow-ups (a request can still ask: "tail_auto")
if not PEEK and req.get('mode') == 'audit' and audit and (AUTO_TAIL and not req.get('hidden') or req.get('tail_auto')) and not req.get('no_tail') and not req.get('adaptive'):
    try:
        import tail as tailmod
        pick = tailmod.select(arms[0]['deck'], audit["cards"], res[0][1])
        if pick:
            q = {"mode": "tail", "base": arms[0]['deck'], **pick, "rank": req['name'],
                 "name": f"Tail check of {arms[0]['deck']}", "precision": 1.5, "shards": req.get('shards', 38),
                 **({"opponents": req['opponents']} if req.get('opponents') else {}),
                 **({"profile": req['profile']} if req.get('profile') else {"profile": "Default"}),
                 **({"opp_profile": req['opp_profile']} if req.get('opp_profile') else {}),
                 **({"mc": arms[0]['mc']} if arms[0].get('mc') else {}), **({"opp_mc": req['opp_mc']} if req.get('opp_mc') else {}),
                 "hidden": True,   # shown in chat until the Rank tab gets its tail-check badges
                 "reason": "after Rank",
                 "submitted": time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())}
            os.makedirs('queue', exist_ok=True)
            fn = f"queue/{time.strftime('%Y%m%d-%H%M%S', time.gmtime())}-tail-{re.sub(r'[^a-z0-9]+', '-', arms[0]['deck'].lower())}.json"
            json.dump(q, open(fn, 'w'), indent=2); print("queued tail check:", fn, pick['cards'])
    except Exception as ex:
        print("tail check not queued:", ex)
