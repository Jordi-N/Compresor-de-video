"""Pruebas de la limpieza de títulos/pistas y de la elección del audio en castellano."""
import pytest

from app import core as E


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


@pytest.mark.parametrize("lang, name, variant", [
    ("spa", "Castellano AC3", "castellano"),
    ("spa", "", "español"),                 # puede ser latino mal etiquetado: no se da por castellano
    ("spa", "Latino/Castellano", "español"),
    ("lat", "", "latino"),
    ("spa", "Español Latino", "latino"),
    ("spa", "[Latino]", "latino"),
    ("es-419", "Spanish", "latino"),
    ("eng", "English", ""),
    ("jpn", "[Japonés] v1", ""),
    ("", "Surround", ""),
])
def test_spanish_variant(lang, name, variant):
    assert E.spanish_variant(lang, name) == variant


def streams():
    def st(t, ff, lang="", name="", default=False):
        return {"t": t, "ff": ff, "mkv": ff + 1, "lang": lang, "name": name, "default": default,
                "variant": E.spanish_variant(lang, name)}
    return [st("v", 0),
            st("a", 0, "spa", "Español Latino", True), st("a", 1, "spa", "Castellano [www.newpct.com]"),
            st("a", 2, "eng", "English"),
            st("s", 0, "spa", "Forzados"), st("s", 1, "eng", "English"), st("s", 2, "lat", "Latino")]


def kept(plan, t):
    return [(s["ff"], ch.get("default")) for s, ch in plan["streams"] if s["t"] == t]


def test_plan_keeps_everything_by_default():
    plan = E.build_plan(streams())
    assert not plan["layout"]
    assert kept(plan, "a") == [(0, False), (1, True), (2, None)]
    assert [s["ff"] for s, _ in plan["streams"] if s["t"] == "s"] == [0, 1, 2]


def test_plan_filters_spanish_and_castellano():
    plan = E.build_plan(streams(), audio_keep="castellano", subs_keep="spanish")
    assert plan["layout"] and plan["removed"] == {"a": 2, "s": 1}
    assert kept(plan, "a") == [(1, True)]
    assert [s["ff"] for s, _ in plan["streams"] if s["t"] == "s"] == [0, 2]


def test_plan_never_leaves_video_without_audio():
    plan = E.build_plan([s for s in streams() if s["ff"] == 2 or s["t"] != "a"], audio_keep="spanish")
    assert [s["ff"] for s, _ in plan["streams"] if s["t"] == "a"] == [2]
    assert E.build_plan(streams(), order={"a": [], "s": []})["count"]["a"] == 3


def test_plan_manual_order_makes_first_audio_default():
    plan = E.build_plan(streams(), order={"a": [2, 0], "s": [1]})
    assert kept(plan, "a") == [(2, True), (0, False)]
    assert plan["removed"] == {"a": 1, "s": 2}
    args = E.plan_ffmpeg_args(plan)
    assert args[:8] == ["-map", "0:v?", "-map", "0:a:2", "-map", "0:a:0", "-map", "0:s:1"]
    assert "-disposition:a:0" in args and args[args.index("-disposition:a:0") + 1] == "+default"


def test_plan_sets_a_default_when_the_default_was_removed():
    plan = E.build_plan(streams(), default_es=False, audio_keep="castellano")
    assert kept(plan, "a") == [(1, True)]
