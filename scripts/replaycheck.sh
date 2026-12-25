#!/bin/bash
# Replay check for slot tests (IDEAS.md "Slot tests by replaying the Rank's games"): do replayed games reproduce?
#   A: 4 processes play N games of DECK against the bracket 3 pool, as a Rank does (seed 9000+p, games from p*1000)
#   B: each process replays ANOTHER process's games in reverse order (-DgameList): a fresh JVM with a different history
#   C: (optional "Old|New") the same replays with the slot swapped (-Dsisko.slotSwap)
# Prints how many replayed games match the originals (winner, turn, cards seen) and, for C, how outcomes change in games
# where the old card was / wasn't seen. Usage: scripts/replaycheck.sh DECK N ["Old card|New card"]
set -u
D=$1; N=$2; SW=${3:-}; XF=${4:-}
RES=forge/forge-gui/res; CP="runner-classes:lib/*"; GT=900
dk() { for n in "$@"; do [ -f "decks/$n.dck" ] && echo "decks/$n.dck" || echo "decks/ref/$n.dck"; done | tr '\n' ' '; }
OPP=$(dk $(jq -r '.pools["3b"].decks[]' decks/lab.json))
FL="-Xmx3g -XX:+UseParallelGC -XX:-DontCompileHugeMethods -Dsisko.breakLoops=true -Dsisko.loopLimit=200 -Dsisko.comboShortcut=true -Dsisko.combos=decks/combos.txt.gz -Dsisko.payoffs=decks/payoffs.txt -Dsisko.runawayWipe=true -Dsisko.valueSac=true -Dsisko.bareEngines=true -Dsisko.tutorValues=decks/values -Dsisko.tutorValuesLive=out/calib/values -Dsisko.adNauseam=true -Dsisko.adNauseamAnyTime=true -Dsisko.protectAll=true -Dsisko.channel=true -Dsisko.concedePower=2 -Dsisko.concedeRatio=3 -Dsisko.smartCombat=all -Dsisko.attackMode=hybPR -Dsisko.lifeAware=true -Dsisko.doomed=false -Dsisko.alone=voltron -Dsisko.voltron=true -Dsisko.profile=Default -Dsisko.oppProfile=Default -Dsisko.mc=on -Dsisko.oppMc=off -DroundCap=0 -DforceBand=0 -Daudit=$D $XF"
mkdir -p out/calib/values
for p in 0 1 2 3; do java $FL -Dstart=$((p*1000)) "-Dstrat=$D=@audit" -cp "$CP" Run $RES $N $((9000+p)) $GT nolog $(dk $D) $OPP > out/A_$p.log 2>out/A_$p.err & done; wait
python3 - <<'P'
import re
for p in range(4):
    gs=[int(m.group(1))-1 for m in re.finditer(r'^G(\d+) ', open(f'out/A_{p}.log').read(), re.M)]
    q=(p+1)%4; gq=[int(m.group(1))-1 for m in re.finditer(r'^G(\d+) ', open(f'out/A_{q}.log').read(), re.M)]
    open(f'out/list_{p}','w').write(''.join(f"{9000+q} {g}\n" for g in reversed(gq)))
P
for p in 0 1 2 3; do java $FL -DgameList=out/list_$p "-Dstrat=$D=@audit" -cp "$CP" Run $RES 0 0 $GT nolog $(dk $D) $OPP > out/B_$p.log 2>out/B_$p.err & done; wait
if [ -n "$SW" ]; then
  for p in 0 1 2 3; do java $FL -DgameList=out/list_$p "-Dsisko.slotSwap=$D|$SW" "-Dstrat=$D=@audit" -cp "$CP" Run $RES 0 0 $GT nolog $(dk $D) $OPP > out/C_$p.log 2>out/C_$p.err & done; wait
fi
D="$D" SW="$SW" python3 scripts/replaycheck_report.py
