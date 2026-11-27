#!/usr/bin/env bash
# WebKitGTK 2.52.4 — source build, Telegram uchun alohida prefix.
# Natija: /opt/webkitgtk-2524 + launch-telegram.sh LD_LIBRARY_PATH
set -euo pipefail

VERSION="2.52.4"
PREFIX="/opt/webkitgtk-2524"
BUILD_ROOT="${HOME}/build/webkitgtk-${VERSION}"
TARBALL="webkitgtk-${VERSION}.tar.xz"
URL="https://webkitgtk.org/releases/${TARBALL}"
LOG="${BUILD_ROOT}/build.log"
MINIBROWSER="${PREFIX}/libexec/webkit2gtk-4.1/MiniBrowser"
DIAG_HTML="${HOME}/Telegram/tgplatform/data/telegram_probe/webview_diag/viewtransition_auto.html"

log() {
  mkdir -p "$BUILD_ROOT"
  echo "[webkit-build $(date +%H:%M:%S)] $*" | tee -a "$LOG"
}

phase_deps() {
  log "=== 1) Build dependencies ==="
  sudo apt-get update -qq
  sudo apt-get install -y \
    build-essential cmake ninja-build git python3 ruby gperf flex bison \
    libgtk-3-dev libgtk-4-dev libglib2.0-dev libgstreamer1.0-dev \
    libgstreamer-plugins-base1.0-dev libharfbuzz-dev libicu-dev \
    libjpeg-dev libpng-dev libwebp-dev libxml2-dev libxslt1-dev \
    libsqlite3-dev libsecret-1-dev libenchant-2-dev libepoxy-dev \
    liblcms2-dev libsoup-3.0-dev libmanette-0.2-dev libwoff1 \
    libhyphen-dev libgcrypt-dev libsystemd-dev libdrm-dev libgbm-dev \
    libxcomposite-dev libxdamage-dev libatk1.0-dev libatspi2.0-dev \
    libwayland-dev bubblewrap xdg-dbus-proxy libtasn1-6-dev \
    gobject-introspection libgirepository1.0-dev \
    >/dev/null
  # Ubuntu packaging deps (best-effort)
  sudo apt-get build-dep -y webkit2gtk 2>/dev/null || true
  log "Dependencies OK"
}

phase_download() {
  log "=== 2) Download ${TARBALL} ==="
  mkdir -p "$BUILD_ROOT"
  cd "$BUILD_ROOT"
  if [[ ! -f "$TARBALL" ]]; then
    curl -L -o "$TARBALL" "$URL"
  fi
  if [[ ! -d "webkitgtk-${VERSION}" ]]; then
    tar -xf "$TARBALL"
  fi
  log "Source: $BUILD_ROOT/webkitgtk-${VERSION}"
}

phase_configure() {
  log "=== 3) CMake configure (GTK3 / webkit2gtk-4.1) ==="
  cd "$BUILD_ROOT"
  rm -rf build-gtk3
  mkdir -p build-gtk3
  cd build-gtk3
  cmake -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX="$PREFIX" \
    -DCMAKE_SKIP_INSTALL_RPATH=OFF \
    -DCMAKE_INSTALL_RPATH="$PREFIX/lib/x86_64-linux-gnu" \
    -DPORT=GTK \
    -DUSE_GTK4=OFF \
    -DENABLE_GAMEPAD=OFF \
    -DENABLE_DOCUMENTATION=OFF \
    -DENABLE_WEBDRIVER=OFF \
    -DUSE_WOFF2=OFF \
    -DUSE_LIBBACKTRACE=OFF \
    -DUSE_LIBHYPHEN=OFF \
    -DENABLE_BUBBLEWRAP_SANDBOX=ON \
    -DUSE_SYSPROF_CAPTURE=OFF \
    -DENABLE_SPEECH_SYNTHESIS=OFF \
    -DENABLE_MINIBROWSER=ON \
    -W no-dev \
    "../webkitgtk-${VERSION}" 2>&1 | tee -a "$LOG"
  log "Configure OK"
}

phase_build() {
  log "=== 4) ninja build (uzoq davom etadi, ~1-3 soat) ==="
  cd "$BUILD_ROOT/build-gtk3"
  ninja -j"$(nproc)" 2>&1 | tee -a "$LOG"
  log "Build OK"
}

phase_install() {
  log "=== 5) Install to ${PREFIX} ==="
  cd "$BUILD_ROOT/build-gtk3"
  sudo ninja install 2>&1 | tee -a "$LOG"
  log "Install OK"
}

phase_test() {
  log "=== 6) MiniBrowser viewTransition test ==="
  if [[ ! -x "$MINIBROWSER" ]]; then
    log "XATO: MiniBrowser topilmadi: $MINIBROWSER"
    return 1
  fi
  export LD_LIBRARY_PATH="${PREFIX}/lib/x86_64-linux-gnu:${PREFIX}/lib:${LD_LIBRARY_PATH:-}"
  export WEBKIT_DISABLE_DMABUF_RENDERER=1
  "$MINIBROWSER" "file://${DIAG_HTML}" &
  local pid=$!
  sleep 6
  if kill -0 "$pid" 2>/dev/null; then
    log "OK: MiniBrowser viewTransition crash YO'Q"
    kill "$pid" 2>/dev/null || true
    return 0
  fi
  log "XATO: MiniBrowser crash (rc=$?)"
  return 1
}

phase_launcher() {
  log "=== 7) launch-telegram.sh yangilash ==="
  local launcher="${HOME}/Telegram/TelegramOfficial/launch-telegram.sh"
  if grep -q 'webkitgtk-2524' "$launcher" 2>/dev/null; then
    log "Launcher allaqachon yangilangan"
    return 0
  fi
  sed -i "s|^exec env \\\\$|exec env \\\\\\n  LD_LIBRARY_PATH=${PREFIX}/lib/x86_64-linux-gnu:${PREFIX}/lib:\${LD_LIBRARY_PATH:-} \\\\\\|" "$launcher"
  log "Launcher: $launcher"
}

usage() {
  cat <<EOF
Usage: $0 [all|deps|download|configure|build|install|test|launcher]

  all       — to'liq pipeline (build uzoq)
  build     — faqat ninja (configure dan keyin)
EOF
}

cmd="${1:-all}"
case "$cmd" in
  deps) phase_deps ;;
  download) phase_download ;;
  configure) phase_download; phase_configure ;;
  build) phase_build ;;
  install) phase_install ;;
  test) phase_test ;;
  launcher) phase_launcher ;;
  all)
    phase_deps
    phase_download
    phase_configure
    phase_build
    phase_install
    phase_test && phase_launcher
    log "=== TAYYOR. Telegram (Official) ni qayta ishga tushiring ==="
    ;;
  *) usage; exit 1 ;;
esac
