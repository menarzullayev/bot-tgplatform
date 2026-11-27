#!/usr/bin/env bash
# WebKitGTK + NVIDIA: Telegram Desktop WebView tuzatish (xavfsiz, idempotent).
# Ishlatish: bash scripts/setup-telegram-webview-nvidia.sh
# Reboot: GRUB va /etc/environment uchun tavsiya etiladi.

set -euo pipefail

ENV_FILE="/etc/environment"
GRUB_FILE="/etc/default/grub"
LAUNCHER="${HOME}/Telegram/TelegramOfficial/launch-telegram.sh"
DESKTOP="${HOME}/.local/share/applications/telegram-official.desktop"
WVBOTS="${HOME}/.local/share/TelegramDesktop/tdata/user_data/wvbots/cache"

WEBKIT_VARS=(
  "WEBKIT_DISABLE_DMABUF_RENDERER=1"
  "WEBKIT_DISABLE_COMPOSITING_MODE=1"
)

echo "=== 1) launch-telegram.sh ==="
mkdir -p "$(dirname "$LAUNCHER")"
cat > "$LAUNCHER" <<'LAUNCH'
#!/usr/bin/env bash
# BotFather WebView — WebKitGTK + NVIDIA (X11).
# LIBGL_ALWAYS_SOFTWARE faqat Telegram uchun (TELEGRAM_WEBVIEW_SOFTWARE=1).
TELEGRAM_BIN="$(dirname "$0")/Telegram/Telegram"
EXTRA=()
if [[ "${TELEGRAM_WEBVIEW_SOFTWARE:-1}" == "1" ]]; then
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
echo "  OK: $LAUNCHER"

echo "=== 2) Desktop entry ==="
mkdir -p "$(dirname "$DESKTOP")"
cat > "$DESKTOP" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Telegram (Official)
Comment=Telegram Desktop — WebView NVIDIA workaround
Exec=$LAUNCHER
Icon=telegram
Terminal=false
Categories=Network;InstantMessaging;
StartupWMClass=TelegramDesktop
EOF
echo "  OK: $DESKTOP"

echo "=== 3) /etc/environment (sudo) ==="
if [[ ! -f "$ENV_FILE" ]]; then
  echo "PATH=\"/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin\"" | sudo tee "$ENV_FILE" >/dev/null
fi
for var in "${WEBKIT_VARS[@]}"; do
  key="${var%%=*}"
  if grep -q "^${key}=" "$ENV_FILE" 2>/dev/null; then
    sudo sed -i "s|^${key}=.*|${var}|" "$ENV_FILE"
    echo "  yangilandi: $var"
  else
    echo "$var" | sudo tee -a "$ENV_FILE" >/dev/null
    echo "  qo'shildi: $var"
  fi
done

echo "=== 4) GRUB nvidia_drm.modeset=1 (sudo) ==="
if grep -q 'nvidia_drm.modeset=1' "$GRUB_FILE"; then
  echo "  allaqachon mavjud"
else
  sudo sed -i 's/GRUB_CMDLINE_LINUX_DEFAULT="\(.*\)"/GRUB_CMDLINE_LINUX_DEFAULT="\1 nvidia_drm.modeset=1"/' "$GRUB_FILE"
  echo "  qo'shildi: nvidia_drm.modeset=1"
fi
echo "  Joriy: $(grep GRUB_CMDLINE_LINUX_DEFAULT "$GRUB_FILE")"
sudo update-grub
echo "  update-grub OK"

echo "=== 5) wvbots kesh tozalash ==="
pkill -x Telegram 2>/dev/null || true
sleep 1
if [[ -d "$WVBOTS" ]]; then
  rm -rf "$WVBOTS"
  echo "  o'chirildi: $WVBOTS"
else
  echo "  kesh yo'q (OK)"
fi

echo "=== 6) Telegram ishga tushirish ==="
nohup "$LAUNCHER" >> "${HOME}/.local/share/TelegramDesktop/log.txt" 2>&1 &
sleep 2
if pgrep -x Telegram >/dev/null; then
  echo "  OK: Telegram PID $(pgrep -x Telegram)"
else
  echo "  XATO: Telegram ishga tushmadi"
  exit 1
fi

echo ""
echo "✅ Tayyor."
echo "   Reboot qiling (GRUB + /etc/environment to'liq qo'llanishi uchun): sudo reboot"
echo "   BotFather sinov: @BotFather → My bots → Bug Vector Agent"
echo "   Tezroq rejim (software GL o'chirilgan): TELEGRAM_WEBVIEW_SOFTWARE=0 $LAUNCHER"
