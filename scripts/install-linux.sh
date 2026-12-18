#!/bin/sh
set -eu

# Install the extracted ReconX Desktop package for the current user.
SOURCE_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DATA_HOME=${XDG_DATA_HOME:-"$HOME/.local/share"}
APP_DIR="$DATA_HOME/reconx"
APPLICATIONS_DIR="$DATA_HOME/applications"

if [ ! -x "$SOURCE_DIR/ReconX-Desktop" ]; then
    echo "ReconX-Desktop executable was not found beside this installer." >&2
    exit 1
fi
if [ ! -f "$SOURCE_DIR/reconx-logo-1024.png" ]; then
    echo "ReconX application icon was not found beside this installer." >&2
    exit 1
fi

mkdir -p "$APP_DIR" "$APPLICATIONS_DIR"
install -m 755 "$SOURCE_DIR/ReconX-Desktop" "$APP_DIR/ReconX-Desktop"
install -m 644 "$SOURCE_DIR/reconx-logo-1024.png" "$APP_DIR/reconx-logo-1024.png"

cat > "$APPLICATIONS_DIR/reconx-desktop.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=ReconX Desktop
Comment=Security reconnaissance workspace
Exec="$APP_DIR/ReconX-Desktop"
Icon=$APP_DIR/reconx-logo-1024.png
Terminal=false
Categories=Development;Security;
StartupNotify=true
EOF
chmod 644 "$APPLICATIONS_DIR/reconx-desktop.desktop"

printf '%s\n' "ReconX Desktop installed for the current user."
printf '%s\n' "Launch it from your applications menu or run: \"$APP_DIR/ReconX-Desktop\""
