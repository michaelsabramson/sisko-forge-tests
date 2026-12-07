#!/bin/bash
# Engine A/B bench on one runner: four game processes play the SAME games (same seeds, same decks) side by side.
#   b0 = current engine            b1 = current engine again (control: shows how deterministic replays are)
#   b2 = candidate engine (bench/candidate.patch) with JVM options $CAND_FLAGS   b3 = candidate engine with $FLAG3
#   decks: $BENCH_DECKS (tested decks, one per runner in turn) against the current bracket 3 pool
# scripts in bench/compare.py line the games up by number and compare outcomes and time per game.
set -u
S=$1; MIN=$2; FLAG3=${3:-}
RES=forge/forge-gui/res; SEED=$((424242 + S*97))
dk() { for n in "$@"; do [ -f "decks/$n.dck" ] && echo "decks/$n.dck" || echo "decks/ref/$n.dck"; done | tr '\n' ' '; }
OPP=$(dk $(jq -r '.pools["3"].decks[]' decks/lab.json))
DECKS=(${BENCH_DECKS:-SiskoFinal Ironman NorinB3 Kess})
D=${DECKS[$((S % ${#DECKS[@]}))]}
JAVA=java; JX=""; [ -n "${JAVA_HOME_25_X64:-}" ] && { JAVA="$JAVA_HOME_25_X64/bin/java"; JX="-XX:+UseCompactObjectHeaders"; }
mkdir -p out
for b in 0 1 2 3; do
  CP="runner-classes:lib-base/*"; X=""
  [ $b -eq 0 ] && X="${FLAG0:-}"
  [ $b -eq 1 ] && X="${FLAG1:-}"
  [ $b -eq 2 ] && { CP="runner-classes:lib-cand/*"; X="${CAND_FLAGS:-}"; }
  [ $b -eq 3 ] && { CP="runner-classes:lib-cand/*"; X="$FLAG3"; }
  # -Dbench.cand anywhere in a process's options: that process runs the candidate engine too (candidate vs candidate + more)
  case "$X" in *-Dbench.cand*) CP="runner-classes:lib-cand/*";; esac
  SD=$SEED
  # -Dbench.seed=N: a different set of games for this process (a second sample instead of a replay)
  case "$X" in *-Dbench.seed=*) SD=$((SEED + $(echo "$X" | sed -n 's/.*-Dbench.seed=\([0-9]*\).*/\1/p')));; esac
  # combat diagnostics: four different-seed copies of the live engine and settings, full games, COMBAT lines on
  [ "${BENCH_MODE:-}" = combat ] && { CP="runner-classes:lib-base/*"; SD=$((SEED + b*100003)); X="-Dsisko.combatLog=true -Dfull=true -Dsisko.loopLimit=200 -Dsisko.comboShortcut=true -Dsisko.combos=decks/combos.txt.gz -Dsisko.payoffs=decks/payoffs.txt -Dsisko.runawayWipe=true -Dsisko.concedePower=2 -Dsisko.concedeRatio=3 ${FLAG0:-}"; }   # combat mode: FLAG0 applies to all four (e.g. -Dsisko.sacLog=true)
  # -Daidbg=@ in the options: log the AI's cast decision for every card of the tested deck each time it considers one
  # (Forge's AIDBG lines), folded into counts per card, decision and phase (AIDBGSUM lines) so the log stays small
  X=${X//-Daidbg=@/-Daidbg=$D}
  # split the options like a shell would, honouring quotes, so a value with spaces stays one option:
  # "-Dsisko.slotSwap=Kess|Sol Ring|Arcane Signet" (xargs parses quotes; nothing is executed)
  XA=(); [ -n "$X" ] && mapfile -t XA < <(printf '%s' "$X" | xargs -n1 printf '%s\n')
  ( timeout ${MIN}m $JAVA -Xmx3g -Xms3g -XX:+UseParallelGC -XX:-DontCompileHugeMethods -Dsisko.breakLoops=true $JX -Dsisko.mc=off -Dsisko.oppMc=off "${XA[@]}" -Daudit=$D \
    -Dstart=0 -cp "$CP" Run $RES 1000 $SD 900 nolog $(dk $D) $OPP 2> out/b${b}_$S.err \
    | awk '/^ *AIDBG /{ sub(/^ *AIDBG /,""); split($0,a," :: "); split(a[2],d," phase="); n[a[1]"|"d[1]"|"d[2]]++; next } { print; fflush() }
           END { for (k in n) print "AIDBGSUM " k "|" n[k] }' > out/b${b}_$S.log ) &
done
wait
echo "$(grep -c '^G' out/b0_$S.log) $(grep -c '^G' out/b1_$S.log) $(grep -c '^G' out/b2_$S.log) $(grep -c '^G' out/b3_$S.log) games (b0 b1 b2 b3), deck $D"
