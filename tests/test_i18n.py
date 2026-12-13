"""Cada texto traducible tiene su inglés, con los mismos {huecos}, y cada tr() pasa justo esos huecos."""
import ast
import pathlib
import string

from app.i18n import tr
from app.locale_en import EN

APP = pathlib.Path(__file__).resolve().parent.parent / "app"


def fields(text):
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def tr_calls():
    for path in APP.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "tr":
                yield f"{path.name}:{node.lineno}", node


def test_every_tr_call_is_a_literal_with_matching_placeholders():
    for where, node in tr_calls():
        arg = node.args[0]
        assert isinstance(arg, ast.Constant) and isinstance(arg.value, str), f"{where}: tr() sin texto literal"
        assert {k.arg for k in node.keywords} == fields(arg.value), where


def test_every_text_has_english_with_same_placeholders():
    used = {node.args[0].value for _, node in tr_calls()}
    missing = sorted(used - EN.keys())
    assert not missing, missing
    assert sorted(EN.keys() - used) == []          # nada sobrante en el catálogo
    for es, en in EN.items():
        assert fields(es) == fields(en), es


def test_tr_formats_in_both_languages(monkeypatch):
    import app.i18n as i18n
    monkeypatch.setattr(i18n, "LANG", "en")
    assert tr("Pistas de «{name}»", name="Loki") == "Tracks of “Loki”"
    monkeypatch.setattr(i18n, "LANG", "es")
    assert tr("Pistas de «{name}»", name="Loki") == "Pistas de «Loki»"
