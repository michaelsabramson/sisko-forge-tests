# Experiments: the one way we test the AI

Every AI change is tested the same way, with the same design, the same statistics and the same report. One spec file
describes the test; one workflow runs it; one report answers it; one ledger keeps it. Nothing about the design is chosen
per test except what the spec says.

## The fixed design (never changes between tests)

- **A game:** a 4-player Commander pod: the **tested deck** and **3 opponents** drawn at random from the opponent field.
  Seats rotate game by game.
- **Win rate:** the share of games the tested deck wins. 25% = as good as the average table.
- **Opponent field:** the prior database pool (every real EDH-/TD-/ARC- list in the backend except held-out and rejected
  ones; the same field as database runs and Ranks). Each runner draws 120 of them from its seed; every arm on that
  runner gets the same 120. The old 10-deck pool is not used.
- **Who thinks how:** the tested deck plays Forge's Default AI with our rules and normal lookahead. Opponents play the
  Default AI with our rules and **no** lookahead. Opponents never change between arms.
- **Arms:** the **baseline** (main's engine, normal settings, unless the spec says otherwise) and 1-3 **variants**. Only
  the tested deck's engine/settings differ between arms.
- **Paired games:** on a runner, every arm plays the same games: same seeds, so the same opponents, seats and shuffles,
  game by game. A variant is compared with the baseline **only on games both finished** (the slower arm finishes fewer).
- **Tested decks:** a named set from `bench/sets.json` (one runner per deck), or an explicit list.
- **Length:** fixed minutes per runner (default 60).

## The even-table design (spec: `"design": "even-table"`, `"decks": "database"`)

The fixed design above answers "how does this deck do with a given pilot against a rules-only field" (Rankings and lab
tests work that way). The database build works differently: every game seats 4 decks drawn at random from the pool,
**every seat plays the same AI** (today: rules only), and all four results count. The even-table design reproduces that:
- Each runner draws 121 database-pool decks from its seed; every game seats 4 of them; every arm plays the same pods.
- Every seat uses the arm's AI. Lookahead is set with `-Dsisko.oppMc` (with no fixed deck, every seat is an "opponent").
- Per arm: each archetype's win rate = wins / seats (the average over all seats is 25%, so archetypes only gain from each
  other); per variant, the paired change on the same pods with a 95% interval, the spread between archetypes, and cost.
- Archetype = the deck's first tag in `backend/combined/archetypes.json` (cEDH lists as cedh).

## The card-swap design (spec: `"design": "card-swap"`, `pilots`, `swaps`, `ref`)

What a group of cards is worth to real decks, and whether the pilot changes that worth (card values in the database
come from rules-only games, so a pilot-dependent worth means the database misvalues those cards).
- Each swap names a group of cards and real database decks that play 3+ of them; one runner per (swap, deck).
- Four arms on the same games: pilot A with the cards, pilot A with every card of the group replaced by the replacement card (`replacement`, default **Test Blank**: no card type, cannot be cast or played; Wastes before Dec 16, 2026), pilot B
  with, pilot B without. Opponents and field as in the fixed design.
- Worth = win rate with − without (points, paired per game); pilot effect = worth under B − worth under A, with 95%
  intervals per group and over all groups.

## The blanking design (spec: `"design": "blanking"`, `ref`, `decks`, `frac`, `runners_per_deck`)

Checks card values against a randomized test. Each tested deck plays the same games twice: as listed, and with a random
share (`frac`) of its spells replaced by numbered Test Blanks (Test Blank 01..40), each in its own card's library slot
(engine: `-Dsisko.slotBlank`; runner: `-Dsisko.blankFrac`), so a blank sits exactly where its card would have been.
- **When seen**: today's Rank estimate from the full-deck games (win rate when the card was seen − when not).
- **Blanked**: the randomized estimate, from each game pair's difference, explained by the blanked cards whose slot was
  reached (least squares over all pairs).
- Report: per deck, the rank agreement of the two orderings and the cards they disagree about most.
- `runners_per_deck` spreads one deck over several runners (each with its own seeds) for enough games.

## The statistics (never change between tests)

- Per game: d = (variant won) − (baseline won), so d is −1, 0 or +1. The **difference** is the mean of d in points,
  with a **95% interval** (±1.96 standard errors of the mean) and z = mean / standard error.
- **Verdict:** *better* if the whole interval is above 0, *worse* if it is all below 0, otherwise *no clear difference*.
  An archetype row is never a verdict on its own (too few games); it only says where to look next.
- **Cost:** seconds per game, variant ÷ baseline, over the same paired games.
- Also reported: game length (rounds), Java errors per arm, and, when the variant logs them, lookahead decisions by type.

## How to run one

1. Write `experiments/<id>.json` (copy an existing one). Required: `id`, `question`, `baseline`, `variants`, `decks`.
   Each arm: `label` (plain words), `ref` (branch), `flags` (JVM flags, may be empty).
2. Dispatch the **experiment** workflow with `spec=experiments/<id>.json`.
3. Checks before any game: the spec is valid, every ref exists, every engine builds, and every arm plays one smoke game
   with its flags. Any failure stops the run within minutes.
4. The report job writes the report (step summary) and saves it to the backend ledger
   (`backend/experiments/<id>.md` and `backend/experiments/results/<id>.json`; results from before the framework are in `backend/experiments/ledger.jsonl`, marked as such).

## Reading a report

The report starts with the design in plain words generated from the spec ("Measured: win rate of each tested deck with
*X* versus *Y*, against 3 opponents from the database pool, ..."), then one line per variant: paired games, baseline %,
variant %, difference with 95% interval, verdict, cost. Then archetype and deck rows, then extras.

## Rules

- Never compare numbers from different experiments as if they were one test; compare arms inside one experiment.
- Never change the field, the opponents' AI or the statistics for one test. If the design must change, change it here,
  for every test, and say so in the ledger.
- An id is used once. A rerun gets a new id (e.g. `-r2`) so the ledger keeps both.
- Experiments on the old pool or the old `pilot-bench` workflow (before Dec 15, 2026) are not comparable with these.

## The three layers (fastest first)

1. **Scenario tests** (`scenarios/*.scn`, `runner/Scenario.java`, workflow **scenarios**): a fixed board and hands; the AI
   plays on and we check what it cast, what is on the board, or who lost. Run automatically on every push that touches
   the engine, the card patches, the runner or the scenarios. `known=gap` marks behaviour we know is missing (reported,
   not counted as a failure; it says FIXED once it passes). Every claim that "the AI now plays card X" gets a scenario.
2. **Decision tests** (workflow **decisions**, `runner/Decision.java`): saved decision points (the tested deck's first
   main phase in database-field games) are replayed; each arm's first spell or ability is compared with a reference
   choice from a far deeper search. Minutes per test, no game-to-game luck. Steps, once per decision set:
   `mode=capture` (save points), `mode=reference` (deep search, 3 replays each), then any number of `mode=test` runs
   with an experiment spec. Decision points hold private decklists, so they live only in the backend
   (`backend/decisions/<set>/`), never in artifacts. Limits: Forge's game-state text does not carry everything (commander
   tax, some counters and effects), and a matching first action is not the same as winning; decision tests pick
   candidates, win-rate experiments confirm them.
3. **Win-rate experiments** (workflow **experiment**, above): the final word, for finalists.

The AI settings all three use are in `scripts/ai_flags.txt` (one place).
