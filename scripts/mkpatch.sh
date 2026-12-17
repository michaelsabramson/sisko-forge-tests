#!/bin/bash
# mkpatch.sh <worktree> <base-commit-in-worktree (= main patches applied)> <sisko repo dir with main's patches>
# writes /tmp/forge.new.patch and /tmp/cards.new.patch so that forge.new then cards.new reproduce the worktree
set -e
WT=$1; WBASE=$2; REPO=$3
cd $WT; git add -A; git -c user.email=a@b -c user.name=x commit -qm wip --allow-empty; FINAL=$(git rev-parse HEAD)
git diff $WBASE $FINAL > /tmp/inc.diff
EXC=$(grep "^diff --git" $REPO/forge.cards.patch | awk '{print $3}' | sed 's#^a/##' | sed 's/^/--exclude=/' | tr '\n' ' ')
cd /tmp/base2; git checkout -q --detach 0f82b4f4; git checkout -q .; git clean -fdq
git apply $REPO/forge.patch
eval git apply $EXC /tmp/inc.diff || true
git add -A; git -c user.email=a@b -c user.name=x commit -qm s1; S1=$(git rev-parse HEAD)
git diff 0f82b4f4 $S1 > /tmp/forge.new.patch; git diff $S1 $FINAL > /tmp/cards.new.patch
git checkout -q --detach 0f82b4f4; git apply /tmp/forge.new.patch; git apply /tmp/cards.new.patch
git add -A; test -z "$(git diff --cached $FINAL --stat)" && echo "PATCHES_OK $(grep -c '^diff --git' /tmp/forge.new.patch) $(grep -c '^diff --git' /tmp/cards.new.patch)" || { echo MISMATCH; git diff --cached $FINAL --stat | tail -3; }
git reset -q; git checkout -q .; git clean -fdq
