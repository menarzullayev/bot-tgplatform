#!/usr/bin/env bash
# Vaqtinchalik HTTPS (login kerak emas) — dev uchun
set -euo pipefail
echo "API http://127.0.0.1:8001 da ishlashi kerak"
exec cloudflared tunnel --url http://127.0.0.1:8001
