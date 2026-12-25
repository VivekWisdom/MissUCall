#!/bin/sh
# Puts the last commit online: the voice worker on LiveKit Cloud, the website and API on Vercel.
# Pushing to GitHub never deploys. Usage: scripts/deploy.sh [worker|web]   (both by default)
set -e
cd "$(dirname "$0")/.."
[ -z "$(git status --porcelain)" ] || { echo "Commit your changes first: only commits are deployed."; exit 1; }

if [ "$1" != "web" ]; then
  # Built from committed files only, so keys and recordings can't be sent.
  build=$(mktemp -d)
  trap 'rm -rf "$build"' EXIT
  git archive HEAD backend app.config.json | tar -x -C "$build"
  mv "$build/app.config.json" "$build/backend/"
  (cd "$build/backend" && lk agent deploy --yes --attribute "git_commit=$(git -C "$OLDPWD" rev-parse --short HEAD)" .)
fi
[ "$1" = "worker" ] || vercel deploy --prod --yes
