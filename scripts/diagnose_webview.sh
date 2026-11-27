#!/usr/bin/env bash
# WebView crash sababini ajratish: NVIDIA vs WebKit ViewTransition vs Telegram.
# Natija: data/telegram_probe/webview_diag/diag_report.json
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="$ROOT/data/telegram_probe/webview_diag"
HTML="$OUT_DIR/viewtransition_test.html"
REPORT="$OUT_DIR/diag_report.json"
DISPLAY="${DISPLAY:-:1}"
export DISPLAY

mkdir -p "$OUT_DIR"
HTML_URL="file://$HTML"

log() { echo "[diag] $*"; }

webkit_pids() { pgrep -f 'WebKitWebProcess|WebKitNetworkProcess' 2>/dev/null | tr '\n' ' '; }

run_minibrowser_test() {
  local id="$1"
  local minibrowser="$2"
  shift 2
  local -a env_vars=("$@")
  local logfile="$OUT_DIR/${id}.log"
  local before after rc=0 survived=true

  pkill -f "$minibrowser" 2>/dev/null || true
  sleep 0.5

  before=$(webkit_pids)
  log "TEST $id: ${env_vars[*]:-default env}"

  env "${env_vars[@]}" "$minibrowser" "$HTML_URL" >"$logfile" 2>&1 &
  local mb_pid=$!
  sleep 2

  if ! kill -0 "$mb_pid" 2>/dev/null; then
    echo "{\"id\":\"$id\",\"ok\":false,\"phase\":\"launch\",\"minibrowser\":\"$minibrowser\",\"log_tail\":\"$(tail -3 "$logfile" | sed 's/"/\\"/g')\"}"
    return
  fi

  # Tugmani bosish
  if command -v xdotool >/dev/null; then
    local wid
    wid=$(xdotool search --name "ViewTransition" 2>/dev/null | head -1)
    if [[ -z "$wid" ]]; then
      wid=$(xdotool search --pid "$mb_pid" 2>/dev/null | head -1)
    fi
    if [[ -n "$wid" ]]; then
      xdotool windowactivate "$wid" 2>/dev/null || true
      sleep 0.3
      xdotool click 1 2>/dev/null || true
    fi
  fi
  sleep 3

  after=$(webkit_pids)
  if ! kill -0 "$mb_pid" 2>/dev/null; then
    survived=false
    rc=1
  fi

  kill "$mb_pid" 2>/dev/null || true
  wait "$mb_pid" 2>/dev/null || true
  pkill -f 'WebKitWebProcess' 2>/dev/null || true
  sleep 0.5

  local err_tail
  err_tail=$(tail -5 "$logfile" | sed 's/"/\\"/g' | tr '\n' ' ')

  cat <<EOF
{"id":"$id","minibrowser":"$minibrowser","env":"${env_vars[*]:-default}","minibrowser_alive":$([ "$rc" -eq 0 ] && echo true || echo false),"webkit_before":"$before","webkit_after":"$after","survived_viewtransition_click":$survived,"log_tail":"$err_tail"}
EOF
}

flatpak_minibrowser_test() {
  local id="$1"
  local ver="$2"  # 4.1 or 6.0
  local logfile="$OUT_DIR/${id}.log"
  local before rc=0 survived=true

  pkill -f MiniBrowser 2>/dev/null || true
  sleep 0.5
  before=$(webkit_pids)

  flatpak run --env=DISPLAY="$DISPLAY" --env=WEBKIT_DISABLE_DMABUF_RENDERER=1 \
    --command=sh org.telegram.desktop -c \
    "/usr/libexec/webkitgtk-${ver}/MiniBrowser '$HTML_URL' || /usr/libexec/webkit2gtk-${ver}/MiniBrowser '$HTML_URL'" \
    >"$logfile" 2>&1 &
  local fp_pid=$!
  sleep 4

  if command -v xdotool >/dev/null; then
    local wid
    wid=$(xdotool search --name "ViewTransition" 2>/dev/null | head -1)
    [[ -n "$wid" ]] && xdotool click 1 2>/dev/null || true
  fi
  sleep 3

  if ! kill -0 "$fp_pid" 2>/dev/null; then
    survived=false
    rc=1
  fi
  kill "$fp_pid" 2>/dev/null || true
  pkill -f 'WebKitWebProcess' 2>/dev/null || true

  cat <<EOF
{"id":"$id","minibrowser":"flatpak webkitgtk-${ver}","survived_viewtransition_click":$survived,"log_tail":"$(tail -3 "$logfile" | sed 's/"/\\"/g' | tr '\n' ' ')"}
EOF
}

