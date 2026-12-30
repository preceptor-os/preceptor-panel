#!/usr/bin/env bash
# Preceptor Panel installer.
# Installs the unprivileged PyQt6 shell only.
# Does not install, rebuild, or vendor the CVE, Perf, or Drivers engines.
# Does not install Polkit helpers; those belong to the engine repositories.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
USER_ONLY=0
UNINSTALL=0

LAUNCHER_SRC="${SCRIPT_DIR}/ui/preceptor-panel"
PKG_SRC="${SCRIPT_DIR}/ui/preceptor_panel"
DESKTOP_SRC="${SCRIPT_DIR}/packaging/preceptor-panel.desktop"

USER_BIN="${HOME}/.local/bin/preceptor-panel"
USER_LIB="${HOME}/.local/share/preceptor-panel"
USER_DESKTOP="${HOME}/.local/share/applications/preceptor-panel.desktop"

SYS_BIN="/usr/local/bin/preceptor-panel"
SYS_LIB="/usr/local/share/preceptor-panel"
SYS_DESKTOP="/usr/share/applications/preceptor-panel.desktop"

usage() {
  cat << 'EOF'
Usage: ./install.sh [options]

Options:
  --user         Install to ~/.local without sudo
  --uninstall    Remove the panel launcher, package tree, and desktop entry
  -h, --help     Show this help message

Engines are not installed by this script. preceptor-cve-center,
preceptor-perf-center, and preceptor-drivers must already resolve on PATH
or in the standard local prefixes. Distro package python-pyqt6 is required.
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

write_wrapper() {
  local dest="$1"
  local launcher="$2"
  local tmp
  tmp="$(mktemp)"
  cat > "$tmp" << EOF
#!/usr/bin/env bash
exec "${launcher}" "\$@"
EOF
  chmod 0755 "$tmp"
  if [ "$USER_ONLY" -eq 1 ] || [ "$UNINSTALL" -eq 1 ]; then
    mkdir -p "$(dirname "$dest")"
    mv "$tmp" "$dest"
  else
    run_priv mkdir -p "$(dirname "$dest")"
    run_priv install -D -o root -g root -m 0755 "$tmp" "$dest"
    rm -f "$tmp"
  fi
}

install_tree() {
  local lib_dst="$1"
  if [ "$USER_ONLY" -eq 1 ]; then
    mkdir -p "$lib_dst"
    install -Dm755 "$LAUNCHER_SRC" "${lib_dst}/preceptor-panel"
    rm -rf "${lib_dst}/preceptor_panel"
    cp -a "$PKG_SRC" "${lib_dst}/preceptor_panel"
    find "$lib_dst" -type d -name '__pycache__' -prune -exec rm -rf {} +
  else
    run_priv mkdir -p "$lib_dst"
    run_priv install -D -o root -g root -m 0755 "$LAUNCHER_SRC" "${lib_dst}/preceptor-panel"
    run_priv rm -rf "${lib_dst}/preceptor_panel"
    run_priv cp -a "$PKG_SRC" "${lib_dst}/preceptor_panel"
    run_priv find "$lib_dst" -type d -name '__pycache__' -prune -exec rm -rf {} +
    run_priv chown -R root:root "$lib_dst"
    run_priv find "$lib_dst" -type d -exec chmod 0755 {} +
    run_priv find "$lib_dst" -type f -name '*.py' -exec chmod 0644 {} +
    run_priv chmod 0755 "${lib_dst}/preceptor-panel"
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
  rm -f "$USER_BIN" "$USER_DESKTOP"
  rm -rf "$USER_LIB"
  if [ "$USER_ONLY" -eq 0 ]; then
    run_priv rm -f "$SYS_BIN" "$SYS_DESKTOP"
    run_priv rm -rf "$SYS_LIB"
  fi
  refresh_desktop_db
  echo "[OK] Uninstall complete."
  exit 0
fi

if [ ! -f "$LAUNCHER_SRC" ]; then
  echo "ERROR: launcher missing: ui/preceptor-panel" >&2
  exit 2
fi
if [ ! -d "$PKG_SRC" ]; then
  echo "ERROR: package missing: ui/preceptor_panel/" >&2
  exit 2
fi
if [ ! -f "$DESKTOP_SRC" ]; then
  echo "ERROR: desktop entry missing: packaging/preceptor-panel.desktop" >&2
  exit 2
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 is required." >&2
  exit 2
fi
if ! python3 -c "import PyQt6.QtWidgets" >/dev/null 2>&1; then
  echo "ERROR: PyQt6 is required (install the distro package python-pyqt6)." >&2
  exit 2
fi

echo "This installer does not install or rebuild engine binaries."
echo "Ensure preceptor-cve-center, preceptor-perf-center, and preceptor-drivers already resolve locally."

if [ "$USER_ONLY" -eq 1 ]; then
  echo "Installing in user-only mode under ${HOME}/.local ..."
  install_tree "$USER_LIB"
  write_wrapper "$USER_BIN" "${USER_LIB}/preceptor-panel"
  install -Dm644 "$DESKTOP_SRC" "$USER_DESKTOP"
else
  echo "Installing system-wide (requires root/sudo)..."
  USER_ONLY=0
  install_tree "$SYS_LIB"
  write_wrapper "$SYS_BIN" "${SYS_LIB}/preceptor-panel"
  run_priv install -D -o root -g root -m 0644 "$DESKTOP_SRC" "$SYS_DESKTOP"
fi

refresh_desktop_db
echo "[OK] Preceptor Panel installed successfully."
