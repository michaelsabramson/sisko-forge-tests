#!/bin/bash
# Add files to the private backend repo safely from a CI job: a fresh shallow clone per attempt (a rebase on an old
# shallow clone fails once other jobs have pushed), copy, commit, push; up to 8 attempts.
#   scripts/backend_push.sh SRC_DIR DEST_PATH_IN_BACKEND "commit message" [BRANCH]
# With BRANCH, the commit goes to that branch of its own (made from main), so many jobs pushing at once never collide
# (Dec 15, 2026: 23 runners finishing together still lost races to main); the job that collects them merges the files.
SRC=$1; DEST=$2; MSG=$3; BR=${4:-}
[ -n "${BACKEND_TOKEN:-}" ] || { echo "backend_push: no token"; exit 1; }
for t in 1 2 3 4 5 6 7 8; do
  rm -rf /tmp/bp && git clone -q --depth 1 "https://x-access-token:${BACKEND_TOKEN}@github.com/magic-the-science/simulation-backend" /tmp/bp 2>&1 | sed "s/${BACKEND_TOKEN}/***/g"
  [ -d /tmp/bp/.git ] || { sleep 10; continue; }
  mkdir -p "/tmp/bp/$DEST" && cp -r "$SRC"/. "/tmp/bp/$DEST/"
  cd /tmp/bp && git config user.name "swaptest-bot" && git config user.email "actions@users.noreply.github.com"
  git add -A && { git diff --cached --quiet && { echo "backend_push: nothing to add"; exit 0; }; git commit -qm "$MSG"; }
  git push -q origin HEAD:${BR:-main} 2>&1 | sed "s/${BACKEND_TOKEN}/***/g"; [ ${PIPESTATUS[0]} -eq 0 ] && { echo "backend_push: saved ($t)"; exit 0; }
  cd - >/dev/null; sleep $((RANDOM % 20 + 5))
done
echo "backend_push: failed"; exit 1
