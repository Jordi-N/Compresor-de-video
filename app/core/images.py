"""Compresión de imágenes y copias pequeñas para subir a una web."""
import os
from app.i18n import tr
from .system import no_link


# ---------------------------------------------------------------- imágenes
IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"]
RESOLUTIONS = {"720p": (1280, 720), "1080p": (1920, 1080), "1440p": (2560, 1440), "4k": (3840, 2160),
               "8k": (7680, 4320), "original": None}
MB = 1024 * 1024


def fit_size(w, h, box):
    """Tamaño que cabe en box (orientado como la imagen) sin deformarla; nunca agranda."""
    if not box:
        return w, h
    long_side, short_side = max(box), min(box)
    bw, bh = (long_side, short_side) if w >= h else (short_side, long_side)
    k = min(bw / w, bh / h, 1)
    return max(1, round(w * k)), max(1, round(h * k))


def _encode(img, fmt, **opts):
    import io
    buf = io.BytesIO()
    img.save(buf, fmt, **opts)
    return buf.getvalue()


def _image_opts(ext, img, quality):
    """Formato y ajustes de la compresión normal, con los metadatos (EXIF, ICC) intactos."""
    meta = {k: img.info[k] for k in ("exif", "icc_profile") if img.info.get(k)}
    if ext in (".jpg", ".jpeg"):
        return "JPEG", dict(meta, quality=quality, optimize=True, progressive=True)
    if ext == ".png":
        return "PNG", dict(meta, optimize=True)
    if ext == ".webp":
        return "WEBP", dict(meta, quality=max(1, quality - 5), method=6)   # WebP rinde igual con algo menos
    if ext in (".tif", ".tiff"):
        return "TIFF", dict(meta, compression="tiff_deflate")
    return None, None   # BMP no tiene compresión: se deja como está


# Límite de píxeles al abrir: deja pasar panorámicas grandes (500 MP ≈ 1,5 GB en memoria) y para las
# imágenes manipuladas que dicen medir muchísimo para agotar la memoria (pueden venir de internet).
MAX_PIXELS = 500_000_000


def check_pixels(w, h, frames=1):
    if w * h * frames > MAX_PIXELS:
        raise ValueError(tr("Demasiado grande para abrirla: {mp} megapíxeles (máximo {max}).",
                            mp=w * h * frames // 1_000_000, max=MAX_PIXELS // 1_000_000))


def web_output(path, ext):
    """Ruta de la copia «nombre_web.ext». Una copia anterior se sobrescribe, pero no si es un enlace:
    escribir en él cambiaría el archivo al que apunta (un .tar.gz descargado puede traer uno así)."""
    return no_link(os.path.splitext(path)[0] + "_web" + ext)


def _open_image(path):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = 2 * MAX_PIXELS     # respaldo de Pillow; check_pixels corta antes con un mensaje claro
    img = Image.open(path)
    check_pixels(*img.size)
    img.load()
    return img


def web_image(img, target_bytes, box=None):
    """JPEG (o PNG de 256 colores si tiene transparencia) que pesa como mucho target_bytes.

    Baja la calidad y, si no basta, la resolución. Devuelve (bytes, extensión) o (None, None).
    """
    from PIL import ImageOps
    img = ImageOps.exif_transpose(img)        # gira según el EXIF, que no se copia (puede llevar el GPS)
    alpha = img.mode in ("RGBA", "LA", "PA") or (img.mode == "P" and "transparency" in img.info)
    img = img.convert("RGBA" if alpha else "RGB")
    w, h = fit_size(*img.size, box)
    while min(w, h) >= 16:
        small = img.resize((w, h), 1) if (w, h) != img.size else img   # 1 = LANCZOS
        if alpha:
            data = _encode(small.quantize(256, method=2), "PNG", optimize=True)
            if len(data) <= target_bytes:
                return data, ".png"
        else:
            lo, hi, best = 30, 92, None
            while lo <= hi:                   # la calidad más alta que cabe
                q = (lo + hi) // 2
                data = _encode(small, "JPEG", quality=q, optimize=True, progressive=True)
                if len(data) <= target_bytes:
                    best, lo = data, q + 1
                else:
                    hi = q - 1
            if best:
                return best, ".jpg"
        w, h = round(w * 0.75), round(h * 0.75)
    return None, None


def compress_image(path, max_res="1440p", web_mb=None, quality=85, min_gain=10):
    """Comprime una imagen. Normal: la reemplaza si ahorra al menos min_gain %, con EXIF y fecha (el umbral
    evita que recomprimir un JPEG ya hecho lo degrade). Web: crea «nombre_web.jpg»."""
    ext = os.path.splitext(path)[1].lower()
    size = os.path.getsize(path)
    st = os.stat(path)
    img = _open_image(path)
    box = RESOLUTIONS.get(max_res)
    if web_mb:
        data, out_ext = web_image(img, int(web_mb * MB), box)
        if not data:
            raise RuntimeError(tr("No cabe en {mb} MB ni a la resolución mínima.", mb=web_mb))
        out = web_output(path, out_ext)
        with open(out, "wb") as f:
            f.write(data)
        return {"result": "web", "path": out, "original": size, "nuevo": len(data)}

    fmt, opts = _image_opts(ext, img, quality)
    if not fmt:
        return {"result": "sin_ganancia", "path": path, "original": size, "nuevo": size}
    new_size = fit_size(*img.size, box)
    if new_size != img.size:
        img = img.resize(new_size, 1)
    data = _encode(img, fmt, **opts)
    if len(data) > size * (1 - min_gain / 100) or len(data) >= size:
        return {"result": "sin_ganancia", "path": path, "original": size, "nuevo": size}
    tmp = no_link(os.path.splitext(path)[0] + "_optimized" + ext)
    try:
        with open(tmp, "wb") as f:
            f.write(data)
        _open_image(tmp)                       # se puede abrir entera: si no, salta y se borra
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    os.utime(path, (st.st_atime, st.st_mtime))
    return {"result": "ok", "path": path, "original": size, "nuevo": len(data)}