telegram_log_signals() {
  local log="$HOME/.local/share/TelegramDesktop/log.txt"
  [[ -f "$log" ]] || { echo '{"error":"log yoq"}'; return; }
  local panel webfile webview
  panel=$(grep -c 'Panel Hide Requested' "$log" 2>/dev/null || echo 0)
  webfile=$(grep -c 'WEBFILE_NOT_AVAILABLE' "$log" 2>/dev/null || echo 0)
  webview=$(grep -c 'BotWebView\|WebView Error\|WebView has crashed' "$log" 2>/dev/null || echo 0)
  echo "{\"panel_hide_count\":$panel,\"webfile_count\":$webfile,\"webview_error_count\":$webview}"
}

# --- Run ---
log "Diagnostika boshlandi..."

SYS_MB=""
for c in \
  /usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser \
  /usr/libexec/webkit2gtk-4.1/MiniBrowser; do
  [[ -x "$c" ]] && SYS_MB="$c" && break
done

RESULTS=()
if [[ -n "$SYS_MB" ]]; then
  RESULTS+=("$(run_minibrowser_test sys_default "$SYS_MB")")
  RESULTS+=("$(run_minibrowser_test sys_dmabuf_off WEBKIT_DISABLE_DMABUF_RENDERER=1 WEBKIT_DISABLE_COMPOSITING_MODE=1 "$SYS_MB")")
  RESULTS+=("$(run_minibrowser_test sys_software_gl LIBGL_ALWAYS_SOFTWARE=1 WEBKIT_DISABLE_DMABUF_RENDERER=1 "$SYS_MB")")
  RESULTS+=("$(run_minibrowser_test sys_gpu WEBKIT_DISABLE_DMABUF_RENDERER=1 WEBKIT_DISABLE_COMPOSITING_MODE=1 QT_QPA_PLATFORM=xcb GDK_BACKEND=x11 "$SYS_MB")")
else
  RESULTS+=('{"id":"sys","error":"MiniBrowser topilmadi"}')
fi

RESULTS+=("$(flatpak_minibrowser_test flatpak_webkit6 6.0)")
RESULTS+=("$(flatpak_minibrowser_test flatpak_webkit41 4.1)")

NVIDIA=$(nvidia-smi --query-gpu=name,driver_version --format=csv,noheader 2>/dev/null | head -1 | sed 's/"/\\"/g')
WEBKIT_VER=$(dpkg -l libwebkit2gtk-4.1-0 2>/dev/null | awk '/^ii/{print $3}' | head -1)
TG_LOG=$(telegram_log_signals)

# JSON yig'ish
{
  echo '{'
  echo "  \"at\": \"$(date -Iseconds)\","
  echo "  \"system\": {"
  echo "    \"session\": \"${XDG_SESSION_TYPE:-unknown}\","
  echo "    \"display\": \"$DISPLAY\","
  echo "    \"nvidia\": \"$NVIDIA\","
  echo "    \"webkit2gtk_system\": \"$WEBKIT_VER\","
  echo "    \"telegram_log_signals\": $TG_LOG"
  echo "  },"
  echo '  "minibrowser_tests": ['
  first=true
  for r in "${RESULTS[@]}"; do
    if ! $first; then echo ','; fi
    first=false
    echo -n "    $r"
  done
  echo ''
  echo '  ],'
  echo '  "interpretation": {'
  echo '    "nvidia_only": "MiniBrowser faqat DMABUF bilan crash - NVIDIA driver",'
  echo '    "viewtransition": "MiniBrowser startViewTransition crash - WebKit bug",'
  echo '    "telegram_only": "MiniBrowser OK lekin Telegram crash - integratsiya",'
  echo '    "webfile": "WEBFILE server/cache; Panel Hide WebView yopildi"'
  echo '  }'
  echo '}'
} > "$REPORT"

log "Tayyor: $REPORT"
cat "$REPORT"
