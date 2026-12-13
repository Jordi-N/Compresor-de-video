"""Audio: lógica pura y codificaciones reales de archivos sintéticos (necesita ffmpeg con libmp3lame y libopus)."""
import os
import subprocess

import pytest

from app import core as E
from app.core import audio as A

needs_ffmpeg = pytest.mark.skipif(not (E.FFMPEG and E.FFPROBE), reason="ffmpeg no está instalado")
OLD = 1_600_000_000


# ---------------------------------------------------------------- lógica pura
def test_lossless_is_decided_by_codec():
    assert all(A.is_lossless(c) for c in ("flac", "alac", "pcm_s16le", "pcm_s24be", "wmalossless"))
    assert not any(A.is_lossless(c) for c in ("mp3", "aac", "opus", "vorbis", "wmav2", "adpcm_ms"))


def test_unique_path_never_overwrites(tmp_path):
    p = tmp_path / "nota.mp3"
    assert A.unique_path(str(p)) == str(p)
    p.write_bytes(b"x")
    assert A.unique_path(str(p)) == str(tmp_path / "nota (1).mp3")
    (tmp_path / "nota (1).mp3").write_bytes(b"x")
    assert A.unique_path(str(p)) == str(tmp_path / "nota (2).mp3")


def test_tag_overrides():
    tags = {"title": "Tema [www.site.com][user]", "artist": "Artista", "album": "Disco www.descargas.com"}
    assert A.tag_overrides(tags) == {}
    assert A.tag_overrides(tags, clean=True) == {"title": "Tema", "album": "Disco"}
    assert A.tag_overrides(tags, title="archivo", clean=True) == {"title": "archivo", "album": "Disco"}


def test_check_output():
    good = {"ok": True, "duration": 10.3}
    assert A.check_output(good, 10.0, 1000, 999) == "ok"
    assert A.check_output(good, 10.0, 1000, 1000) == "bigger"
    assert A.check_output({"ok": True, "duration": 10.6}, 10.0, 1000, 999) == "duration"
    assert A.check_output(good, None, 1000, 999) == "duration"
    assert A.check_output({"ok": False, "duration": 10.0}, 10.0, 1000, 999) == "no_audio"
    # convertir: la duración de un AAC suelto es una estimación; basta con que tenga audio
    assert A.check_output({"ok": True, "duration": None}) == "ok"


def test_build_args_covers_and_tags():
    info = {"stream_tags": False, "channels": 6, "tags": {"title": "x"}, "covers": [(1, 1600, 1200), (2, 500, 500)]}
    args = A.build_args("in.flac", "out.mp3", "mp3", "v2", info, shrink_covers=True)
    assert args[-1] == "out.mp3" and ["-ac", "2"] == args[args.index("-ac"):args.index("-ac") + 2]
    assert "scale=1000:750" in args and args[args.index("-c:v:1") + 1] == "copy"
    opus = A.build_args("in.flac", "out.opus", "opus", "128", info)
    assert "0:1" not in opus and "-ac" not in opus
    assert "0:s:a:0" in A.build_args("in.ogg", "o.mp3", "mp3", "v2", dict(info, stream_tags=True, covers=[]))


def test_every_format_has_its_default_quality():
    assert all(E.DEFAULT_SETTINGS[f"audio_quality_{f}"] in A.QUALITIES[f] for f in A.FORMATS)


