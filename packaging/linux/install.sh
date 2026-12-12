#!/usr/bin/env sh
# Instala la versión compilada para Linux en ~/.local (sin sudo).
# Uso: ./install.sh              (desde la carpeta descomprimida)
#      ./install.sh --uninstall
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HOME/.local/share/compresor-peliculas"
BIN="$HOME/.local/bin"
DESKTOP="$HOME/.local/share/applications/compresor-peliculas.desktop"
ICON="$HOME/.local/share/icons/hicolor/256x256/apps/compresor-peliculas.png"

if [ "$1" = "--uninstall" ]; then
    rm -rf "$APP" "$BIN/compresor-peliculas" "$DESKTOP" "$ICON"
    echo "Desinstalado. (Tu historial sigue en ~/.config/compresor-peliculas)"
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

mkdir -p "$APP" "$BIN" "$(dirname "$DESKTOP")" "$(dirname "$ICON")"
rm -rf "${APP:?}"/*
cp -r "$HERE/compresor-peliculas/." "$APP/"
ln -sf "$APP/compresor-peliculas" "$BIN/compresor-peliculas"
sed "s|^Exec=.*|Exec=$APP/compresor-peliculas|" "$HERE/compresor-peliculas.desktop" > "$DESKTOP"
cp "$HERE/icon.png" "$ICON"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$(dirname "$DESKTOP")" || true
echo "Instalado. Búscalo como \"Compresor de películas\" en el menú de aplicaciones."
