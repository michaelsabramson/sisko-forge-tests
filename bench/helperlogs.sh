#!/bin/bash
# Bench runs may also play on the helper organization's runners (enginebench.yml "helper_runners"). Find that run for
# main bench run $1 ("bench helper for <id>"), optionally wait for it ("wait", up to 4 hours), and download its
# bench-out-* artifacts into out/ next to this run's own. Needs GH_TOKEN = the HELPER_TOKEN secret; without it, or
# without a helper run, nothing happens.
[ -n "${GH_TOKEN:-}" ] || exit 0
export GH_TOKEN=$(printf '%s' "$GH_TOKEN" | tr -d '[:space:]')
H=$(jq -r .repo helper.json 2>/dev/null || echo magic-the-science/sisko-forge-helper)
look() { gh api "repos/$H/actions/runs?event=workflow_dispatch&per_page=50" \
           -q ".workflow_runs[] | select(.display_title == \"bench helper for $1\") | \"\(.id) \(.status)\"" 2>/dev/null | head -1; }
while :; do
  read -r id st <<< "$(look "$1")"
  [ -z "$id" ] && [ $SECONDS -gt 180 ] && { echo "no helper run for $1"; exit 0; }
  [ "$2" != wait ] || [ "$st" = completed ] && [ -n "$id" ] && break
  [ $SECONDS -gt 14400 ] && { echo "gave up waiting for helper run $id"; break; }
  echo "helper run ${id:-not found yet} ${st}"; sleep 60
done
[ -n "$id" ] || exit 0
mkdir -p out
for name in $(gh api "repos/$H/actions/runs/$id/artifacts?per_page=100" -q '.artifacts[] | select(.name | startswith("bench-out-")) | .name'); do
  gh run download "$id" -R "$H" -n "$name" -D "out/$name" >/dev/null 2>&1 || echo "could not fetch $name"
done
echo "helper run $id: $(ls -d out/bench-out-* | wc -l) shard folders in out/ now"
