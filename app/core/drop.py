"""Archivos arrastrados a la ventana: a qué página van."""
import os
from collections import Counter
from .animations import ANIMATION_EXTENSIONS, is_animated
from .audio import AUDIO_EXTENSIONS
from .images import IMAGE_EXTENSIONS
from .media import VIDEO_EXTENSIONS, collect_media

ALL_EXTENSIONS = sorted(set(VIDEO_EXTENSIONS + IMAGE_EXTENSIONS + AUDIO_EXTENSIONS + ANIMATION_EXTENSIONS))


def pages_for(path):
    """Páginas que aceptan el archivo; la primera es la preferida. PNG y WebP van a Animaciones solo si
    son animados; MP4 y WebM, a Vídeos salvo que ya estés en Animaciones."""
    ext = os.path.splitext(path)[1].lower()
    out = []
    if ext in VIDEO_EXTENSIONS:
        out.append("videos")
    animated = ext in ANIMATION_EXTENSIONS and (ext not in (".png", ".webp") or is_animated(path))
    if animated:
        out.append("animations")
    if ext in IMAGE_EXTENSIONS and not animated:
        out.append("images")
    if ext in AUDIO_EXTENSIONS:
        out.append("audio")
    return out


def route_drop(paths, current, recursive):
    """(página, archivos que acepta, cuántos se descartan). Se queda en la página actual si acepta alguno;
    si no, va a la preferida por más archivos. Las carpetas se expanden."""
    files = []
    for p in paths:
        files += collect_media(p, recursive, ALL_EXTENSIONS) if os.path.isdir(p) else [p]
    pages = {f: pages_for(f) for f in files}
    pages = {f: ps for f, ps in pages.items() if ps}
    if not pages:
        return None, [], len(files)
    if not any(current in ps for ps in pages.values()):
        current = Counter(ps[0] for ps in pages.values()).most_common(1)[0][0]
    accepted = [f for f, ps in pages.items() if current in ps]
    return current, accepted, len(files) - len(accepted)
