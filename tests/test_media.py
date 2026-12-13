"""Imágenes, copia web y unión de vídeos, con archivos sintéticos."""
import os
import subprocess

import pytest
from PIL import Image

from app import core as E

ffmpeg = pytest.mark.skipif(not (E.FFMPEG and E.FFPROBE), reason="ffmpeg no está instalado")


@pytest.mark.parametrize("w, h, box, expected", [
    (5000, 3000, (2560, 1440), (2400, 1440)),
    (3000, 4000, (2560, 1440), (1440, 1920)),     # vertical: la caja se gira con la foto
    (800, 600, (2560, 1440), (800, 600)),          # nunca agranda
    (5000, 3000, None, (5000, 3000)),
])
def test_fit_size(w, h, box, expected):
    assert E.fit_size(w, h, box) == expected


def test_web_video_plan():
    assert E.web_video_plan(60, 1920, 1080, 50 * E.MB)[0] == 1080       # sobra: misma resolución
    h, v, a = E.web_video_plan(600, 1920, 1080, 25 * E.MB)
    assert h < 1080 and (v + a) * 600 * 1000 / 8 <= 25 * E.MB
    assert E.web_video_plan(3600, 1920, 1080, 2 * E.MB) is None         # una hora en 2 MB: imposible


def test_join_filter_uses_silence_inputs():
    f = E.join_filter(2, 1280, 720, 30, [0, 2])
    assert "[2:a]aresample" in f and f.endswith("concat=n=2:v=1:a=1[v][a]")
    assert E.join_filter(2, 1280, 720, 30).endswith("concat=n=2:v=1:a=0[v]")


def test_natural_key():
    names = ["10-c.mp4", "2-b.mp4", "1-a.mp4"]
    assert sorted(names, key=E.natural_key) == ["1-a.mp4", "2-b.mp4", "10-c.mp4"]


def photo(path, size=(4000, 3000), alpha=False):
    """Ruido de colores: pesa como una foto real y no se comprime sin perder."""
    img = Image.frombytes("RGBA" if alpha else "RGB", size, os.urandom(size[0] * size[1] * (4 if alpha else 3)))
    img = img.resize((size[0] // 4, size[1] // 4)).resize(size)
    exif = Image.Exif()
    exif[0x010F] = "Camara de prueba"     # Make
    if alpha:
        img.save(path, "PNG")
    else:
        img.save(path, "JPEG", quality=100, exif=exif)
    os.utime(path, (1_600_000_000, 1_600_000_000))


def test_compress_image_keeps_exif_and_date(tmp_path):
    p = tmp_path / "foto.jpg"
    photo(p)
    res = E.compress_image(str(p), "1440p")
    assert res["result"] == "ok" and res["nuevo"] < res["original"]
    assert sorted(x.name for x in tmp_path.iterdir()) == ["foto.jpg"]
    with Image.open(p) as img:
        assert img.size == (1920, 1440)
        assert img.getexif()[0x010F] == "Camara de prueba"
    assert int(p.stat().st_mtime) == 1_600_000_000
    assert E.compress_image(str(p), "1440p")["result"] == "sin_ganancia"   # una segunda vez no la degrada


def test_web_copy_fits_and_drops_exif(tmp_path):
    p = tmp_path / "foto.jpg"
    photo(p)
    before = p.read_bytes()
    res = E.compress_image(str(p), "original", web_mb=0.2)
    out = tmp_path / "foto_web.jpg"
    assert res["path"] == str(out) and out.stat().st_size <= 0.2 * E.MB
    assert p.read_bytes() == before                                       # el original no se toca
    with Image.open(out) as img:
        assert 0x010F not in img.getexif()                                 # sin EXIF (puede llevar el GPS)


def test_web_copy_keeps_transparency(tmp_path):
    p = tmp_path / "logo.png"
    photo(p, (1200, 1200), alpha=True)
    res = E.compress_image(str(p), "original", web_mb=0.3)
    assert res["path"].endswith("logo_web.png") and res["nuevo"] <= 0.3 * E.MB
    with Image.open(res["path"]) as img:
        assert "transparency" in img.info or img.mode == "RGBA"


def clip(path, seconds, size, audio=True):
    cmd = [E.FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size={size}:rate=25:duration={seconds}"]
    if audio:
        cmd += ["-f", "lavfi", "-i", f"sine=f=440:duration={seconds}", "-c:a", "aac"]
    subprocess.run(cmd + ["-c:v", "libx264", "-qp", "0", str(path)], check=True)


def noop(*_):
    pass


@ffmpeg
def test_web_video_fits(tmp_path):
    p = tmp_path / "clip.mp4"
    clip(p, 4, "1280x720")
    res = E.WebVideo(str(p), 300 * 1024, noop, noop).run()
    assert res["path"] == str(tmp_path / "clip_web.mp4") and res["nuevo"] <= 300 * 1024
    assert E.probe(res["path"])["ok"]


@ffmpeg
def test_join_adds_silence_to_mute_clip(tmp_path):
    a, b = tmp_path / "1-a.mp4", tmp_path / "2-b.mp4"
    clip(a, 2, "640x360")
    clip(b, 2, "480x480", audio=False)
    out = tmp_path / "unido.mp4"
    res = E.Joiner([str(b), str(a)], str(out), ["cpu"], E.DEFAULT_SETTINGS, noop, noop).run()
    assert res["audio"]
    info = E.probe(str(out))
    assert info["res"] == "640x360" and 3.8 < info["duration"] < 4.3
    assert E.probe_has_audio(str(out))


def test_huge_images_are_refused_before_decoding(tmp_path, monkeypatch):
    from PIL import Image
    from app.core import animations as AN, images as IM
    monkeypatch.setattr(IM, "MAX_PIXELS", 1000)
    photo = tmp_path / "foto.png"
    Image.new("RGB", (40, 30)).save(photo)                   # 1200 px > 1000
    with pytest.raises(ValueError):
        IM._open_image(str(photo))
    gif = tmp_path / "anim.gif"
    frames = [Image.new("RGB", (20, 20), c) for c in ("red", "blue", "green")]   # 3 × 400 px > 1000
    frames[0].save(gif, save_all=True, append_images=frames[1:])
    with pytest.raises(ValueError):
        AN.image_frames(AN.open_image(str(gif)))
    assert AN.probe_animation(str(gif)) is None


def test_web_copy_never_writes_through_a_link(tmp_path, monkeypatch):
    from app.core import images as IM
    link = str(tmp_path / "foto_web.jpg")
    monkeypatch.setattr(IM.os.path, "islink", lambda p: p == link)     # Windows no deja crear enlaces sin permisos
    with pytest.raises(RuntimeError):
        IM.web_output(str(tmp_path / "foto.jpg"), ".jpg")
    assert IM.web_output(str(tmp_path / "otra.jpg"), ".jpg") == str(tmp_path / "otra_web.jpg")
