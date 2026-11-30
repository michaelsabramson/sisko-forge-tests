#!/bin/bash
# Claim one more batch of games for arm $1 on runner $2. Prints 1 if this runner may play another batch, 0 when none are left.
#
# Each runner starts with a first round of games handed out by the dispatcher (no claim needed). The rest of the
# games are split into small numbered batches, claimed here by creating the ref refs/batches/<run>/<arm>-<n> with a
# plain git push that only succeeds if the ref doesn't exist yet (--force-with-lease=<ref>:), so if two runners try for
# the same batch exactly one succeeds. Claims and the list of claimed batches (git ls-remote) go over git, not the REST
# API: 2026-11-30, API claims from the 58 helper runners (on the owner's token) used up the owner's 5,000 requests an
# hour in ~20 minutes of a package test with ~950 batches, locking the Deck Lab app out. The API is the fallback.
# A runner first takes its own batches (n = runner, runner + shards, ...), then unclaimed ones from the end of the
# list, which belong to slower runners, so owners and helpers rarely collide.
# GitHub limits bursts of writes, so claims are spread out with a small random delay, and a "slow down" answer
# (secondary rate limit) is waited out and retried. If the API keeps failing, a runner plays its own batches anyway:
# never worse than a fixed share.
A=$1; S=$2; REQ=tests/request.json
NB=$(jq -r ".batches[$A] // 0" $REQ); SH=$(jq -r '.shards // 38' $REQ)
# on the helper organization's runners MAIN_* name the main repo's run (GitHub won't let a workflow override GITHUB_*)
R=${MAIN_REPO:-${GITHUB_REPOSITORY:?}}; RUN=${MAIN_RUN:-${GITHUB_RUN_ID:?}}; SHA=${MAIN_SHA:-${GITHUB_SHA:?}}
CUR=out/.home_$A; ERR=out/.claimerr_$A; LOG=out/claims.log

create() {
  local ref="refs/batches/$RUN/$A-$1"
  # the checkout's saved credentials are for its own repo (on helpers: another organization's), so clear them and
  # authenticate with this job's token in the URL
  if git -c "http.https://github.com/.extraheader=" push --porcelain --force-with-lease="$ref:" \
       "https://x-access-token:${GH_TOKEN}@github.com/$R" "$SHA:$ref" >"$ERR" 2>&1; then
    # every claim points at the same commit, so a push onto a batch someone already holds "succeeds" as up to date
    # ("=" in the porcelain output); only a newly created ref ("*") is ours
    grep -q $'^\*\t' "$ERR" && return 0
    echo "Reference already exists" >> "$ERR"; return 1
  fi
  sed -i 's#x-access-token:[^@]*@##g' "$ERR"   # never let the token reach claims.log (uploaded with the results)
  grep -q "stale info\|already exists" "$ERR" && { echo "Reference already exists" >> "$ERR"; return 1; }
  # git failed for another reason (network, missing object): try the API once
  gh api -X POST "repos/$R/git/refs" -f ref="$ref" -f sha="$SHA" --silent 2>>"$ERR"
}
# 0 = claimed, 1 = someone else has it, 2 = API trouble that didn't clear after waiting
try() {
  local wait=30
  for attempt in 1 2 3; do
    create "$1" && { echo "$(date -u +%T) arm $A batch $1 claimed" >> $LOG; return 0; }
    grep -q "Reference already exists\|HTTP 422" "$ERR" && return 1
    echo "$(date -u +%T) arm $A batch $1 attempt $attempt: $(head -c 200 "$ERR" | tr '\n' ' ')" >> $LOG
    sleep $wait; wait=$((wait * 2))
  done
  return 2
}

sleep $((RANDOM % 8))   # spread runners that finish at the same moment
j=$(cat "$CUR" 2>/dev/null || echo "$S")
while [ "$j" -lt "$NB" ]; do
  try "$j"; rc=$?
  echo $((j + SH)) > "$CUR"
  [ $rc -eq 0 ] && { echo 1; exit 0; }
  [ $rc -eq 2 ] && { echo "$(date -u +%T) arm $A batch $j played without a claim (API trouble)" >> $LOG; echo 1; exit 0; }
  j=$((j + SH))
done

taken=$(git ls-remote "https://github.com/$R" "refs/batches/$RUN/*" 2>/dev/null | awk '{print $2}' | grep "/$A-[0-9]*$" | sed 's#.*-##') \
  || taken=$(gh api "repos/$R/git/matching-refs/batches/$RUN/$A-" --paginate -q '.[].ref' 2>/dev/null | sed 's#.*-##') || { echo 0; exit 0; }
for k in $(seq $((NB - 1)) -1 0); do
  grep -qx "$k" <<< "$taken" && continue
  try "$k"; rc=$?
  [ $rc -eq 0 ] && { echo 1; exit 0; }
  [ $rc -eq 2 ] && { echo 0; exit 0; }   # can't reach the API: stop helping, our own work is done
done
echo 0
