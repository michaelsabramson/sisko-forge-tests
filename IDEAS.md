# Future improvements

## Early stopping (decided: not yet, 2026-11-21)
Stop a test once the answer is clear instead of always running the planned length.
- Check at each progress save (~every 20 min), reusing the early-read aggregation.
- Stop when every comparison is settled: the 99% interval for each challenger excludes zero, or the
  target precision is already reached. With 6-8 looks, 99% per look keeps the overall false-alarm
  rate near the usual 95%.
- Require ~1,500 games per side before any stop.
- Multi-challenger tests stop only when all comparisons are settled (reassigning freed runners mid-run is a later step).
- Signal: the check commits a stop marker; runners poll it, save their games and exit; final aggregation runs as usual.
- Label results "stopped early: clear at 99%" and note that early-stopped gaps run slightly high (winner's curse).
- Expected gain: clear-cut swaps finish in ~30-40 min instead of ~70; close calls run full length.

## Engine speed: what was learned (2026-11-21/22)
Shipped 2026-11-22 (exact, same decisions, cache carried over):
- Ending a game once the tracked deck is eliminated (~8%).
- Combat-planning speedups in forge.patch: lure-check shortcut, token grouping for block checks, static-zone card list
  frozen while the AI plans, "this creature" can't-block-by rules (flying etc.) checked only for their own attacker.
  Verified on 33 same-seed replays with the AI's 5-second thinking budget switched off (games are only reproducible
  that way). Clean benchmark: ~10% faster on ordinary games, ~20% on slow games; the 32-dragon game that always timed
  out now finishes.

Tried and dropped:
- Forking games at the swapped card: paired games are uncorrelated (63% same outcome = chance), no variance saved.
- Caching mana-payment checks during combat (~3%) and caching per-card replacement flags (~7%, unproven): not worth it.
- Shortening the AI thinking deadline: no decision ever hit it in normal games.

Still open:
- Stall cutoff (held): end a game when one turn runs past ~20 s; toss stalled/timed-out games out of results and show
  the stall rate per test. Also fixes timeouts handing a "win" to the first surviving player (Forge marks all survivors
  as winners on a forced end).
- Rules upkeep on monster boards (~13% there): StaticAbilityContinuous.getAffectedCards re-matching every lord effect
  against every card after each action. Core rules code: higher risk.
- Note: with the 5-second budget, Forge's AI plays slightly differently depending on machine speed on big boards.

## Synergy views (held, 2026-11-23)
From Rank opening hands (kept hand + 3 draws; `extract-hands` workflow pulls them into analysis/):
- **Best partners** on each card: given card X early, which other cards raise win rate most (card's own score plus
  its X-synergy, shrunk by noise). Doubles as a tutor/keep guide. Sisko + Norin the Wary: Purphoros +16, Impact
  Tremors +7, Warleader's Call +6, Corpse Knight +5; reactive cards worst (Trophy, Boros Charm, Pact).
- **Engines** summary on the Rank tab: only combinations that clearly stand out (Norin x damage-on-enter cards:
  37% together vs ~23% apart, synergy +10.5 ± 3.5). Pairs are ~±6 pts each at ~34k games, so no full pair grid.
- Needs each Rank to store its opening hands (~0.4 MB per Rank).

## Attack AI: predict attack triggers (noted 2026-11-29, batch into the next engine update)
SmartCombat (the multiplayer attack planner) judges attacks from the keywords a creature has now, before it attacks, so
"whenever this attacks" triggers are invisible to it. Example: Agent of the Shadow Thieves gives the commander a +1/+1
counter, deathtouch and indestructible only when it attacks a player with the highest life total; the planner may hold
the commander back as "not free" and doesn't prefer that player. Forge's own attack AI has the same gap (it only
predicts activated pump abilities). The game itself resolves these correctly; only the AI's choice is off, so such cards
are underrated in Rankings and slot tests.
- Fix: before planning, read each creature's Attacks triggers (ValidCard Self) and, per possible target player, add what
  the trigger would grant when its condition holds (Pump KW, +X/+X, P1P1 counters); covers battle cry, attack-the-leader
  effects and the like. The work is evaluating each trigger's condition (CheckSVar etc.) against each target.
- Do it with the next engine change (any engine change means a par rebuild and re-ranks), or before slot-testing a card
  that relies on it.

