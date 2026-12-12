"""Pruebas de la limpieza de títulos/pistas y de la elección del audio en castellano."""
import pytest

import engine as E


@pytest.mark.parametrize("raw, clean", [
    ("300 [www.newpct.com][toni32]", "300"),
    ("AC3 5.1 Castellano [www.newpct.com][toni32]", "AC3 5.1 Castellano"),
    ("[www.newpct1.com]", ""),
    ("www.DESCARGASMIX.com", ""),
    ("By www.Descargaya.es !!", ""),
    ("Capitana Marvel [descargas2020.org]", "Capitana Marvel"),
    ("X-Men 2 4K UHDrip2160.www.descargas2020.com", "X-Men 2 4K UHDrip2160"),
    ("Episodio 3 La Venganza de los Sith [www.newpct.com]toni32]", "Episodio 3 La Venganza de los Sith"),
    ("Castellano (forzados) [www.newpct.com]", "Castellano (forzados)"),
    ("Fiebre Del Sabado Noche 1080p www.todohdtv.com", "Fiebre Del Sabado Noche 1080p"),
    ("http://www.dbzhdlatino.blogspot.com", ""),
])
def test_clean_name(raw, clean):
    assert E.clean_name(raw) == clean


@pytest.mark.parametrize("name", ["sub.forz.es", "Español Latino", "Matrix (1999)", "[Japonés] v1", "AC3 5.1", ""])
def test_clean_name_leaves_normal_names(name):
    assert E.clean_name(name) == name


def best(audios):
    sc = [E.castellano_score(l, n) for l, n in audios]
    i = max(range(len(sc)), key=lambda k: sc[k])
    return i if sc[i] > 0 else None


@pytest.mark.parametrize("audios, expected", [
    ([("lat", "Español Latino"), ("jpn", "Japones"), ("spa", "Español de España")], 2),
    ([("spa", "Audio Español Latino"), ("spa", "Audio Castellano")], 1),
    ([("spa", "Latino/Japones"), ("spa", "Latino/Castellano"), ("spa", "Castelllano")], 2),
    ([("cat", "Català"), ("spa", "Castellà"), ("jpn", "Japonès")], 1),
    ([("eng", "Stereo"), ("spa", "")], 1),
    ([("spa", "[Latino]"), ("jpn", "[Japonés] v1")], None),
    ([("", "Surround"), ("", "Surround")], None),
    ([("eng", ""), ("eng", "")], None),
])
def test_castellano_choice(audios, expected):
    assert best(audios) == expected
