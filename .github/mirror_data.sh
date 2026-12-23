#!/usr/bin/env bash
# Copy the committed offers and trades into the data repo (Minuii/adoptme-data), checked out in ./adoptme-data.
# Usage: bash .github/mirror_data.sh   (scrape.yml, after commit_data.sh)
# Trial period from 2026-12-23: adoptme-ml still holds the originals and is what everything reads. Each run copies
# everything, so a missed run is made up by the next one. Never deletes. Ends by comparing git's checksums of both sides.
set -e
cp -r data/ads data/trades adoptme-data/
want_ads=$(git rev-parse HEAD:data/ads) want_trades=$(git rev-parse HEAD:data/trades)
cd adoptme-data
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add ads trades
git diff --cached --quiet || git commit -q -m "data: $(date -u +%Y-%m-%dT%H:%MZ)"
git push -q origin HEAD:main
if [ "$(git rev-parse HEAD:ads)" = "$want_ads" ] && [ "$(git rev-parse HEAD:trades)" = "$want_trades" ]; then
  echo "data repo matches: $(git ls-files ads trades | wc -l) files"
else
  echo "::warning::the data repo differs from adoptme-ml's data/ads or data/trades"
fi