## Next engine update (planned 2026-11-29, after the re-ranks on the new attack AI)
Build each as a candidate, bench it like the attack AI (tested deck only vs current, then every seat), then ship
everything that passes as one engine update with one par rebuild and one round of re-ranks.
1. Removal / counterspell / burn targeting from the table read (SmartCombat's leader and predicted-attacker logic):
   aim interaction at whoever is winning or about to swing at us, not just the most valuable-looking card.
2. Combo assembly: keep combo pieces out of trades, chumps and sacrifices; cast pieces first when one card away; prefer
   going off while holding protection.
3. Attack triggers (section above).
4. Combo coverage: fix only the uncovered Commander Spellbook combos that appear in our decks and the pool.
(Springheart Nantuko's land-copy loop: low priority, the loop breaker handles it.)
(Retaliation, remembering who attacked us, was dropped on 2026-11-30: not worth a place.)
5. Outpost Siege mode (noted 2026-11-30): the card script hard-codes AILogic$ Khans (card draw). In a deck with a
   self-exiling creature (Norin the Wary leaves the battlefield whenever any player casts a spell or a creature attacks)
   or many tokens, Dragons ("whenever a creature you control leaves the battlefield, 1 damage to any target") is the
   stronger mode: a ping nearly every turn, raised to 4 by Ojer Axonil. Fix: choose Dragons when the deck has a creature
   that exiles itself and returns, or several token makers; otherwise Khans. Until then tests undersell Outpost Siege in Norin.
(Creature-type choice for Molten Echoes: checked 2026-11-30, not needed. Forge already counts the commander double; in
   920 bench games Norin's AI named Warrior, Norin's own type, all 43 times it cast Molten Echoes.)

## Mulligans: learned keep rules per deck + a Mulligan tab (noted 2026-12-01, after the any-time Rank study)
- Warm-up phase per deck: play natural games, log every opening hand offered (not just the kept one), the mulligan count
  and the result, then learn which hands win (lands, cheap plays, key cards) and feed that back as the deck's keep rule.
- Mulligan insights tab: win rate by lands in hand, by hand size kept (7/6/5), and by key cards in the opener.
- Groundwork: the TOP line already has the kept hand (hand size = mulligans); land counts in the first 10 are already
  used for the mana balance chart. Missing: the hands that were sent back, and how Forge's AI decides to keep.

## Sac outlets: sacrifice a creature that's about to die (noted 2026-12-01; candidate for the next engine update)
- Forge already accepts a doomed creature as fodder once it pays a sacrifice cost (ComputerUtil.getCardPreference
  "SacCost" priority 1 -> shouldSacrificeThreatenedCard), and sacrifices a doomed creature that is itself the outlet
  (checkSacrificeCost, "creatureInDanger").
- Gap: whether it activates an outlet at all with removal on the stack is up to each ability's own AI (ScryAi waits for
  the end of turn, DamageDealAi needs a target it likes, mana outlets like Ashnod's Altar are never activated
  speculatively). So "sac in response" probably happens only by accident.
- Check first: diagnostic log in bench games (like the removal log): each time the tested deck's creature is
  destroyed/exiled while it controlled a usable sac outlet, was it sacrificed in response? Norin now has Siege-Gang,
  Ashnod's Altar candidates and goblin tokens, so it's a good test deck; Chatterfang and Necrobloom too.
- Fix if needed: a generic "doomed creature: activate the best available sac outlet in response" rule.

## Slot tests by replaying the Rank's games (agreed 2026-12-02; on hold until the card-scoped engine fixes are done)
- For a slot test of card Y in card X's slot: take the deck's latest Rank (same list, pool, engine), replay with Y in X's
  place only the games where the Rank says X was encountered (same seed, so Y sits where X sat in the library), and
  reuse every other game unchanged. List Y's win rate = (wins in untouched games + wins in replays) / all games: the
  same scale as Rank and package tests, natural draws, and about as cheap as today's dealt slot tests.
- Replay set = the Rank's own "encountered" games, nothing more: mulligan hands, scry/surveil, mill and tutor searches
  are ignored (decided with the user: consistency with the Rank, effect well under 1% of games).
- Validate by replaying X itself: it should reproduce the Rank's win rate within the noise (watch tutor-heavy decks).
- Needs: a "play these game numbers" mode in the runner, the replay set per card from the Rank's SEEN log, and the
  aggregator combining replays with the untouched games. Replaces dealt slot tests.
- Note: merging main into a branch carries tests/request.json and re-runs it there; clear it when merging.

## Promoting a package by replaying the Rank's affected games (ON HOLD, user, Dec 28, 2026)
- Same mechanism as the slot-test idea above, with several slots: after a package is promoted, replay only the Rank's
  games where an old package card was encountered, with the new cards dealt into the old cards' slots (same seeds, paired
  slot map, -Dsisko.slotBlank), keep every other game, and write the merged result as the deck's new Rank. About 40% of a
  full rerank, paired, full precision.
