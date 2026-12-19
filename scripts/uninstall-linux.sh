#!/bin/sh
set -eu
: "${HOME:?HOME must be set for a per-user uninstall}"
DATA_HOME=${XDG_DATA_HOME:-"$HOME/.local/share"}
case "$DATA_HOME" in
    /*) ;;
    *) DATA_HOME="$HOME/.local/share" ;;
esac
APP_DIR="$DATA_HOME/reconx"
DESKTOP_FILE="$DATA_HOME/applications/reconx-desktop.desktop"

if [ -f "$DESKTOP_FILE" ] &&
   grep -F "Exec=\"$APP_DIR/ReconX-Desktop\"" "$DESKTOP_FILE" >/dev/null 2>&1; then
    rm -f "$DESKTOP_FILE"
fi
rm -f "$APP_DIR/ReconX-Desktop" "$APP_DIR/reconx-logo-1024.png" "$APP_DIR/.reconx-install" "$APP_DIR/uninstall.sh"
rmdir "$APP_DIR" 2>/dev/null || true
printf '%s\n' "ReconX Desktop uninstalled for the current user."
