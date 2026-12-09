#!/bin/bash
# Lookahead clock bench (overnight 2026-12-08): the tested deck's lookahead under three clocks, same decks, same seeds:
#   T  time-based (today), also measuring real lookahead costs by board size (-Dsisko.detCalib)
#   D  deterministic, one flat cost (fitted on the runners: 132 ms per rollout set-up + 104 ms per step)
#   S  deterministic, costs scaled by board size (fitted from T's own measurements)
# Each phase plays MIN minutes on 4 processes (one tested deck each) against the bracket 3 pool. -Dsisko.mcStats records
# lookahead decisions, rollouts and time by turn. Usage: scripts/clockbench.sh SEEDBASE MIN "deck1 deck2 deck3 deck4"
set -u
SB=$1; MIN=$2; DECKS=($3)
RES=forge/forge-gui/res; CP="runner-classes:lib/*"; GT=900
dk() { for n in "$@"; do [ -f "decks/$n.dck" ] && echo "decks/$n.dck" || echo "decks/ref/$n.dck"; done | tr '\n' ' '; }
POOL=($(jq -r '.pools["3"].decks[]' decks/lab.json))
BASE="-Xmx3g -XX:+UseParallelGC -XX:-DontCompileHugeMethods -Dsisko.breakLoops=true -Dsisko.loopLimit=200 -Dsisko.comboShortcut=true -Dsisko.combos=decks/combos.txt.gz -Dsisko.payoffs=decks/payoffs.txt -Dsisko.runawayWipe=true -Dsisko.valueSac=true -Dsisko.bareEngines=true -Dsisko.tutorValues=decks/values -Dsisko.tutorValuesLive=out/calib/values -Dsisko.adNauseam=true -Dsisko.adNauseamAnyTime=true -Dsisko.protectAll=true -Dsisko.channel=true -Dsisko.concedePower=2 -Dsisko.concedeRatio=3 -Dsisko.smartCombat=all -Dsisko.attackMode=hybPR -Dsisko.lifeAware=true -Dsisko.doomed=false -Dsisko.alone=voltron -Dsisko.voltron=true -Dsisko.profile=Default -Dsisko.oppProfile=Default -Dsisko.mc=on -Dsisko.oppMc=off -DroundCap=0 -DforceBand=0 -Dsisko.mcStats=true"
mkdir -p out/calib/values
phase() {   # name, extra flags
  for p in 0 1 2 3; do D=${DECKS[$p]}; OPP=$(dk $(printf '%s\n' "${POOL[@]}" | grep -vx "$D"))
    timeout ${MIN}m java $BASE $2 -Daudit=$D -Dstart=$((p*1000)) "-Dstrat=$D=@audit" -cp "$CP" Run $RES 100000 $((SB+p)) $GT nolog $(dk $D) $OPP > out/$1_$p.log 2>out/$1_$p.err &
  done; wait
}
phase T "-Dsisko.detCalib=true"
SIZES=$(python3 - <<'P'
import glob
S = {b: [0.0] * 5 for b in range(4)}
for f in glob.glob("out/T_*.err"):
    for l in open(f, errors="replace"):
        if l.startswith("DETCALB "):
            v = l.split(); S[int(v[1])] = [a + float(x) for a, x in zip(S[int(v[1])], v[2:7])]
st, ro = [], []
for b in range(4):
    n, sx, sy, sxy, sxx = S[b]
    if n > 20 and n * sxx - sx * sx > 0:
        k = (n * sxy - sx * sy) / (n * sxx - sx * sx); a = (sy - k * sx) / n
        st.append(max(1, int(k))); ro.append(max(1, int(a)))
    else:
        st.append(st[-1] if st else 104000000); ro.append(ro[-1] if ro else 132000000)
print(",".join(map(str, st)), ",".join(map(str, ro)))
P
)
read STEPS ROLLS <<< "$SIZES"; echo "size-scaled costs: steps $STEPS rollouts $ROLLS" | tee out/sizes.txt
phase D "-Dsisko.detClock=true"
phase S "-Dsisko.detClock=true -Dsisko.detStepBySize=$STEPS -Dsisko.detRolloutBySize=$ROLLS"
DECKS="${DECKS[*]}" python3 scripts/clockbench_report.py