- Needs the same pieces as the slot tests: a "play these game numbers with this slot map" runner mode, the replay set from
  the Rank's SEEN logs, a tally that merges replays with untouched games, and the Rank's engine version (replays must run
  on it; if it is too old, rerank instead).
- Checks: replaying the old cards themselves must reproduce the Rank; measure how often kept (unaffected) games would still
  change (the planner imagines draws from its own shuffled library, so a list change can matter before the card is drawn).

## Card-value database for priors (started 2026-12-06)
- Every finished Rank appends its card values to cache/priors.jsonl (scripts/priors.py): card, deck, commander, centred
  value, interval, games, land flag, engine version, pool, bracket. Backfilled from the 8 Ranks of 2026-12-03.
- Not used for scoring yet. Once ~25-30 decks are ranked, test it by predicting each deck's card values from the other
  decks only; use it as a card-specific prior only if it explains a useful share. Lands are kept out of the prior.
- Ranking the 10 pool decks once would more than double the data (and gives them tutor values).

## Combat in a 1v1 with big boards (noted 2026-12-11, on hold for credits)
SmartCombat's lethal check runs first and, on the last opponent, swings all-in without a crack-back check. The damage
estimate (`unblocked`: each untapped blocker chumps the biggest attacker it can, one blocker per attacker, trample over
counted) has gaps:
1. Menace not modelled: one blocker is allowed to stop a menace creature, so damage is undercounted and real lethal can be missed.
2. Double blocks on tramplers not modelled: spare blockers can absorb more trample damage, so the AI can see lethal that
   isn't there, swing everything and die on the crack-back.
3. Instant-speed answers ignored: fogs, flash blockers, removal on an attacker, lifelink blockers gaining life mid-combat.
4. Non-lethal big boards stall: with no lethal, only "free" attacks happen (no blocker can kill the attacker); no
   pressure swings that force chump blocks. Two big boards can sit until the game is cut off (possible source of draws).
Plan: stage 1v1 positions as Forge puzzle files (big boards; menace; tramplers vs spare blockers; exact lethal) and check
the declared attacks; fix 1-2 in the estimate; for 4, in a 1v1 attack to force chumps whenever the crack-back isn't lethal.

## Deterministic game cut-off (option 2, undecided 2026-12-11)
The game limit is real seconds (240 since 2026-12-11), so cut-offs vary with machine speed and break exact replays.
Option: cut off on the simulated clock (SimClock) or a round cap instead. Engine change; revisit if cut-offs stay common at 240 s.

## Spell ordering (Dec 14, 2026)
Forge casts the most expensive affordable spell first. Mana-positive first (Sol Ring before the five-drop it pays for) is
being tested on branch mana-first. Other ordering ideas, not built:
- Card draw first only when it can change the turn: a cantrip before committing the rest of the mana, if mana is left to
  use what it draws; otherwise draw at the end of the opponent's turn before ours (draw-go, on branch spell-package).
- Bait before the real threat: into an opponent holding counter mana, cast the second-best spell first. Needs a guess at
  the opponent's hand.
- Spellslinger: about fifteen rules tested Dec 13-14 (timing, targeting, big turns, lethal checks, redirects, fogs,
  graveyard recursion, enablers first, draw-go, card usage) all came out flat. Suspected simulator limit; consider
  flagging spellslinger ratings in the app as possibly a few points low.

## Card value: In Deck / Corrected GIH / GIH toggle on the Rank tab (ON HOLD, user, Dec 28, 2026)
- In Deck: wins per 100 games vs an average card, from where the shuffle put the card (LIB line; scripts/depthbands.py --json). Unbiased, ±1.1 per card at 10k games.
- Corrected GIH: GIH minus a bias learned per kind of card (land, instant/sorcery, creature, mana value, seen rate) by comparing GIH with In Deck / seen rate; prototype in backend experiments/results/corrected_gih_siskofinal_14.json. Proposed default.
- GIH: the current "when seen" number, kept for comparing with older rankings.
- Preview shown Dec 28 (Sisko_14). Build when the user says go; fit the bias model across all decks with LIB data.

## Smooth timing curves for In Deck (IDLE-TIME ITEM, user, Dec 28, 2026)
- Fit each card's effect by starting library position as a smooth curve (decay or few-knot spline) instead of bands, shape pooled by card type (lands, ramp, answers, threats), optionally in expected draw turn rather than position. For best-early/late labels, mulligan values, AI timing gaps. Uses pooled ranking LIB data, no runs. Do when nothing else is queued.
