#!/bin/bash
# Pilot bench (2026-12-10): strength and speed of the pilot engine (commander piloting fixes) against main's, on normal
# decks. Per runner: one tested deck (lookahead on, the pool's decks off, as in rankings), 2 processes on main's engine
# and 2 on the pilot's, same seeds, MIN minutes. Usage: scripts/pilotbench.sh SEEDBASE MIN DECK
set -u
SB=$1; MIN=$2; D=$3
RES=forge/forge-gui/res; GT=900
dk() { for n in "$@"; do [ -f "decks/$n.dck" ] && echo "decks/$n.dck" || echo "decks/ref/$n.dck"; done | tr '\n' ' '; }
POOL=($(jq -r '.pools["3"].decks[]' decks/lab.json))
BASE="-Xmx3g -XX:+UseParallelGC -XX:-DontCompileHugeMethods -Dsisko.breakLoops=true -Dsisko.loopLimit=200 -Dsisko.comboShortcut=true -Dsisko.combos=decks/combos.txt.gz -Dsisko.payoffs=decks/payoffs.txt -Dsisko.runawayWipe=true -Dsisko.valueSac=true -Dsisko.bareEngines=true -Dsisko.tutorValues=decks/values -Dsisko.tutorValuesLive=out/calib/values -Dsisko.adNauseam=true -Dsisko.adNauseamAnyTime=true -Dsisko.protectAll=true -Dsisko.channel=true -Dsisko.concedePower=2 -Dsisko.concedeRatio=3 -Dsisko.smartCombat=all -Dsisko.attackMode=hybPR -Dsisko.lifeAware=true -Dsisko.doomed=false -Dsisko.alone=voltron -Dsisko.voltron=true -Dsisko.profile=Default -Dsisko.oppProfile=Default -Dsisko.mc=on -Dsisko.oppMc=off -DroundCap=0 -DforceBand=0"
mkdir -p out/calib/values
OPP=$(dk $(printf '%s\n' "${POOL[@]}" | grep -vx "$D"))
for p in 0 1; do for arm in main pilot; do
  X=""; [ $arm = pilot ] && X="${PILOT_FLAGS:-}"   # settings tried on the pilot arm only (e.g. -Dsisko.mc=max), Dec 14, 2026
  timeout ${MIN}m java $BASE $X -Daudit=$D -Dstart=$((p*1000)) "-Dstrat=$D=@audit" -cp "runner-classes:lib-$arm/*" Run $RES 100000 $((SB+p)) $GT nolog $(dk $D) $OPP > out/${arm}_${D}_$p.log 2>out/${arm}_${D}_$p.err &
done; done; wait
