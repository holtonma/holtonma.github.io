#!/bin/bash
# Tells IndexNow (Bing and others) which pages changed in the last few days. Runs after each deploy.
# Usage: scripts/indexnow.sh [--dry-run]
# The key isn't a secret: IndexNow checks it against the file of the same name on the site.
set -euo pipefail

site="https://holtonma.github.io"
key="ee10fe629e05f09d69da7be5ae7c89b2"
days=3

since=$(jq -nr --argjson d "$days" 'now - $d * 86400 | floor')
# The fresh address skips any copy of the old sitemap the CDN still holds.
sitemap=$(curl -fsSL --max-time 30 --retry 3 "$site/sitemap.xml?t=$(date +%s)")

body=$(printf '%s' "$sitemap" | tr -d '\n' | sed 's/<url>/\
/g' | jq -R -n --arg site "$site" --arg key "$key" --argjson since "$since" '
  def epoch: capture("^(?<t>.{19})(?<s>[+-])(?<h>..):(?<m>..)$")
    | (.t + "Z" | fromdateiso8601) - (if .s == "-" then -1 else 1 end) * ((.h | tonumber) * 3600 + (.m | tonumber) * 60);
  [inputs | capture("<loc>(?<loc>[^<]+)</loc>.*<lastmod>(?<mod>[^<]+)</lastmod>") | select((.mod | epoch) >= $since) | .loc]
  | {host: ($site | ltrimstr("https://")), key: $key, keyLocation: "\($site)/\($key).txt", urlList: .}')

count=$(jq '.urlList | length' <<<"$body")
echo "Changed in the last $days days: $count"
jq -r '.urlList[]' <<<"$body"
[ "$count" -gt 0 ] || exit 0
[ "${1:-}" != "--dry-run" ] || exit 0

code=$(curl -sS --max-time 30 -o /tmp/indexnow.out -w '%{http_code}' -H 'Content-Type: application/json; charset=utf-8' \
  --data "$body" https://api.indexnow.org/indexnow)
case "$code" in
  200 | 202) echo "IndexNow accepted them ($code)." ;;
  *) echo "IndexNow answered $code: $(head -c 300 /tmp/indexnow.out)"; exit 1 ;;
esac
