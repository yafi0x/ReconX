#!/bin/sh
set -eu

PACKAGE_DIR=${1:-package}
PACKAGE_DIR=$(CDPATH= cd -- "$PACKAGE_DIR" && pwd)
INSTALLER="$PACKAGE_DIR/install.sh"
EXECUTABLE="$PACKAGE_DIR/ReconX-Desktop"

for required in "$EXECUTABLE" "$PACKAGE_DIR/reconx-logo-1024.png" "$INSTALLER" "$PACKAGE_DIR/uninstall.sh" "$PACKAGE_DIR/README.md" "$PACKAGE_DIR/LICENSE"; do
    if [ ! -f "$required" ]; then
        echo "Required Linux desktop package file is missing: $required" >&2
        exit 1
    fi
done
test -x "$EXECUTABLE" || { echo "Desktop executable is not executable." >&2; exit 1; }
test -x "$INSTALLER" || { echo "Linux desktop installer is not executable." >&2; exit 1; }

TEST_HOME=$(mktemp -d "${TMPDIR:-/tmp}/reconx smoke test.XXXXXX")
trap 'rm -rf "$TEST_HOME"' EXIT HUP INT TERM
export HOME="$TEST_HOME"
export XDG_DATA_HOME="$TEST_HOME/xdg data"
export QT_QPA_PLATFORM=offscreen

# Exercise the packaged binary directly from outside the package/repository.
set +e
timeout 8s "$EXECUTABLE" >"$TEST_HOME/direct-gui.log" 2>&1
STATUS=$?
set -e
if [ "$STATUS" -ne 124 ]; then
    cat "$TEST_HOME/direct-gui.log" >&2
    echo "Packaged GUI did not remain running during direct-launch smoke test (exit $STATUS)." >&2
    exit 1
fi

"$INSTALLER"
APP="$XDG_DATA_HOME/reconx/ReconX-Desktop"
ICON="$XDG_DATA_HOME/reconx/reconx-logo-1024.png"
UNINSTALLER="$XDG_DATA_HOME/reconx/uninstall.sh"
DESKTOP_FILE="$XDG_DATA_HOME/applications/reconx-desktop.desktop"

test -x "$APP"
test -f "$ICON"
test -x "$UNINSTALLER"
test -f "$DESKTOP_FILE"
grep -F "Exec=\"$APP\"" "$DESKTOP_FILE" >/dev/null
grep -F "Icon=$ICON" "$DESKTOP_FILE" >/dev/null

# Start the installed frozen application; timeout 124 means its Qt event loop stayed alive.
set +e
timeout 8s "$APP" >"$TEST_HOME/installed-gui.log" 2>&1
STATUS=$?
set -e
if [ "$STATUS" -ne 124 ]; then
    cat "$TEST_HOME/installed-gui.log" >&2
    echo "Installed ReconX Desktop did not remain running (exit $STATUS)." >&2
    exit 1
fi

"$UNINSTALLER"
test ! -e "$APP"
test ! -e "$ICON"
test ! -e "$DESKTOP_FILE"
echo "Linux desktop archive, direct launch, installer, app-menu entry, launch, and uninstall tests passed."
