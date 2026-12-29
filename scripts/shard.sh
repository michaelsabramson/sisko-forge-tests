#!/bin/bash
# game processes per runner: the request's "ppr" (2 since Dec 25, 2026; 4 before: the 4 cores gave only ~1.3x the games of
# one process and made every game ~3x slower). Arms are spread round-robin across all processes in the run,
# so each arm gets an equal share. Each process has its own game range and seed.
set -u
S=$1; MIN=$2
REQ=tests/request.json
scripts/privdecks.sh unpack || exit 1   # private decks (encrypted with the request)
BAND=$(jq -r '.band // 0' $REQ)
RUN=($(jq -r '.arms|to_entries[]|select(.value.cached!=true)|.key' $REQ)); N=${#RUN[@]}
SB=$(jq -r '.seedbase // 7000' $REQ)
[ $N -eq 0 ] && exit 0
RES=forge/forge-gui/res; CP="runner-classes:lib/*"
# "Lite" AI profile for cost studies (a request's "profile": "Lite"): Default with a smaller lookahead budget, 3 lines x 2 samples
# and 150 ms per decision (700 ms per turn) instead of 5 x 4 and 450 ms (2 s). Written here, so the engine (forge.patch) is unchanged.
[ -f $RES/ai/Default.ai ] && sed -e 's/^FLAT_MC_MAX_CANDIDATES=.*/FLAT_MC_MAX_CANDIDATES=3/' -e 's/^FLAT_MC_ROLLOUTS_PER_CANDIDATE=.*/FLAT_MC_ROLLOUTS_PER_CANDIDATE=2/' \
  -e 's/^FLAT_MC_DECISION_BUDGET_MS=.*/FLAT_MC_DECISION_BUDGET_MS=150/' -e 's/^FLAT_MC_TURN_BUDGET_MS=.*/FLAT_MC_TURN_BUDGET_MS=700/' \
  -e 's/^FLAT_MC_EXTRA_ROUNDS=.*/FLAT_MC_EXTRA_ROUNDS=1/' -e 's/^FLAT_MC_TARGET_VARIANTS=.*/FLAT_MC_TARGET_VARIANTS=1/' \
  -e 's/^FLAT_MC_EXTRA_CANDIDATES=.*/FLAT_MC_EXTRA_CANDIDATES=1/' $RES/ai/Default.ai > $RES/ai/Lite.ai
# a deck name resolves to decks/<name>.dck, or decks/ref/<name>.dck for reference decks (power ladder)
dk() { for n in "$@"; do [ -f "decks/$n.dck" ] && echo "decks/$n.dck" || echo "decks/ref/$n.dck"; done | tr '\n' ' '; }
OPP=$(dk $(jq -r '(.opponents // ["Atraxa","Prossh","UrDragon","Edgar","Meren"])[]' $REQ))
FULL=""; [ "$(jq -r '.full // false' $REQ)" = "true" ] && FULL="-Dfull=true"
mkdir -p out
if [ "$(jq -r '.earlystop // false' $REQ)" = "true" ] && [ -n "${GITHUB_RUN_ID:-}" ]; then
  # early stop: an early read marks the run settled with the ref refs/stop/<run>; poll it over plain git (public repo,
  # outside the API's hourly limit) and tell the game processes to start no new games
  ( sleep 120; while [ ! -f out/shard.done ]; do
      refs=$(git ls-remote "https://github.com/${MAIN_REPO:-$GITHUB_REPOSITORY}" "refs/stop/${MAIN_RUN:-$GITHUB_RUN_ID}" "refs/stopat/${MAIN_RUN:-$GITHUB_RUN_ID}/*" 2>/dev/null)
      echo "$refs" | grep -q "refs/stop/" && { touch out/STOP; echo "$(date -u +%T) stop seen" >> out/claims.log; break; }
      # projected stop: the latest early read's estimate of when the answer is settled (refs/stopat/<run>/<read>_<time>)
      at=$(echo "$refs" | grep -o "refs/stopat/[^ ]*" | sed 's|.*/||' | sort -t_ -k1,1n | tail -1 | cut -d_ -f2)
      [ -n "$at" ] && [ "$(date +%s)" -ge "$at" ] && { touch out/STOP; echo "$(date -u +%T) projected stop reached" >> out/claims.log; break; }
      sleep 60
    done ) &
fi
if { [ "$(jq -r '.mode // "swap"' $REQ)" = "audit" ] || [ "$(jq -r '.record_all // false' $REQ)" = "true" ]; } && [ -n "${GITHUB_RUN_ID:-}" ]; then
  # mid-run tutor calibration: early reads publish the tested deck's card values as refs/calib/<run>/<n> (peek.yml);
  # fetch the newest into out/calib/values, which the engine reads through -Dsisko.tutorValuesLive
  mkdir -p out/calib/values
  ( sleep 120; last=""; while [ ! -f out/shard.done ]; do
      R="${MAIN_RUN:-$GITHUB_RUN_ID}"; U="https://github.com/${MAIN_REPO:-$GITHUB_REPOSITORY}"
      top=$(git ls-remote "$U" "refs/calib/$R/*" 2>/dev/null | awk '{print $2}' | sort -t/ -k4,4n | tail -1)
      if [ -n "$top" ] && [ "$top" != "$last" ] && git fetch -q --depth 1 "$U" "$top" 2>/dev/null; then
        T=$(mktemp -d); git archive FETCH_HEAD | tar -x -C "$T"
        [ -f "$T/values.enc" ] && mkdir -p "$T/values" && openssl enc -d -aes-256-cbc -pbkdf2 -pass env:LOG_KEY -in "$T/values.enc" | tar xzf - -C "$T/values"
        cp "$T"/values/*.json out/calib/values/ \
          && last=$top && echo "$(date -u +%T) tutor values from $top" >> out/claims.log; rm -rf "$T"
      fi
      sleep 60
    done ) &
fi
if [ -n "${MAIN_RUN:-}" ]; then
  # helper runners (another account): a cancelled or finished main run doesn't reach them, so check every 2 minutes and
  # quit when it's over (the main run's results no longer need these games). The main run leaves the ref
  # refs/done/<run> when it's cancelled or finished; that is read over plain git (public repo), which costs no API
  # requests. (2026-11-30: polling the run's status through the API from 58 helpers took ~1,700 requests an hour out of
  # the owner's personal limit, which the Deck Lab app shares.) The API is still asked every 16 minutes as a fallback.
  ( sleep 120; n=0; while [ ! -f out/shard.done ]; do
      over=""
      git ls-remote "https://github.com/${MAIN_REPO}" "refs/done/${MAIN_RUN}" 2>/dev/null | grep -q . && over=1
      n=$((n + 1))
      if [ -z "$over" ] && [ $((n % 8)) -eq 0 ]; then
        st=$(curl -fsS -H "Authorization: Bearer ${GH_TOKEN:-}" "https://api.github.com/repos/${MAIN_REPO}/actions/runs/${MAIN_RUN}" 2>/dev/null | jq -r '.status // empty')
        [ "$st" = "completed" ] && over=1
      fi
      [ -n "$over" ] && { touch out/STOP; pkill -f "Run forge"; echo "$(date -u +%T) main run over: stopped" >> out/claims.log; break; }
      sleep 120
    done ) &
fi
GT=$(jq -r '.game_timeout // 240' $REQ)   # seconds of real time before Forge cuts a game off (a "stall"); 240 since Dec 11, 2026 (120 cut off ~5% of games)
RC=$(jq -r '.round_cap // 0' $REQ)        # rounds before an unfinished game ends as a draw (0 = none)
PLAN=""
if [ "$(jq -r '.adaptive // false' $REQ)" = "true" ] && [ -n "${GITHUB_RUN_ID:-}" ]; then
  # adaptive Rank: the run's early reads publish plans/<run>.json (which cards to force, how often); keep a local copy
  # the game processes read before each game. No plan yet = normal shuffled games.
  PLAN="-Dplan=$PWD/out/plan.txt"; R=${MAIN_RUN:-$GITHUB_RUN_ID}
  # tail Rank: the plan's cards are dealt into the first 10 cards (a normal game where the card shows up early), not forced into the hand
  # Each process plays its share of the first block of normal games (tail_n0), then waits for the run's first early read
  # to publish the targeting plan (Run.waitForPlan), polled every 20 s instead of 90.
  PLANPOLL=90
  if [ "$(jq -r '.tail_rank // false' $REQ)" = "true" ]; then
    PLAN="$PLAN -Dearly=true -DtailN0=$(jq -r '.tail_n0 // 0' $REQ)"; PLANPOLL=20
  fi
  ( while true; do
      if git fetch -q --depth=1 "https://github.com/${MAIN_REPO:-$GITHUB_REPOSITORY}" main 2>/dev/null &&
         git show "FETCH_HEAD:plans/$R.json" 2>/dev/null | jq -r '.weights|to_entries[]|"\(.value)\t\(.key)"' > out/plan.tmp 2>/dev/null &&
         [ -s out/plan.tmp ]; then
        cmp -s out/plan.tmp out/plan.txt || { mv out/plan.tmp out/plan.txt; echo "$(date -u +%T) plan $(tr '\n' ' ' < out/plan.txt)" >> out/claims.log; }
      fi
      pgrep -f "Run forge" >/dev/null || [ ! -f out/started ] || break
      sleep $PLANPOLL
    done ) &
fi
start_proc() {   # slot, arm, generation (0 = the run's first assignment; 1+ = a refill after the slot's own arm ran out)
  local p=$1 i=$2 gen=$3; k=$((S*4+p))
  D=$(jq -r ".arms[$i].deck" $REQ); C=$(jq -r ".arms[$i].card" $REQ)
  XF=$(jq -r ".arms[$i].flags // \"\"" $REQ)   # settings tests: this arm's own Java flags (dispatch.py mode "settings")
  PROF=$(jq -r ".arms[$i].profile // .profile // \"Default\"" $REQ); OPROF=$(jq -r ".opp_profile // \"Default\"" $REQ); MC=$(jq -r ".arms[$i].mc // .mc // \"off\"" $REQ); OMC=$(jq -r ".opp_mc // \"off\"" $REQ)
  AO=$OPP; [ -n "$(jq -r ".arms[$i].opponents // empty | length" $REQ)" ] && AO=$(dk $(jq -r ".arms[$i].opponents[]" $REQ))   # per-deck opponents (ladder)
  # whole-pool ladder (opponents_all): every process draws its pods from every deck in the pool but this one, so every
  # process samples the same field (a per-process subset would give each process its own slightly different pool)
  [ "$(jq -r '.opponents_all // false' $REQ)" = "true" ] && AO=$(echo $OPP | tr ' ' '\n' | grep -v "/$D.dck$" | tr '\n' ' ')
  # fully random seats (initial database build): each game's four seats are drawn at random from the WHOLE pool (Run
  # -Dfixed=0); D is just the first deck of a shuffled list (log names, tutor calibration)
  RS=""; if [ "$(jq -r '.random_seats // false' $REQ)" = "true" ]; then
    PICK=($(echo $OPP | tr ' ' '\n' | shuf)); D=$(basename ${PICK[0]} .dck); AO="${PICK[*]:1}"; RS="-Dfixed=0"; fi
  AUD="-Daudit=$D"; [ "$(jq -r '.mode // "swap"' $REQ)" = "package" ] && AUD="";   # opening cards logged for the Rank (package games force a rotating card)
  # speed variants ("jvm", comma-separated): gc1 = one GC thread per process, xms = start at full heap, j25 = Java 25 with
  # compact object headers, nolog = skip game-log formatting (forge.patch), p3 = 3 game processes on this runner
  # default j25,xms (speed test 2026-11-26: about +6% each vs plain Java 21); "base" runs plain Java 21
  # -XX:-DontCompileHugeMethods (always): lets Java compile Forge's huge rules methods (CardProperty.cardHasProperty is
  # far past the size Java otherwise leaves interpreted); engine bench 2026-11-26: 14% more games, outcomes unchanged
  # -Dsisko.breakLoops (always, forge.patch): a runaway trigger chain (Scute Swarm, Charismatic Conqueror, Dragon's Hoard,
  # Archon of Sun's Grace) drops the repeating trigger instead of drawing the whole game; bench: 3.7% of games -> 0
  # -Dsisko.loopLimit=200: a trigger counts as looping after 200 repeats in one chain, not Forge's 50, so real long chains
  # (Moldervine Reclamation as 60 tokens die) finish
  # -Dsisko.comboShortcut (forge.patch, ComboShortcut): known winning combos (decks/combos.txt, from Commander Spellbook
  # via scripts/fetchcombos.py + combolist.py) go on the stack once assembled; opponents can answer; resolves = win
  # combos.txt.gz: Commander Spellbook's whole database (scripts/combodb.py, combolist.py); payoffs.txt: engine payoffs
  # (scripts/payoffs.py). -Dsisko.runawayWipe: the AI casts a held board wipe at a runaway board. Concession at 2x power /
  # 3x creatures, held while an opponent can cast a wipe (bench 2026-11-27: fewest time-limit hits, win rates unchanged)
  # -Dsisko.modelPlanner=true (Dec 23, user OK): the planner pilot at every seat: lines on game copies scored by the seat
  # model (each player's own state; a player's share of the table's win chance), plus combo completion/equip, combo tutors
  # and combo protection (champion defaults). About 2x the game time of the rules pilot.
  # -Dsisko.smartCombat (forge.patch, SmartCombat): multiplayer attack planner for every seat. Lethal on anyone when the
  # rest can't kill us back; leading: free attacks and open players; behind: reads each opponent's own target choice, so the
  # crack-back check only counts who is likely to swing at us; lifeAware keeps a bigger reserve at low life. Bench
  # 2026-11-29: win rates unchanged vs Forge's attacks, lethal taken 71% vs 40%, games ~30% faster.
  # Voltron (alone=voltron, voltron): exalted / attack-alone decks and creatures carrying 2+ of our own equipment/auras (or a
  # geared commander) send the big threat every turn it survives a block (bench: Rafiq 31%, back from 13%; Tuvasa 30-32%).
  # Attack triggers are predicted per target (Agent of the Shadow Thieves), and such a creature goes to the player its trigger rewards.
  JV=",$(jq -r ".arms[$i].jvm // .jvm // \"j25,xms\"" $REQ),"; JX=""; JAVA=java
  case $JV in *,gc1,*) JX="$JX -XX:ParallelGCThreads=1";; esac
  case $JV in *,xms,*) JX="$JX -Xms3g";; esac
  JX="$JX -Dsisko.nolog=true"   # headless runs never read Forge's game log (Dec 25, 2026: same games, 2–8% faster); was opt-in ("nolog")
  case $JV in *,j25,*) [ -n "${JAVA_HOME_25_X64:-}" ] && { JAVA="$JAVA_HOME_25_X64/bin/java"; JX="$JX -XX:+UseCompactObjectHeaders"; };; esac
  case $JV in *,p3,*) [ $p -eq 3 ] && [ $gen -eq 0 ] && return 1;; esac
  # CPU profile (request "profile_jfr"): the first runner's first two processes record 10 minutes, after a 3-minute warm-up
  [ "$(jq -r '.profile_jfr // false' $REQ)" = "true" ] && [ "$S" = "0" ] && [ $p -lt 2 ] && [ $gen -eq 0 ] && JX="$JX -XX:StartFlightRecording=delay=3m,duration=10m,filename=out/rec_$k.jfr,settings=profile"
  [ "$C" = "@audit" ] && AUD="-Daudit=$D"; [ "$C" = "@usage" ] && AUD="-Daudit=$D -Dusage=1"; [ "$(jq -r ".arms[$i].usage // false" $REQ)" = "true" ] && AUD="-Daudit=$D -Dusage=1"
  # every seat recorded (database runs; Rankings that feed the database) and fully random seats (database build): added
  # after the Rank/usage settings above, which reset AUD
  { [ "$(jq -r '.record_all // false' $REQ)" = "true" ] || [ "$(jq -r '.feed_db // false' $REQ)" = "true" ]; } && AUD="$AUD -Dallseats=1"   # every seat's kept hand + cards seen (database ladder)
  AUD="$AUD $RS"
  # slot-test replays (arm "slot_swap": "Deck|Old card|New card", forge.patch Match.java): passed as one quoted option,
  # so card names with spaces or apostrophes stay intact
  SWAP=$(jq -r ".arms[$i].slot_swap // empty" $REQ)
  # precision-sized runs: this runner's processes on the same arm share one pool of games (quota x processes),
  # so the runner finishes together instead of waiting on whichever process drew the slowest games
  Q=$(jq -r ".quota[$i] // 0" $REQ); POOL=""; B=$(jq -r ".batch[$i] // 0" $REQ 2>/dev/null || echo 0)
  M=0; for q in 0 1 2 3; do kk=$((S*4+q)); [ "$(jq -r ".procs[$kk] // -1" $REQ)" = "$i" ] && M=$((M+1)); done
  LOGN=arm${i}_${k}; SEED=$((SB+k)); TO=${MIN}m; STARTG=$((k*1000)); NG=1000; SMAP=""
  # paired games (request "paired", scripts/dispatch.py): the processes with the same pair index play the same seeds and
  # game numbers, one list each; a changed list is the base list with its cut cards' slots taken by the new cards
  # (forge.patch Match.java -Dsisko.slotBlank), under the base list's name, so every shuffle and opponent matches
  PK=$(jq -r ".pairk[$k] // -1" $REQ)
  if [ "$(jq -r '.paired // false' $REQ)" = "true" ] && [ "$PK" != "-1" ] && [ $gen -eq 0 ]; then
    SEED=$((SB+PK)); STARTG=$((PK*1000)); NG=$(( Q > 0 ? Q : 1000 )); Q=0; B=0
    PA=$(jq -r ".arms[$i].play_as // empty" $REQ); [ -n "$PA" ] && D=$PA
    SMAP=$(jq -r ".arms[$i].slot_map // empty" $REQ)
  fi
  if [ $gen -gt 0 ]; then
    # refill: a fresh pool holding the batch just claimed for arm i, claiming more of arm i's batches as it runs dry;
    # its own seeds and log, and only the minutes the run has left
    LOGN=arm${i}_${k}r$gen; SEED=$((SB+k+100000*gen)); TO=$(( END - $(date +%s) ))s
    POOL="-Dpool=out/pool_${i}_r${p}_$gen -DpoolMax=$B -Dbatch=$B -DbatchArm=$i -DbatchRunner=$S"
  elif [ "$B" -gt 0 ] 2>/dev/null && [ -n "${GITHUB_RUN_ID:-}" ]; then
    # batches: the runner's processes on this arm share a pool that starts with their first-round games and
    # claims small batches from the whole run as it runs dry
    FIRST=$(jq -r ".first[$i] // 0" $REQ)
    POOL="-Dpool=out/pool_$i -DpoolMax=$((FIRST*M)) -Dbatch=$B -DbatchArm=$i -DbatchRunner=$S"
  elif [ "$Q" -gt 0 ] 2>/dev/null; then
    POOL="-Dpool=out/pool_$i -DpoolMax=$((Q*M))"
  fi
  timeout $TO $JAVA -Xmx3g -XX:+UseParallelGC -XX:-DontCompileHugeMethods -Dsisko.breakLoops=true -Dsisko.loopLimit=200 -Dsisko.comboShortcut=true -Dsisko.combos=decks/combos.txt.gz -Dsisko.payoffs=decks/payoffs.txt -Dsisko.runawayWipe=true -Dsisko.valueSac=true -Dsisko.bareEngines=true -Dsisko.tutorValues=decks/values -Dsisko.tutorValuesLive=out/calib/values -Dsisko.adNauseam=true -Dsisko.adNauseamAnyTime=true -Dsisko.protectAll=true -Dsisko.channel=true -Dsisko.concedePower=2 -Dsisko.concedeRatio=3 -Dsisko.smartCombat=all -Dsisko.attackMode=hybPR -Dsisko.lifeAware=true -Dsisko.doomed=false -Dsisko.alone=voltron -Dsisko.voltron=true -Dsisko.modelPlanner=true $JX $XF -Dsisko.profile=$PROF -Dsisko.oppProfile=$OPROF -Dsisko.mc=$MC -Dsisko.oppMc=$OMC -DroundCap=$RC $PLAN $FULL $AUD $POOL -Dstart=$STARTG -DforceBand=$BAND ${SWAP:+"-Dsisko.slotSwap=$SWAP"} ${SMAP:+"-Dsisko.slotBlank=$SMAP"} "-Dstrat=$D=$C" -cp "$CP" Run $RES $NG $SEED $GT nolog $(dk $D) $AO > out/$LOGN.log 2>out/$LOGN.err &
  PID[$p]=$!
}
declare -a PID; END=$(( $(date +%s) + MIN*60 ))
PPR=$(jq -r '.ppr // 4' $REQ)   # game processes on this runner (dispatch.py PROCS_PER_RUNNER; requests without it: 4)
for p in 0 1 2 3; do
  [ $p -ge $PPR ] && continue
  k=$((S*4+p))
  if [ "$(jq '.procs|length' $REQ)" -gt "$k" ] 2>/dev/null; then i=$(jq -r ".procs[$k]" $REQ); else i=${RUN[$((k % N))]}; fi
  [ "$i" = "-1" ] && continue
  start_proc $p $i 0
done
touch out/started
# refill (batched runs): a process that has run out of its own arm's games takes a batch from another arm that still has
# unclaimed batches, so runners on a fast arm don't sit idle while a slow arm finishes. Speed experiments
# ("refill": false) keep each runner on its own arm.
NA=$(jq '.arms|length' $REQ)
if [ "$(jq -r '.refill // true' $REQ)" = "true" ] && [ -n "${GITHUB_RUN_ID:-}" ] && [ "$(jq '[.batches // [] | .[] | select(. > 0)] | length' $REQ)" -gt 0 ]; then
  gen=0
  while :; do
    busy=0
    for p in 0 1 2 3; do
      [ -z "${PID[$p]:-}" ] && continue
      kill -0 "${PID[$p]}" 2>/dev/null && { busy=1; continue; }
      PID[$p]=""
      [ -f out/STOP ] && continue
      [ $(( END - $(date +%s) )) -lt 240 ] && continue
      for d in $(seq 0 $((NA-1))); do
        j=$(( (S + p + d) % NA ))
        [ "$(jq -r ".batches[$j] // 0" $REQ)" -gt 0 ] 2>/dev/null || continue
        [ "$(jq -r ".arms[$j].cached // false" $REQ)" = "true" ] && continue
        [ -f out/.done_$j ] && continue
        if [ "$(scripts/claimbatch.sh $j $S | tail -1)" = "1" ]; then
          gen=$((gen+1)); echo "$(date -u +%T) slot $p refilled with arm $j" >> out/claims.log
          start_proc $p $j $gen && busy=1; break
        else touch out/.done_$j; fi
      done
    done
    [ $busy -eq 0 ] && break
    sleep 15
  done
fi
# wait for the game processes only: the watchers in the background run until out/shard.done exists, so a plain
# "wait" here would wait on them forever
while pgrep -f "Run forge" >/dev/null; do sleep 10; done
if ls out/rec_*.jfr >/dev/null 2>&1; then
  for r in out/rec_*.jfr; do "${JAVA_HOME:+$JAVA_HOME/bin/}jfr" print --events jdk.ExecutionSample "$r"; done | python3 scripts/jfrsummary.py > out/profile.txt 2>&1
fi
touch out/profile.done
touch out/shard.done
