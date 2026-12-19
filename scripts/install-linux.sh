#!/bin/sh
set -eu

# Install the extracted ReconX Desktop package for the current user.
SOURCE_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
: "${HOME:?HOME must be set for a per-user installation}"
DATA_HOME=${XDG_DATA_HOME:-"$HOME/.local/share"}
case "$DATA_HOME" in
    /*) ;;
    *) DATA_HOME="$HOME/.local/share" ;;
esac
APP_DIR="$DATA_HOME/reconx"
APPLICATIONS_DIR="$DATA_HOME/applications"
DESKTOP_FILE="$APPLICATIONS_DIR/reconx-desktop.desktop"

for required in ReconX-Desktop reconx-logo-1024.png; do
    if [ ! -f "$SOURCE_DIR/$required" ]; then
        echo "Required package file is missing: $SOURCE_DIR/$required" >&2
        exit 1
    fi
done
if [ ! -x "$SOURCE_DIR/ReconX-Desktop" ]; then
    echo "ReconX-Desktop exists but is not executable. Run: chmod +x \"$SOURCE_DIR/ReconX-Desktop\"" >&2
    exit 1
fi
if ! command -v install >/dev/null 2>&1; then
    echo "The 'install' command is required (usually provided by coreutils)." >&2
    exit 1
fi

# Do not replace a desktop entry that does not belong to this installation.
if [ -e "$DESKTOP_FILE" ] &&
   ! grep -F "Exec=\"$APP_DIR/ReconX-Desktop\"" "$DESKTOP_FILE" >/dev/null 2>&1; then
    echo "Refusing to overwrite an existing unrelated desktop entry: $DESKTOP_FILE" >&2
    exit 1
fi

if { [ -e "$APP_DIR/ReconX-Desktop" ] || [ -e "$APP_DIR/reconx-logo-1024.png" ]; } &&
   [ ! -f "$APP_DIR/.reconx-install" ]; then
    if [ ! -f "$APP_DIR/ReconX-Desktop" ] ||
       [ ! -f "$APP_DIR/reconx-logo-1024.png" ] ||
       [ ! -f "$DESKTOP_FILE" ] ||
       ! grep -F "Exec=\"$APP_DIR/ReconX-Desktop\"" "$DESKTOP_FILE" >/dev/null 2>&1; then
        echo "Refusing to overwrite files in an existing, unrecognized directory: $APP_DIR" >&2
        exit 1
    fi
fi

mkdir -p "$APP_DIR" "$APPLICATIONS_DIR"
install -m 755 "$SOURCE_DIR/ReconX-Desktop" "$APP_DIR/ReconX-Desktop"
install -m 644 "$SOURCE_DIR/reconx-logo-1024.png" "$APP_DIR/reconx-logo-1024.png"
printf '%s\\n' "ReconX Desktop" > "$APP_DIR/.reconx-install"

cat > "$APP_DIR/uninstall.sh" <<'UNINSTALL'
#!/bin/sh
set -eu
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

# Remove only files owned by ReconX; preserve anything else in the directory.
rm -f "$APP_DIR/ReconX-Desktop" "$APP_DIR/reconx-logo-1024.png" "$APP_DIR/.reconx-install" "$APP_DIR/uninstall.sh"
rmdir "$APP_DIR" 2>/dev/null || true
printf '%s\n' "ReconX Desktop uninstalled for the current user."
UNINSTALL
chmod 755 "$APP_DIR/uninstall.sh"

cat > "$DESKTOP_FILE" <<EOF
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
chmod 644 "$DESKTOP_FILE"

printf '%s\n' "ReconX Desktop installed for the current user."
printf '%s\n' "Launch it from your applications menu or run: \"$APP_DIR/ReconX-Desktop\""
printf '%s\n' "Uninstall with: \"$APP_DIR/uninstall.sh\""
