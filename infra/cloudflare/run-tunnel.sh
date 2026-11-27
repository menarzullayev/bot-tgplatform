#!/usr/bin/env bash
# Named tunnel — app.bugvector.uz → local API :8001
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
CFG="$ROOT/infra/cloudflare/config.yml"

if [[ ! -f "$HOME/.cloudflared/cert.pem" ]]; then
  echo "❌ Avval: cloudflared tunnel login"
  echo "   Keyin: cloudflared tunnel create tgplatform"
  echo "         cloudflared tunnel route dns tgplatform app.bugvector.uz"
  exit 1
fi

if [[ ! -f "$HOME/.cloudflared/baed7e7f-749c-438b-abf2-1f2e3a60df3b.json" ]]; then
  echo "❌ Tunnel credentials yo'q. Ishga tushiring:"
  echo "   cloudflared tunnel create tgplatform"
  exit 1
fi

exec cloudflared tunnel --config "$CFG" run baed7e7f-749c-438b-abf2-1f2e3a60df3b
