#!/bin/bash
# Experiment runner (EXPERIMENTS.md): one tested deck, every arm on the same seeds, MIN minutes.
#   ARMS (JSON from experiment_plan.py) in the environment; engines in eng-<ref>/{lib,runner} (experiment.yml).
#   scripts/experiment.sh SEEDBASE MIN DECK
# Card data: forge-<ref>/forge-gui/res (each engine its own). Logs: out/<arm>_<deck>_<process>.log. 4 processes per runner, split evenly between arms (4 arms: 1 each; 2 arms: 2).
set -u
SB=$1; MIN=$2; D=$3
GT=900
BASE="-Xmx3g -XX:+UseParallelGC -XX:-DontCompileHugeMethods -Dsisko.breakLoops=true -Dsisko.loopLimit=200 -Dsisko.comboShortcut=true -Dsisko.combos=decks/combos.txt.gz -Dsisko.payoffs=decks/payoffs.txt -Dsisko.runawayWipe=true -Dsisko.valueSac=true -Dsisko.bareEngines=true -Dsisko.tutorValues=decks/values -Dsisko.tutorValuesLive=out/calib/values -Dsisko.adNauseam=true -Dsisko.adNauseamAnyTime=true -Dsisko.protectAll=true -Dsisko.channel=true -Dsisko.concedePower=2 -Dsisko.concedeRatio=3 -Dsisko.smartCombat=all -Dsisko.attackMode=hybPR -Dsisko.lifeAware=true -Dsisko.doomed=false -Dsisko.alone=voltron -Dsisko.voltron=true -Dsisko.profile=Default -Dsisko.oppProfile=Default -Dsisko.mc=on -Dsisko.oppMc=off -DroundCap=0 -DforceBand=0"
mkdir -p out/calib/values
[ -d backend/decks ] || { echo "experiment: backend decks missing (the database field needs them)"; exit 1; }
# the field: 120 database-pool lists from the seed (same for every arm and process on this runner), tested deck excluded
X0=$(python3 -c "import json,os;x=json.load(open('backend/games/exclude.json')).get('*',{}) if os.path.exists('backend/games/exclude.json') else {};print(' '.join(set(x.get('hold_out',[]))|set(x.get('skip_decks',[]))))")
OPP=$(ls backend/decks | grep -E '^(EDH|TD|ARC)-.*\.dck$' | sed 's/\.dck$//' | grep -vxF -f <(printf '%s\n' $X0 "$D") | shuf -n 120 --random-source=<(yes $SB) | sed 's#^#decks/ref/#;s#$#.dck#' | tr '\n' ' ')
mkdir -p out; echo "database pool, $(echo $OPP | wc -w) opponents" | tee out/field_$D.txt
TD=decks/$D.dck; [ -f $TD ] || TD=decks/ref/$D.dck
N=$(echo "$ARMS" | jq length); P=$((4 / N)); [ $P -lt 1 ] && P=1
for i in $(seq 0 $((N-1))); do
  NAME=$(echo "$ARMS" | jq -r ".[$i].name"); REF=$(echo "$ARMS" | jq -r ".[$i].ref" | tr '/' '_'); FL=$(echo "$ARMS" | jq -r ".[$i].flags")
  for p in $(seq 0 $((P-1))); do
    RES=forge-$REF/forge-gui/res
    timeout ${MIN}m java $BASE $FL -Daudit=$D -Dstart=$((p*1000)) "-Dstrat=$D=@audit" -cp "eng-$REF/runner:eng-$REF/lib/*" Run $RES 100000 $((SB+p)) $GT nolog $TD $OPP > out/${NAME}_${D}_$p.log 2>out/${NAME}_${D}_$p.err &
  done
done; wait
true
