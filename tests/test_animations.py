"""Animaciones: planificación pura y conversiones reales de animaciones sintéticas (nunca archivos del usuario)."""
import json
import os
import subprocess
from fractions import Fraction

import pytest
from PIL import Image

from app import core as E
from app.core import animations as AN

DURATIONS = [50, 100, 150, 200]        # tiempos variables: el último no se puede perder
needs_ffmpeg = pytest.mark.skipif(not (E.FFMPEG and E.FFPROBE), reason="ffmpeg no está instalado")


def sticker_frames(size=(65, 49)):
    """Mitad opaca y mitad transparente que se alternan, con bordes duros (como un sticker sin antialias)."""
    w, h = size
    frames = []
    for i in range(len(DURATIONS)):
        im = Image.new("RGBA", size, (0, 0, 0, 0))
        im.paste((255, 0, 0, 255) if i % 2 == 0 else (0, 0, 255, 255),
                 (0, 0, w // 2, h) if i % 2 == 0 else (w // 2, 0, w, h))
        frames.append(im)
    return frames


def save_anim(path, frames, durations=DURATIONS):
    gif = {"disposal": 2} if str(path).endswith(".gif") else {}     # cada fotograma borra el anterior
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=durations, loop=0, **gif)
    return str(path)


def read_image(path):
    with AN.open_image(path) as img:
        return AN.image_frames(img), img.info.get("loop")


def ffprobe(path):
    out = subprocess.run([E.FFPROBE, "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,pix_fmt,nb_read_frames:format=duration", "-of", "json", str(path)],
                         capture_output=True, text=True).stdout
    data = json.loads(out)
    return data["streams"][0], float(data["format"]["duration"])


def first_frame_pixel(path, xy, decoder=()):
    """Píxel RGBA del primer fotograma decodificado por ffmpeg."""
    st, _ = ffprobe(path)
    raw = subprocess.run([E.FFMPEG, "-v", "error", *decoder, "-i", str(path), "-frames:v", "1", "-f", "rawvideo",
                          "-pix_fmt", "rgba", "-"], capture_output=True).stdout
    i = (xy[1] * st["width"] + xy[0]) * 4
    return tuple(raw[i:i + 4])


# ---------------------------------------------------------------- lógica pura
def test_natural_fps_keeps_pauses_or_averages_video_timing():
    assert AN.natural_fps([40] * 10) == 25
    assert AN.natural_fps(DURATIONS) == 20
    assert AN.natural_fps([33, 34, 33]) == 30
    assert AN.natural_fps([60, 70, 60, 70]) == Fraction(200, 13)         # GIF de 15 fps en centésimas


def test_output_fps():
    assert AN.output_fps(Fraction(20), Fraction(20), "gif") is None       # tiempos originales intactos
    assert AN.output_fps(Fraction(20), Fraction(20), "webm") is None
    assert AN.output_fps(Fraction(20), Fraction(20), "mp4") == 20         # ritmo constante: último fotograma
    assert AN.output_fps(Fraction(15), Fraction(25), "gif") == 15
    assert AN.output_fps(Fraction(100), Fraction(100), "gif") == 50       # centésimas del GIF
    assert AN.output_fps(Fraction(100), Fraction(100), "webm") == 60


def test_output_size_never_upscales_and_mp4_is_even():
    assert AN.output_size(512, 512, 0, "gif") == (512, 512)
    assert AN.output_size(512, 512, 320, "webp") == (320, 320)
    assert AN.output_size(100, 50, 512, "gif") == (100, 50)
    assert AN.output_size(65, 49, 0, "mp4") == (64, 48)
    assert AN.output_size(1920, 1080, 320, "mp4") == (320, 180)


def test_web_steps_go_from_more_to_less_data():
    steps = AN.web_steps(512, Fraction(24))
    assert steps[0] == (512, 24) and steps[-1] == (128, 10)
    rates = [s * s * f for s, f in steps]
    assert rates == sorted(rates, reverse=True)
    assert AN.web_steps(100, Fraction(8)) == [(100, 8)]


def test_filter_graph():
    g = AN.filter_graph("gif", (320, 320), None, True)
    assert g.startswith("[0:v]scale=320:320") and "reserve_transparent=1" in g and g.endswith("[out]")
    g = AN.filter_graph("gif", (320, 320), Fraction(15), True, "#ffffff")
    assert "fps=15," in g and "drawbox=c=#ffffff" in g and "reserve_transparent=0" in g
    assert AN.filter_graph("webm", (64, 48), None, True).endswith("format=yuva420p[out]")
    assert AN.filter_graph("mp4", (64, 48), Fraction(20), False).endswith("format=yuv420p[out]")


def test_static_png_and_webp_are_left_to_the_images_page(tmp_path):
    Image.new("RGBA", (8, 8)).save(tmp_path / "fija.png")
    Image.new("RGBA", (8, 8)).save(tmp_path / "fija.webp")
    Image.new("RGB", (8, 8)).save(tmp_path / "foto.jpg")
    save_anim(tmp_path / "anim.webp", sticker_frames())
    save_anim(tmp_path / "anim.png", sticker_frames())
    save_anim(tmp_path / "anim.gif", sticker_frames())
    found = [os.path.basename(p) for p in AN.collect_animations(str(tmp_path), False)]
    assert found == ["anim.gif", "anim.png", "anim.webp"]


def test_webp_with_trimmed_opaque_subframes_keeps_its_transparency(tmp_path):
    """libwebp recorta los subfotogramas opacos y no marca alfa: sin open_image, Pillow daría fondo negro."""
    path = save_anim(tmp_path / "s.webp", sticker_frames())
    (frames, durations), _ = read_image(path)
    assert durations == DURATIONS
    assert frames[0].getpixel((60, 5))[3] == 0 and frames[0].getpixel((5, 5))[3] == 255
    info = AN.probe_animation(path)
    assert info["alpha"] and info["frames"] == 4 and info["duration"] == 0.5 and (info["w"], info["h"]) == (65, 49)


# ---------------------------------------------------------------- conversiones reales
@needs_ffmpeg
@pytest.mark.parametrize("src_ext", [".webp", ".gif", ".png"])
@pytest.mark.parametrize("fmt", ["gif", "webp"])
def test_image_outputs_keep_timing_alpha_and_loop(tmp_path, src_ext, fmt):
    src = save_anim(tmp_path / f"s{src_ext}", sticker_frames())
    before = (tmp_path / f"s{src_ext}").read_bytes()
    expected = AN.unique_path(os.path.splitext(src)[0] + AN.FORMATS[fmt])   # s.gif, o «s (1).webp» si es el mismo
    res = AN.AnimationJob(src, fmt).run()
    assert res["path"] == expected and (tmp_path / f"s{src_ext}").read_bytes() == before
    (frames, durations), loop = read_image(res["path"])
    assert durations == DURATIONS and loop == 0
    assert frames[0].size == (65, 49)
    assert frames[0].getpixel((60, 5))[3] == 0 and frames[0].getpixel((5, 5))[3] == 255
    assert frames[1].getpixel((5, 5))[3] == 0 and frames[1].getpixel((60, 5))[3] == 255   # sin rastros


@needs_ffmpeg
def test_gif_with_centisecond_timing_keeps_every_frame(tmp_path):
    durations = [60, 70, 60, 70, 60, 70]
    frames = [Image.new("RGBA", (40, 30), (40 * i, 0, 0, 255)) for i in range(len(durations))]
    src = save_anim(tmp_path / "s.gif", frames, durations)
    for fmt in ("gif", "webp"):
        res = AN.AnimationJob(src, fmt).run()
        (_, out), _ = read_image(res["path"])
        assert out == durations if fmt == "gif" else sum(out) == sum(durations)


@needs_ffmpeg
def test_gif_flatten_resize_and_fps_cap(tmp_path):
    src = save_anim(tmp_path / "s.webp", sticker_frames((128, 96)))
    res = AN.AnimationJob(src, "gif", max_side=64, max_fps=10, flatten=True, background="#00ff00").run()
    (frames, durations), _ = read_image(res["path"])
    assert frames[0].size == (64, 48) and set(durations) == {100} and sum(durations) == 500
    r, g, b, a = frames[0].getpixel((60, 5))
    assert a == 255 and g > 200 and r < 60 and b < 60


@needs_ffmpeg
def test_mp4_is_flattened_even_and_keeps_total_duration(tmp_path):
    src = save_anim(tmp_path / "s.webp", sticker_frames())
    res = AN.AnimationJob(src, "mp4", background="#ffffff").run()
    st, duration = ffprobe(res["path"])
    assert (st["width"], st["height"], st["pix_fmt"]) == (64, 48, "yuv420p")
    assert duration == pytest.approx(0.5, abs=0.02)
    assert min(first_frame_pixel(res["path"], (60, 5))[:3]) > 230     # transparente → blanco
    assert first_frame_pixel(res["path"], (5, 5))[0] > 200


@needs_ffmpeg
def test_webm_keeps_alpha_and_timing(tmp_path):
    src = save_anim(tmp_path / "s.png", sticker_frames())
    res = AN.AnimationJob(src, "webm").run()
    st, duration = ffprobe(res["path"])
    assert duration == pytest.approx(0.5, abs=0.02)
    assert first_frame_pixel(res["path"], (60, 5), ["-c:v", "libvpx-vp9"])[3] < 20
    assert first_frame_pixel(res["path"], (5, 5), ["-c:v", "libvpx-vp9"])[3] > 235
    back = AN.AnimationJob(res["path"], "webp").run()                   # WebM con alfa como entrada
    (frames, durations), _ = read_image(back["path"])
    assert sum(durations) == 500 and frames[0].getpixel((60, 5))[3] < 20


@needs_ffmpeg
def test_video_clip_to_gif(tmp_path):
    clip = tmp_path / "clip.mp4"
    subprocess.run([E.FFMPEG, "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=30:duration=1",
                    "-f", "lavfi", "-i", "sine=duration=1", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-shortest",
                    str(clip)], check=True)
    info = AN.probe_animation(str(clip))
    assert info["fps"] == 30 and not info["alpha"]
    res = AN.AnimationJob(str(clip), "gif", max_side=128, max_fps=15).run()
    (frames, durations), _ = read_image(res["path"])
    assert frames[0].size == (128, 96) and len(frames) == 15
    assert sum(durations) == pytest.approx(1000, abs=20)


@needs_ffmpeg
def test_web_limit_shrinks_until_it_fits_or_fails_cleanly(tmp_path):
    noisy = [Image.effect_noise((256, 256), 80).convert("RGBA") for _ in range(12)]
    src = save_anim(tmp_path / "ruido.png", noisy, [40] * 12)
    res = AN.AnimationJob(src, "gif", web_mb=0.3).run()
    assert res["nuevo"] <= 0.3 * E.MB and res["w"] < 256
    with pytest.raises(RuntimeError, match="No cabe"):
        AN.AnimationJob(src, "gif", web_mb=0.001).run()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["ruido.gif", "ruido.png"]     # sin «ruido (1).gif»


@needs_ffmpeg
def test_cancel_removes_the_partial_file(tmp_path):
    src = save_anim(tmp_path / "s.webp", sticker_frames())
    job = AN.AnimationJob(src, "gif")
    job.cancel()
    with pytest.raises(E.Cancelled):
        job.run()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["s.webp"]
