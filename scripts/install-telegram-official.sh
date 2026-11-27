#!/usr/bin/env bash
# Rasmiy Telegram Desktop (Flatpak emas) — BotFather WebView uchun tavsiya etiladi.
# Flatpak WebKitGTK + NVIDIA/Linux da BotFather paneli crash qiladi.

set -euo pipefail

INSTALL_DIR="${TELEGRAM_OFFICIAL_DIR:-$HOME/Telegram/TelegramOfficial}"
ARCHIVE="/tmp/tsetup.telegram.tar.xz"
URL="https://telegram.org/dl/desktop/linux"

echo "=== Telegram jarayonlarini to'xtatish ==="
pkill -x Telegram 2>/dev/null || true
sleep 1

echo "=== Rasmiy binary yuklab olish ==="
curl -L "$URL" -o "$ARCHIVE"
rm -rf "$INSTALL_DIR"
mkdir -p "$INSTALL_DIR"
tar -xJf "$ARCHIVE" -C "$INSTALL_DIR"

LAUNCHER="$INSTALL_DIR/launch-telegram.sh"
cat > "$LAUNCHER" <<'LAUNCH'
#!/usr/bin/env bash
TELEGRAM_BIN="$(dirname "$0")/Telegram/Telegram"
EXTRA=()
if [[ "${TELEGRAM_WEBVIEW_SOFTWARE:-0}" == "1" ]]; then
  EXTRA+=(LIBGL_ALWAYS_SOFTWARE=1)
fi
exec env \
  QT_QPA_PLATFORM=xcb \
  GDK_BACKEND=x11 \
  GDK_GL=disable \
  WEBKIT_DISABLE_DMABUF_RENDERER=1 \
  WEBKIT_DISABLE_COMPOSITING_MODE=1 \
  "${EXTRA[@]}" \
  "$TELEGRAM_BIN" "$@"
LAUNCH
chmod +x "$LAUNCHER"

DESKTOP="$HOME/.local/share/applications/telegram-official.desktop"
mkdir -p "$(dirname "$DESKTOP")"
cat > "$DESKTOP" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Telegram (Official)
Comment=Telegram Desktop — rasmiy binary (WebView uchun)
Exec=$LAUNCHER
Icon=telegram
Terminal=false
Categories=Network;InstantMessaging;
StartupWMClass=TelegramDesktop
EOF

echo "=== Ishga tushirish ==="
nohup "$LAUNCHER" >/dev/null 2>&1 &
echo "✅ O'rnatildi: $INSTALL_DIR/Telegram/Telegram"
echo "   Menyudan: Telegram (Official)"
