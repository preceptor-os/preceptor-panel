#!/usr/bin/env bash
# Preceptor Panel installer.
# Builds and installs the unprivileged Kirigami/QML window plus the Rust JSON core.
# Does not install, rebuild, or vendor the CVE, Perf, or Drivers engines.
# Does not install Polkit helpers; those belong to the engine repositories.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
USER_ONLY=0
UNINSTALL=0

CORE_MANIFEST="${SCRIPT_DIR}/core/Cargo.toml"
NATIVE_SRC="${SCRIPT_DIR}/native"
NATIVE_BUILD="${SCRIPT_DIR}/native/build"
CORE_BIN_SRC="${SCRIPT_DIR}/core/target/release/preceptor-panel-core"
NATIVE_BIN_SRC="${NATIVE_BUILD}/preceptor-panel"
DESKTOP_SRC="${SCRIPT_DIR}/packaging/preceptor-panel.desktop"
ICON_SRC="${NATIVE_SRC}/preceptor-panel.png"
ICON_PATH="icons/hicolor/512x512/apps/preceptor-panel.png"

USER_BIN="${HOME}/.local/bin/preceptor-panel"
USER_CORE="${HOME}/.local/bin/preceptor-panel-core"
USER_LIB="${HOME}/.local/share/preceptor-panel"
USER_DESKTOP="${HOME}/.local/share/applications/preceptor-panel.desktop"
USER_ICON="${HOME}/.local/share/${ICON_PATH}"

SYS_BIN="/usr/local/bin/preceptor-panel"
SYS_CORE="/usr/local/bin/preceptor-panel-core"
SYS_LIB="/usr/local/share/preceptor-panel"
SYS_DESKTOP="/usr/share/applications/preceptor-panel.desktop"
SYS_ICON="/usr/share/${ICON_PATH}"

usage() {
  cat << 'EOF'
Usage: ./install.sh [options]

Options:
  --user         Install to ~/.local without sudo
  --uninstall    Remove the panel binaries, desktop entry and icon
  -h, --help     Show this help message

Engines are not installed by this script. preceptor-cve-center,
preceptor-perf-center, and preceptor-drivers must already resolve on PATH
or in the standard local prefixes. Build requires cargo, cmake, Qt6, and
Kirigami (KF6). The installer writes preceptor-panel and
preceptor-panel-core.
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --user)      USER_ONLY=1; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h|--help)   usage; exit 0 ;;
    *)           echo "ERROR: Unknown option: $1" >&2; usage >&2; exit 64 ;;
  esac
done

run_priv() {
  if [ "$(id -u)" -eq 0 ]; then
    "$@"
  else
    sudo "$@"
  fi
}

have_qt6() {
  if command -v pkg-config >/dev/null 2>&1 && pkg-config --exists Qt6Core Qt6Gui Qt6Qml Qt6Quick; then
    return 0
  fi
  if command -v qmake6 >/dev/null 2>&1; then
    return 0
  fi
  if [ -d /usr/lib/cmake/Qt6 ] || [ -d /usr/lib64/cmake/Qt6 ] || [ -d /usr/local/lib/cmake/Qt6 ]; then
    return 0
  fi
  return 1
}

have_kirigami() {
  local prefix
  for prefix in \
    /usr/lib/cmake/KF6Kirigami \
    /usr/lib64/cmake/KF6Kirigami \
    /usr/local/lib/cmake/KF6Kirigami \
    /usr/lib/x86_64-linux-gnu/cmake/KF6Kirigami
  do
    if [ -f "${prefix}/KF6KirigamiConfig.cmake" ]; then
      return 0
    fi
  done
  return 1
}

require_build_tools() {
  if ! command -v cargo >/dev/null 2>&1; then
    echo "ERROR: cargo is required to build preceptor-panel-core." >&2
    exit 2
  fi
  if ! command -v cmake >/dev/null 2>&1; then
    echo "ERROR: cmake is required to build the Kirigami window." >&2
    exit 2
  fi
  if ! have_qt6; then
    echo "ERROR: Qt6 development files are required (Qt6 Core/Gui/Qml/Quick)." >&2
    exit 2
  fi
  if ! have_kirigami; then
    echo "ERROR: KF6 Kirigami development files are required." >&2
    exit 2
  fi
}

