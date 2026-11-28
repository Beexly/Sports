#!/usr/bin/env bash
# Read-only probe set for the GSE findings. No purchases, no writes, no signups.
set -euo pipefail
B=https://www.galaxysportsedge.com
say() { printf '\n== %s\n' "$*"; }

say "S1 both advertised slate packs are refused"
for p in sunday-full-slate-pack thanksgiving-5game-pack season-membership; do
  printf '%s -> ' "$p"
  curl -s -o /tmp/c.json -w '%{http_code} ' -X POST -H 'content-type: application/json' \
    -d "{\"packageSlug\":\"$p\"}" "$B/api/packages/checkout"
  head -c 120 /tmp/c.json; echo
done

say "S2 /go is blind to the slug"
for p in draftkings zzz-unknown DRAFTKINGS; do
  printf '%s -> ' "$p"; curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' "$B/go/$p"
done

say "S3 unknown page values are 200 + cached for a year"
for p in home nonsense '%2E%2E%2Fetc' '%3Csvg%3E'; do
  printf '%-12s ' "$p"
  curl -s -o /tmp/o.png -w 'http=%{http_code} bytes=%{size_download} ' "$B/api/og?page=$p"
  curl -sD - -o /dev/null "$B/api/og?page=$p" | grep -i '^cache-control' | tr -d '\r'
done

say "S4 health discloses deployment sha and subsystem names"
curl -s "$B/api/health" | head -c 400; echo

say "S5 no rate limit on checkout (25 rapid posts)"
for _ in $(seq 1 25); do
  curl -s -o /dev/null -w '%{http_code} ' -X POST -H 'content-type: application/json' \
    -d '{"packageSlug":"season-membership","plan":"founding-monthly"}' "$B/api/packages/checkout"
done; echo

say "S6 no CORS on unlock"
curl -s -D - -o /dev/null -X OPTIONS "$B/api/packages/unlock?package=x" \
  -H 'Origin: https://evil.example' -H 'Access-Control-Request-Method: GET' | grep -iE '^(HTTP|access-control)'

say "S7 image optimizer rejects even local assets"
curl -s -w ' http=%{http_code}\n' "$B/_next/image?url=%2Flogo.svg&w=640&q=75"

say "controls that should keep passing"
for p in /admin /cockpit /dashboard; do
  printf '%s -> ' "$p"; curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' "$B$p"
done
curl -s -o /dev/null -w 'sourcemap %{http_code}\n' "$B/_next/static/chunks/app/page.js.map"
