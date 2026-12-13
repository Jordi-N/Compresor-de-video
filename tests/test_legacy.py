import os

from app.core.store import legacy_done

ROOT = os.path.abspath(os.sep)


def test_tree_format():
    folder = os.path.join(ROOT, "Peliculas")
    data = {"multimedia": [{"folder": folder, "summary": {}, "files": {"mkv": [
        {"nombre": "a.mkv", "revisado": True, "errores": None},
        {"nombre": "b.mkv", "revisado": True, "errores": "falló"},
        {"nombre": "c.mkv", "revisado": False, "errores": None}]}}]}
    assert legacy_done(data) == [os.path.join(folder, "a.mkv")]


def test_flat_format_of_comprimir_json():
    done = os.path.join(ROOT, "Peliculas", "a.mkv")
    data = {done: {"revisado": True, "errores": None},
            os.path.join(ROOT, "Peliculas", "b.mkv"): {"revisado": True, "errores": "se mantiene el original"},
            "relativa.mkv": {"revisado": True, "errores": None}}
    assert legacy_done(data) == [done]


def test_garbage():
    assert legacy_done([]) == [] and legacy_done({"multimedia": [None, {"folder": ""}]}) == []
