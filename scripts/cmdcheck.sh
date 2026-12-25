#!/bin/bash
# Commander check (2026-12-09): can the AI play commanders Forge marks AI:RemoveDeck:All? Each test deck (decks/cmdcheck/)
# plays MIN minutes on 4 processes against the bracket 3 pool: 2 with our fix (flagged cards judged like any other, the
# default) and 2 with -Dsisko.remDeckHeuristics=false (Forge's old filter: such cards never cast or activated).
# Usage: scripts/cmdcheck.sh MIN "deck1 deck2 ..."
set -u
MIN=$1; DECKS=($2)
RES=forge/forge-gui/res; CP="runner-classes:lib/*"; GT=900
dk() { for n in "$@"; do for d in decks/$n.dck decks/ref/$n.dck decks/cmdcheck/$n.dck; do [ -f "$d" ] && { echo -n "$d "; break; }; done; done; }
POOL=($(jq -r '.pools["3b"].decks[]' decks/lab.json))
BASE="-Xmx3g -XX:+UseParallelGC -XX:-DontCompileHugeMethods -Dsisko.breakLoops=true -Dsisko.loopLimit=200 -Dsisko.comboShortcut=true -Dsisko.combos=decks/combos.txt.gz -Dsisko.payoffs=decks/payoffs.txt -Dsisko.runawayWipe=true -Dsisko.valueSac=true -Dsisko.bareEngines=true -Dsisko.tutorValues=decks/values -Dsisko.tutorValuesLive=out/calib/values -Dsisko.adNauseam=true -Dsisko.adNauseamAnyTime=true -Dsisko.protectAll=true -Dsisko.channel=true -Dsisko.concedePower=2 -Dsisko.concedeRatio=3 -Dsisko.smartCombat=all -Dsisko.attackMode=hybPR -Dsisko.lifeAware=true -Dsisko.doomed=false -Dsisko.alone=voltron -Dsisko.voltron=true -Dsisko.profile=Default -Dsisko.oppProfile=Default -Dsisko.mc=on -Dsisko.oppMc=off -DroundCap=0 -DforceBand=0 -Dallseats=1 -Dsisko.debugCommander=true -Dsisko.debugInstants=true -Dsisko.debugTurns=true"
mkdir -p out/calib/values
for D in "${DECKS[@]}"; do
  for p in 0 1 2 3; do
    MODE=new; XF=""; [ $p -ge 2 ] && [ "${MODES:-both}" = both ] && { MODE=old; XF="-Dsisko.remDeckHeuristics=false"; }
    timeout ${MIN}m java $BASE $XF -Daudit=$D -Dstart=$((p*1000)) "-Dstrat=$D=@audit" -cp "$CP" Run $RES 100000 $((31000+p)) $GT nolog $(dk $D) $(dk "${POOL[@]}") > out/${D}_${MODE}_$p.log 2>out/${D}_${MODE}_$p.err &
  done; wait
done
DECKS="${DECKS[*]}" python3 scripts/cmdcheck_report.py
