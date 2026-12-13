"""Prueba de extremo a extremo con un vídeo sintético (necesita ffmpeg con libx265)."""
import json
import subprocess

import pytest

from app import core as E

pytestmark = pytest.mark.skipif(not (E.FFMPEG and E.FFPROBE), reason="ffmpeg no está instalado")


def make_movie(path):
    srt = path.with_suffix(".srt")
    srt.write_text("1\n00:00:00,500 --> 00:00:01,500\nHola\n", encoding="utf-8")
    cmd = [E.FFMPEG, "-v", "error", "-y",
           "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=3",
           "-f", "lavfi", "-i", "sine=f=440:duration=3",
           "-f", "lavfi", "-i", "sine=f=550:duration=3",
           "-f", "lavfi", "-i", "sine=f=660:duration=3",
           "-i", str(srt),
           "-map", "0", "-map", "1", "-map", "2", "-map", "3", "-map", "4",
           "-c:v", "libx264", "-qp", "0", "-c:a", "ac3", "-c:s", "srt",
           "-metadata", "title=www.DESCARGASMIX.com",
           "-metadata:s:a:0", "language=spa", "-metadata:s:a:0", "title=Español Latino [www.newpct1.com]",
           "-disposition:a:0", "default",
           "-metadata:s:a:1", "language=spa", "-metadata:s:a:1", "title=AC3 Castellano [www.newpct.com][toni32]",
           "-disposition:a:1", "0",
           "-metadata:s:a:2", "language=eng", "-metadata:s:a:2", "title=[www.newpct1.com]",
           "-disposition:a:2", "0",
           "-metadata:s:s:0", "language=spa", "-metadata:s:s:0", "title=Forzados [www.newpct1.com]",
           str(path)]
    subprocess.run(cmd, check=True)
    srt.unlink()


def streams(path):
    out = subprocess.run([E.FFPROBE, "-v", "error", "-show_entries",
                          "format_tags=title:stream=codec_type,codec_name,pix_fmt:stream_tags=title,language"
                          ":stream_disposition=default", "-of", "json", str(path)],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return json.loads(out)


def test_compress_cleans_and_sets_castellano(tmp_path):
    movie = tmp_path / "Película de prueba.mkv"
    make_movie(movie)
    before = movie.stat().st_size
    settings = dict(E.DEFAULT_SETTINGS, encoder="cpu")
    c = E.Compressor(str(movie), settings, ["cpu"], E.probe(str(movie)), lambda *a: None, lambda t: None)
    res = c.run()

    assert res["result"] == "ok"
    assert res["nuevo"] < before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["Película de prueba.mkv"]  # sin temporales

    d = streams(movie)
    assert d["format"]["tags"]["title"] == "Película de prueba"
    v = [s for s in d["streams"] if s["codec_type"] == "video"][0]
    assert v["codec_name"] == "hevc" and v["pix_fmt"] == "yuv420p10le"
    a = [s for s in d["streams"] if s["codec_type"] == "audio"]
    assert len(a) == 3                                     # no se borra ninguna pista
    assert [s["disposition"]["default"] for s in a] == [0, 1, 0]
    assert a[0]["tags"]["title"] == "Español Latino"
    assert a[1]["tags"]["title"] == "AC3 Castellano"
    assert "title" not in a[2].get("tags", {})
    sub = [s for s in d["streams"] if s["codec_type"] == "subtitle"][0]
    assert sub["tags"]["title"] == "Forzados"

    assert E.probe(str(movie))["comment"] == E.MARKER


@pytest.mark.skipif(not E.MKVPROPEDIT, reason="mkvpropedit no está instalado")
def test_fix_in_place_without_compressing(tmp_path):
    movie = tmp_path / "Otra peli.mkv"
    make_movie(movie)
    size = movie.stat().st_size
    plan = E.tag_plan(str(movie), "Otra peli")
    ok, _ = E.apply_plan_mkv(str(movie), plan)
    assert ok
    d = streams(movie)
    assert d["format"]["tags"]["title"] == "Otra peli"
    a = [s for s in d["streams"] if s["codec_type"] == "audio"]
    assert [s["disposition"]["default"] for s in a] == [0, 1, 0]
    assert abs(movie.stat().st_size - size) < 64 * 1024     # solo cambian etiquetas, no el vídeo


def test_remux_removes_and_reorders_without_compressing(tmp_path):
    movie = tmp_path / "Serie 1x01.mp4"
    make_movie(tmp_path / "base.mkv")
    subprocess.run([E.FFMPEG, "-v", "error", "-i", str(tmp_path / "base.mkv"), "-map", "0", "-c", "copy",
                    "-c:s", "mov_text", str(movie)], check=True)
    (tmp_path / "base.mkv").unlink()
    video_before = [s for s in streams(movie)["streams"] if s["codec_type"] == "video"][0]["codec_name"]
    settings = dict(E.DEFAULT_SETTINGS, compress=False, tracks={"a": [1, 2], "s": []})
    res = E.Compressor(str(movie), settings, ["cpu"], E.probe(str(movie)), lambda *a: None, lambda t: None).run()

    assert res["result"] == "remux"
    out = tmp_path / "Serie 1x01.mkv"
    assert sorted(p.name for p in tmp_path.iterdir()) == [out.name]      # convertido a MKV, sin temporales
    d = streams(out)
    assert [s for s in d["streams"] if s["codec_type"] == "video"][0]["codec_name"] == video_before
    a = [s for s in d["streams"] if s["codec_type"] == "audio"]
    assert [s["tags"]["language"] for s in a] == ["spa", "eng"]            # MP4 no guarda títulos de pista
    assert [s["disposition"]["default"] for s in a] == [1, 0]
    assert not [s for s in d["streams"] if s["codec_type"] == "subtitle"]
    assert E.probe(str(out))["comment"] != E.MARKER                     # no cuenta como comprimida


@pytest.mark.skipif(not E.MKVPROPEDIT, reason="mkvpropedit no está instalado")
def test_tags_only_on_mkv_is_in_place(tmp_path):
    movie = tmp_path / "Peli.mkv"
    make_movie(movie)
    settings = dict(E.DEFAULT_SETTINGS, compress=False)
    res = E.Compressor(str(movie), settings, ["cpu"], E.probe(str(movie)), lambda *a: None, lambda t: None).run()
    assert res["result"] == "etiquetas"
    a = [s for s in streams(movie)["streams"] if s["codec_type"] == "audio"]
    assert [s["disposition"]["default"] for s in a] == [0, 1, 0]
