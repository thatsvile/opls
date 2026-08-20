#!/usr/bin/env bash
# Install the built opls binary for the current user and register a .desktop entry
# so opls appears in application menus and can be chosen as a default text editor.
#
# User paths (no root required):
#   binary  -> ~/.local/bin/opls
#   desktop -> ~/.local/share/applications/opls.desktop
#   icon    -> ~/.local/share/icons/hicolor/32x32/apps/opls.png
#
# Note: menus pick up ~/.local/share/applications the same way as
# /usr/share/applications; writing under /usr/share requires root and is
# not used here because the binary lives under ~/.local.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BINARY_SRC="${1:-$ROOT/dist/opls}"
DESKTOP_SRC="$ROOT/extras/opls.desktop"
ICON_SRC="$ROOT/extras/icon.png"

BIN_DIR="${XDG_BIN_HOME:-$HOME/.local/bin}"
APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/32x32/apps"

if [[ ! -f "$BINARY_SRC" ]]; then
  echo "error: built binary not found: $BINARY_SRC" >&2
  echo "Build first with: ./scripts/build-binary.sh" >&2
  echo "Or pass a path: $0 /path/to/opls" >&2
  exit 1
fi

if [[ ! -f "$DESKTOP_SRC" ]]; then
  echo "error: missing desktop entry: $DESKTOP_SRC" >&2
  exit 1
fi

if [[ ! -f "$ICON_SRC" ]]; then
  echo "error: missing icon: $ICON_SRC" >&2
  exit 1
fi

mkdir -p "$BIN_DIR" "$APP_DIR" "$ICON_DIR"

install -m 755 "$BINARY_SRC" "$BIN_DIR/opls"
install -m 644 "$ICON_SRC" "$ICON_DIR/opls.png"
install -m 644 "$DESKTOP_SRC" "$APP_DIR/opls.desktop"

# Launch via foot with an absolute opls path so the app opens from menus/file managers.
tmp_desktop="$(mktemp)"
sed -E \
  -e "s|^Exec=foot -e opls |Exec=foot -e $BIN_DIR/opls |" \
  -e "s|^Exec=opls |Exec=foot -e $BIN_DIR/opls |" \
  "$APP_DIR/opls.desktop" >"$tmp_desktop"
mv "$tmp_desktop" "$APP_DIR/opls.desktop"
chmod 644 "$APP_DIR/opls.desktop"

if ! command -v foot >/dev/null 2>&1; then
  echo "warning: 'foot' was not found on PATH; the desktop entry will not start until foot is installed." >&2
fi

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true
fi

if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -f -t \
    "${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor" >/dev/null 2>&1 || true
fi

echo "Installed:"
echo "  $BIN_DIR/opls"
echo "  $APP_DIR/opls.desktop"
echo "  $ICON_DIR/opls.png"
echo
if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
  echo "Note: $BIN_DIR is not on your PATH. Add this to your shell config:"
  echo "  export PATH=\"$BIN_DIR:\$PATH\""
  echo
fi

echo "To prefer opls for plain text (and refresh menus if needed):"
echo "  xdg-mime default opls.desktop text/plain"
echo "  # optional extras:"
echo "  xdg-mime default opls.desktop text/markdown"
echo "  xdg-mime default opls.desktop text/x-python"
