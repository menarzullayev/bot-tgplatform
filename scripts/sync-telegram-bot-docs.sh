#!/usr/bin/env bash
# Telegram Bot Platform docs — core.telegram.org/bots/* offline mirror.
set -euo pipefail

DOCS="$(cd "$(dirname "$0")/.." && pwd)/docs"
BASE="https://core.telegram.org"
UA="tgplatform-docs-sync/1.0"

# Barcha /bots/ sahifalar (api-changelog alohida yangilanadi)
PAGES=(
  index
  api
  api-changelog
  features
  webapps
  payments
  payments-stars
  games
  inline
  tutorial
  faq
  samples
  self-signed
  webhooks
)

mkdir -p "$DOCS/html" "$DOCS/markdown"

download_page() {
  local slug="$1"
  local url path html md
  if [[ "$slug" == "index" ]]; then
    url="$BASE/bots"
    path="bots"
  else
    url="$BASE/bots/$slug"
    path="bots-$slug"
  fi
  html="$DOCS/html/${path}.html"
  md="$DOCS/markdown/${path}.md"
  echo "[download] $url"
  curl -sL -A "$UA" -o "$html" "$url"
  python3 "$(dirname "$0")/html_to_md.py" "$html" "$md" "$url"
  echo "  -> $(wc -c <"$html") bytes html, $(wc -l <"$md") lines md"
}

for slug in "${PAGES[@]}"; do
  download_page "$slug"
done

# Bot API 9.1+ changelog ajratilgan fayl
python3 "$(dirname "$0")/extract_changelog_from.py" "$DOCS/markdown/bots-api-changelog.md" "$DOCS/markdown"

echo "Done: $DOCS"
