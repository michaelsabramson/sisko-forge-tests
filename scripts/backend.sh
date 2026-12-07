#!/bin/bash
# Private card-value database: magic-the-science/simulation-backend (per-card Rank values and per-game records).
#   clone: check it out into backend/ before aggregate.py runs; aggregate.py then writes there instead of cache/
#   save:  commit and push what aggregate.py wrote there
# Needs the BACKEND_TOKEN secret. Without it nothing happens and aggregate.py keeps writing to cache/ as before.
REPO=magic-the-science/simulation-backend
[ -n "${BACKEND_TOKEN:-}" ] || { echo "backend: no token, card data stays in cache/"; exit 0; }
case "$1" in
  clone)
    rm -rf backend
    git clone -q --depth 1 "https://x-access-token:${BACKEND_TOKEN}@github.com/$REPO" backend 2>&1 | sed "s/${BACKEND_TOKEN}/***/g"
    [ -d backend/.git ] || { echo "backend: clone failed, card data stays in cache/"; rm -rf backend; } ;;
  save)
    [ -d backend/.git ] || exit 0
    cd backend
    git config user.name "swaptest-bot"; git config user.email "actions@users.noreply.github.com"
    git add -A; git diff --cached --quiet && { echo "backend: nothing new"; exit 0; }
    git commit -qm "Data: $(jq -r .name ../tests/request.json 2>/dev/null)"
    for try in 1 2 3 4; do
      git pull -q --rebase origin main && git push -q origin HEAD:main && { echo "backend: saved"; exit 0; }
      sleep $((RANDOM % 10 + 5))
    done
    echo "backend: save failed"; exit 1 ;;
esac
