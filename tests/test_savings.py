"""Contador de espacio ahorrado: se siembra con el historial y solo suma lo que reduce el original."""
import json

import pytest

from app.core import store


@pytest.fixture(autouse=True)
def own_file(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "SAVINGS_FILE", str(tmp_path / "ahorro.json"))


HISTORY = {
    "a": {"original": 1000, "nuevo": 400, "resultado": "ok"},
    "a-antes": {"original": 1000, "nuevo": 400, "resultado": "ok", "alias": True},   # misma peli con la ruta vieja
    "b": {"original": 500, "nuevo": 500, "resultado": "sin_ganancia"},
    "c": {"ruta": "x", "origen": "script antiguo"},                                    # sin tamaños
}


def test_history_saved_counts_only_compressed_videos_once():
    assert store.history_saved(HISTORY) == 600


def test_first_start_takes_the_videos_from_history_and_persists():
    s = store.Savings(HISTORY)
    assert s.bytes == {"videos": 600, "images": 0, "audio": 0}
    assert json.load(open(store.SAVINGS_FILE)) == s.bytes


def test_adds_only_savings_and_survives_history_changes():
    s = store.Savings(HISTORY)
    s.add("images", 300, 100)
    s.add("audio", 100, 150)          # más grande: no cuenta
    again = store.Savings({})         # ya existe el archivo: no se vuelve a sembrar ni baja
    assert again.bytes == {"videos": 600, "images": 200, "audio": 0}
    assert again.total() == 800