build_artifacts() {
  echo "Building preceptor-panel-core..."
  cargo build --manifest-path "$CORE_MANIFEST" --release --locked
  echo "Building native preceptor-panel..."
  cmake -S "$NATIVE_SRC" -B "$NATIVE_BUILD" -DCMAKE_BUILD_TYPE=Release
  cmake --build "$NATIVE_BUILD"
  if [ ! -x "$CORE_BIN_SRC" ]; then
    echo "ERROR: core binary missing after build: core/target/release/preceptor-panel-core" >&2
    exit 2
  fi
  if [ ! -x "$NATIVE_BIN_SRC" ]; then
    echo "ERROR: native binary missing after build: native/build/preceptor-panel" >&2
    exit 2
  fi
}

install_binaries() {
  local bin_dst="$1"
  local core_dst="$2"
  if [ "$USER_ONLY" -eq 1 ]; then
    mkdir -p "$(dirname "$bin_dst")"
    install -Dm755 "$NATIVE_BIN_SRC" "$bin_dst"
    install -Dm755 "$CORE_BIN_SRC" "$core_dst"
  else
    run_priv mkdir -p "$(dirname "$bin_dst")"
    run_priv install -D -o root -g root -m 0755 "$NATIVE_BIN_SRC" "$bin_dst"
    run_priv install -D -o root -g root -m 0755 "$CORE_BIN_SRC" "$core_dst"
  fi
}

refresh_desktop_db() {
  if command -v update-desktop-database >/dev/null 2>&1; then
    if [ "$USER_ONLY" -eq 1 ]; then
      update-desktop-database "${HOME}/.local/share/applications" >/dev/null 2>&1 || true
    else
      run_priv update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
    fi
  fi
}

if [ "$UNINSTALL" -eq 1 ]; then
  echo "Removing Preceptor Panel..."
  rm -f "$USER_BIN" "$USER_CORE" "$USER_DESKTOP" "$USER_ICON"
  rm -rf "$USER_LIB"
  if [ "$USER_ONLY" -eq 0 ]; then
    run_priv rm -f "$SYS_BIN" "$SYS_CORE" "$SYS_DESKTOP" "$SYS_ICON"
    run_priv rm -rf "$SYS_LIB"
  fi
  refresh_desktop_db
  echo "[OK] Uninstall complete."
  exit 0
fi

if [ ! -f "$CORE_MANIFEST" ]; then
  echo "ERROR: core manifest missing: core/Cargo.toml" >&2
  exit 2
fi
if [ ! -f "${NATIVE_SRC}/CMakeLists.txt" ]; then
  echo "ERROR: native CMakeLists missing: native/CMakeLists.txt" >&2
  exit 2
fi
if [ ! -f "$DESKTOP_SRC" ]; then
  echo "ERROR: desktop entry missing: packaging/preceptor-panel.desktop" >&2
  exit 2
fi

require_build_tools

echo "This installer does not install or rebuild engine binaries."
echo "Ensure preceptor-cve-center, preceptor-perf-center, and preceptor-drivers already resolve locally."

build_artifacts

if [ "$USER_ONLY" -eq 1 ]; then
  echo "Installing in user-only mode under ${HOME}/.local ..."
  install_binaries "$USER_BIN" "$USER_CORE"
  install -Dm644 "$ICON_SRC" "$USER_ICON"
  install -Dm644 "$DESKTOP_SRC" "$USER_DESKTOP"
else
  echo "Installing system-wide (requires root/sudo)..."
  USER_ONLY=0
  install_binaries "$SYS_BIN" "$SYS_CORE"
  run_priv install -D -o root -g root -m 0644 "$ICON_SRC" "$SYS_ICON"
  run_priv install -D -o root -g root -m 0644 "$DESKTOP_SRC" "$SYS_DESKTOP"
fi

refresh_desktop_db
echo "[OK] Preceptor Panel installed successfully."
