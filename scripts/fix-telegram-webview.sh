#!/usr/bin/env bash
# BotFather / Mini App "WebView has crashed" — rasmiy Telegram Desktop.
# Flatpak ishlatilmaydi (WebKitGTK + NVIDIA da crash).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec bash "$SCRIPT_DIR/install-telegram-official.sh"
