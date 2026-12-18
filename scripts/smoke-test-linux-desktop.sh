#!/bin/sh
set -eu

PACKAGE_DIR=${1:-package}
PACKAGE_DIR=$(CDPATH= cd -- "$PACKAGE_DIR" && pwd)
INSTALLER="$PACKAGE_DIR/install.sh"

if [ ! -x "$INSTALLER" ]; then
    echo "Linux desktop installer is missing or not executable." >&2
    exit 1
fi

TEST_HOME=$(mktemp -d)
trap 'rm -rf "$TEST_HOME"' EXIT HUP INT TERM
export HOME="$TEST_HOME"
export XDG_DATA_HOME="$TEST_HOME/.local/share"

"$INSTALLER"

APP="$XDG_DATA_HOME/reconx/ReconX-Desktop"
ICON="$XDG_DATA_HOME/reconx/reconx-logo-1024.png"
DESKTOP_FILE="$XDG_DATA_HOME/applications/reconx-desktop.desktop"

test -x "$APP"
test -f "$ICON"
test -f "$DESKTOP_FILE"
grep -F "Exec=\"$APP\"" "$DESKTOP_FILE" >/dev/null
grep -F "Icon=$ICON" "$DESKTOP_FILE" >/dev/null

# Start the installed frozen application with Qt's offscreen platform.
# A timeout exit (124) means the GUI event loop stayed alive as expected.
set +e
QT_QPA_PLATFORM=offscreen timeout 8s "$APP" >"$TEST_HOME/gui-smoke.log" 2>&1
STATUS=$?
set -e
if [ "$STATUS" -ne 124 ]; then
    cat "$TEST_HOME/gui-smoke.log" >&2
    echo "Installed ReconX Desktop did not remain running (exit $STATUS)." >&2
    exit 1
fi

echo "Linux installer and packaged GUI launch smoke test passed."