# ---------------------------------------------------------------- codificaciones reales
def make_audio(path, codec_args, tags=(), cover=False, stream_tags=False, duration=4):
    cmd = [E.FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=f=440:duration={duration}:sample_rate=44100"]
    if cover:
        jpg = str(path) + ".jpg"
        subprocess.run([E.FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=1600x1200", "-frames:v", "1",
                        jpg], check=True)
        cmd += ["-i", jpg]
    cmd += ["-map", "0"] + (["-map", "1", "-c:v", "copy", "-disposition:v", "attached_pic"] if cover else [])
    for k, v in tags:
        cmd += ["-metadata:s:a:0" if stream_tags else "-metadata", f"{k}={v}"]
    subprocess.run(cmd + codec_args + [str(path)], check=True)
    if cover:
        os.remove(jpg)
    os.utime(path, (OLD, OLD))
    return str(path)


def run_job(path, mode, fmt, title=False, clean=False, shrink=False):
    job = A.AudioJob(path, mode, fmt, E.DEFAULT_SETTINGS[f"audio_quality_{fmt}"], title, clean, shrink, lambda *a: None, lambda t: None)
    return job.run()


SOURCES = {
    "flac": (["-c:a", "flac"], False),
    "ogg": (["-c:a", "libopus", "-b:a", "32k"], True),     # nota de voz de WhatsApp: etiquetas en la pista
}


@needs_ffmpeg
@pytest.mark.parametrize("src", SOURCES)
@pytest.mark.parametrize("fmt", A.FORMATS)
def test_convert_keeps_tags_and_original(tmp_path, src, fmt):
    codec, stream_tags = SOURCES[src]
    p = make_audio(tmp_path / f"nota.{src}", codec, [("title", "Tema [www.site.com][user]"), ("artist", "Artista")],
                   stream_tags=stream_tags)
    before = open(p, "rb").read()
    res = run_job(p, "convert", fmt, clean=True)
    assert open(p, "rb").read() == before
    if A.FORMAT_CODECS[fmt] == A.probe_audio(p)["codec"]:                # mismo códec: no crea nada
        assert res["result"] == "same" and os.listdir(tmp_path) == [os.path.basename(p)]
        return
    assert res["result"] == "ok"
    out = res["path"]
    assert os.path.basename(out) == "nota" + A.FORMATS[fmt][0]
    assert int(os.path.getmtime(out)) != OLD                              # copia nueva: fecha de hoy
    info = A.probe_audio(out)
    assert info["tags"]["title"] == "Tema" and info["tags"]["artist"] == "Artista"
    again = run_job(p, "convert", fmt, title=True)["path"]
    assert again != out and os.path.exists(out)                          # nunca sobrescribe la anterior
    assert A.probe_audio(again)["tags"]["title"] == "nota"


@needs_ffmpeg
def test_convert_raw_aac_with_estimated_duration(tmp_path):
    # 20 s de silencio y 20 de ruido: ffprobe estima la duración del AAC suelto por el bitrate y se equivoca
    p = str(tmp_path / "radio.aac")
    subprocess.run([E.FFMPEG, "-v", "error", "-f", "lavfi", "-i", "anoisesrc=d=40",
                    "-af", "volume=0:enable='lt(t,20)'", "-c:a", "aac", "-b:a", "128k", p], check=True)
    assert abs(A.probe_audio(p)["duration"] - 40) > 5
    res = run_job(p, "convert", "mp3")
    assert res["result"] == "ok" and abs(A.probe_audio(res["path"])["duration"] - 40) < 0.5


@needs_ffmpeg
@pytest.mark.parametrize("fmt", A.FORMATS)
def test_covers_survive_and_shrink(tmp_path, fmt):
    src = "mp3" if fmt == "flac" else "flac"                           # FLAC a FLAC no se convierte
    p = make_audio(tmp_path / f"tema.{src}", ["-c:a", "libmp3lame" if src == "mp3" else "flac"], [("title", "T")],
                   cover=True)
    res = run_job(p, "convert", fmt, shrink=True)
    covers = A.probe_audio(res["path"])["covers"]
    if fmt == "opus":
        assert covers == [] and res["cover_dropped"]
    else:
        assert [(w, h) for _, w, h in covers] == [(1000, 750)] and not res["cover_dropped"]


@needs_ffmpeg
def test_compress_replaces_lossless_with_same_date(tmp_path):
    p = make_audio(tmp_path / "disco.wav", ["-c:a", "pcm_s16le"], [("title", "Disco")], duration=6)
    size = os.path.getsize(p)
    res = run_job(p, "compress", "flac")
    out = str(tmp_path / "disco.flac")
    assert res["result"] == "ok" and res["path"] == out and res["nuevo"] < size
    assert not os.path.exists(p) and int(os.path.getmtime(out)) == OLD
    assert sorted(os.listdir(tmp_path)) == ["disco.flac"]
    assert A.probe_audio(out)["codec"] == "flac"


@needs_ffmpeg
def test_compress_flac_in_place_and_skips_lossy(tmp_path):
    p = make_audio(tmp_path / "a.flac", ["-c:a", "flac", "-compression_level", "0"], duration=6)
    res = run_job(p, "compress", "mp3")
    assert res["result"] == "ok" and sorted(os.listdir(tmp_path)) == ["a.mp3"]
    lossy = make_audio(tmp_path / "b.ogg", ["-c:a", "libopus"])
    before = open(lossy, "rb").read()
    assert run_job(lossy, "compress", "mp3")["result"] == "lossy"
    assert open(lossy, "rb").read() == before and not os.path.exists(tmp_path / "b.mp3")


@needs_ffmpeg
def test_compress_never_overwrites_other_file_nor_keeps_bigger(tmp_path):
    p = make_audio(tmp_path / "c.wav", ["-c:a", "pcm_s16le"])
    (tmp_path / "c.mp3").write_bytes(b"otro")
    with pytest.raises(RuntimeError):
        run_job(p, "compress", "mp3")
    assert (tmp_path / "c.mp3").read_bytes() == b"otro" and os.path.exists(p)
    tiny = make_audio(tmp_path / "d.flac", ["-c:a", "flac", "-compression_level", "8"], duration=1)
    before = open(tiny, "rb").read()
    # un FLAC de 1 s ya al máximo no baja de tamaño en FLAC: se deja como está
    assert run_job(tiny, "compress", "flac")["result"] == "bigger"
    assert open(tiny, "rb").read() == before
    assert sorted(os.listdir(tmp_path)) == ["c.mp3", "c.wav", "d.flac"]


@needs_ffmpeg
def test_failure_leaves_original_and_no_temp(tmp_path):
    p = make_audio(tmp_path / "e.wav", ["-c:a", "pcm_s16le"])
    before = open(p, "rb").read()
    job = A.AudioJob(p, "compress", "mp3", "v2", False, False, False, lambda *a: None, lambda t: None)
    job.cancel()                     # Detener antes de empezar: ni siquiera arranca ffmpeg
    with pytest.raises(E.Cancelled):
        job.run()
    assert open(p, "rb").read() == before and os.listdir(tmp_path) == ["e.wav"]
