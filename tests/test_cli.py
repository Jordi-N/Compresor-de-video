"""Línea de comandos con archivos sintéticos; historial y ajustes en una carpeta temporal."""
import pytest

from app import cli
from app import core as E
from app.core import store
from test_engine import make_movie, streams
from test_media import photo

pytestmark = pytest.mark.skipif(not (E.FFMPEG and E.FFPROBE), reason="ffmpeg no está instalado")


@pytest.fixture(autouse=True)
def own_data(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "HISTORY_FILE", str(tmp_path / "historial.json"))
    monkeypatch.setattr(store, "SAVINGS_FILE", str(tmp_path / "ahorro.json"))
    monkeypatch.setattr(E, "SETTINGS_FILE", str(tmp_path / "ajustes.json"))


def test_videos_without_compressing_keeps_only_castellano(tmp_path):
    lib = tmp_path / "lib"
    lib.mkdir()
    make_movie(lib / "Peli.mkv")
    assert cli.main(["videos", str(lib), "--no-compress", "--audio", "castellano", "--subs", "none"]) == 0
    d = streams(lib / "Peli.mkv")
    assert [s["tags"]["title"] for s in d["streams"] if s["codec_type"] == "audio"] == ["AC3 Castellano"]
    assert not [s for s in d["streams"] if s["codec_type"] == "subtitle"]


def test_images_web(tmp_path):
    photo(tmp_path / "a.jpg")
    assert cli.main(["images", str(tmp_path / "a.jpg"), "--web", "0.2"]) == 0
    assert (tmp_path / "a_web.jpg").stat().st_size <= 0.2 * E.MB


def test_missing_path():
    assert cli.main(["images", "no-existe-esta-ruta"]) == 1
