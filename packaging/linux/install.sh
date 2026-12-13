#!/usr/bin/env sh
# Instala la versión compilada para Linux en ~/.local (sin sudo).
# Uso: ./install.sh              (desde la carpeta descomprimida)
#      ./install.sh --uninstall
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HOME/.local/share/gestor-multimedia"
BIN="$HOME/.local/bin"
DESKTOP="$HOME/.local/share/applications/gestor-multimedia.desktop"
ICON="$HOME/.local/share/icons/hicolor/256x256/apps/gestor-multimedia.png"

if [ "$1" = "--uninstall" ]; then
    rm -rf "$APP" "$BIN/gestor-multimedia" "$DESKTOP" "$ICON"
    echo "Desinstalado. (Tu historial sigue en ~/.config/gestor-multimedia)"
    exit 0
fi

MISSING=""
for dep in ffmpeg ffprobe mkvmerge mkvpropedit; do
    command -v "$dep" >/dev/null 2>&1 || MISSING="$MISSING $dep"
done
if [ -n "$MISSING" ]; then
    echo "Aviso: faltan:$MISSING"
    echo "  Debian/Ubuntu: sudo apt install ffmpeg mkvtoolnix"
    echo "  Fedora:        sudo dnf install ffmpeg mkvtoolnix   (ffmpeg desde RPM Fusion)"
    echo "  Arch:          sudo pacman -S ffmpeg mkvtoolnix-cli"
fi

# Quita la instalación con el nombre anterior («Compresor de vídeo»).
rm -rf "$HOME/.local/share/compresor-video" "$BIN/compresor-video" "$HOME/.local/share/applications/compresor-video.desktop" \
    "$HOME/.local/share/icons/hicolor/256x256/apps/compresor-video.png"

mkdir -p "$APP" "$BIN" "$(dirname "$DESKTOP")" "$(dirname "$ICON")"
rm -rf "${APP:?}"/*
cp -r "$HERE/gestor-multimedia/." "$APP/"
ln -sf "$APP/gestor-multimedia" "$BIN/gestor-multimedia"
sed "s|^Exec=.*|Exec=$APP/gestor-multimedia|" "$HERE/gestor-multimedia.desktop" > "$DESKTOP"
cp "$HERE/icon.png" "$ICON"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$(dirname "$DESKTOP")" || true
echo "Instalado. Búscalo como \"Gestor multimedia\" en el menú de aplicaciones."
