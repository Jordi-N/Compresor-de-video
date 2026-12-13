"""Pistas de audio y subtítulos: publicidad en los nombres, español castellano o latino, cuáles se quedan."""
import json
import os
import re
from app.i18n import tr
from .system import FFPROBE, MKVPROPEDIT, run


# ---------------------------------------------------------------- títulos y audio
_WEB = r"(?:https?://[^\s\]\)]+|www\.[\w.-]+|\b[\w-]{3,}\.(?:com|net|org|info|biz|xyz|club|site|top)\b)"
_WEB_RE = re.compile(_WEB, re.I)
# grupo [..] o (..) con una web dentro, junto con los [..] pegados (p. ej. "[www.newpct.com][toni32]")
_BRACKET_CHAIN = re.compile(r"(?:\s*\[[^\[\]]*\])*\s*[\[(][^\[\]()]*" + _WEB + r"[^\[\]()]*[\])](?:\s*\[[^\[\]]*\]|\w*\])*", re.I)
_JUNK = re.compile(r"\b(?:toni32|by|por)\b", re.I)


def clean_name(name):
    """Quita publicidad tipo '[www.newpct1.com][toni32]' de un nombre. Devuelve el nombre limpio."""
    if not name or not _WEB_RE.search(name):
        return name
    out = _BRACKET_CHAIN.sub(" ", name)
    out = _WEB_RE.sub(" ", out)
    out = re.sub(r"\[\s*\]|\(\s*\)", " ", out)
    out = re.sub(r"\s{2,}", " ", out).strip(" -_|·.,!:[]")
    if not re.sub(r"\W", "", _JUNK.sub("", out)):
        return ""
    return out


SPA_LANGS = {"spa", "es", "esp", "spanish", "es-es", "cas", "castellano"}
LAT_LANGS = {"lat", "es-419", "es-mx", "es-la", "es-us"}


def castellano_score(lang, name):
    lang, name = (lang or "").lower(), (name or "").lower()
    if re.search(r"castell|castil|españa|espana|spain|\bes-es\b", name):
        return 2 if re.search(r"latin", name) else 3
    if lang in LAT_LANGS or re.search(r"latin|latam|\blat\b|m[eé]xic|neutro|am[eé]rica", name):
        return 0
    if lang in SPA_LANGS:
        return 2
    if re.search(r"español|espanol|spanish", name):
        return 1
    return 0


def spanish_variant(lang, name):
    """'castellano', 'latino', 'español' (no se sabe cuál) o '' si la pista no es en español."""
    score = castellano_score(lang, name)
    if score == 3:
        return "castellano"
    if score:
        return "español"
    lang, name = (lang or "").lower(), (name or "").lower()
    spanish = lang in SPA_LANGS or re.search(r"español|espanol|spanish|latino", name)
    if lang in LAT_LANGS or (spanish and re.search(r"latin|latam|\blat\b|m[eé]xic|neutro", name)):
        return "latino"
    return ""


KEEP_FILTERS = {
    "all": lambda v: True,
    "spanish": lambda v: v != "",
    "castellano": lambda v: v in ("castellano", "español"),   # «español» puede ser castellano: no se arriesga
    "none": lambda v: False,
}


def probe_streams(path):
    ok, out = run([FFPROBE, "-v", "error", "-show_entries",
                   "stream=index,codec_type,codec_name,channels:stream_tags=title,language"
                   ":stream_disposition=default,attached_pic",
                   "-of", "json", path], capture=True)
    try:
        d = json.loads(out or "{}")
    except json.JSONDecodeError:
        return []
    res, ff_cnt, mkv_cnt = [], {}, {}
    letter = {"video": "v", "audio": "a", "subtitle": "s"}
    for st in d.get("streams", []):
        t = letter.get(st.get("codec_type"))
        if not t:
            continue
        disp = st.get("disposition") or {}
        tags = {k.lower(): v for k, v in (st.get("tags") or {}).items()}
        ff_i = ff_cnt.get(t, 0)
        ff_cnt[t] = ff_i + 1
        mkv_i = None
        if not disp.get("attached_pic"):
            mkv_i = mkv_cnt.get(t, 0) + 1
            mkv_cnt[t] = mkv_i
        res.append({"t": t, "ff": ff_i, "mkv": mkv_i, "lang": tags.get("language", ""),
                    "name": tags.get("title", ""), "default": bool(disp.get("default")),
                    "codec": st.get("codec_name", ""), "channels": st.get("channels"),
                    "variant": spanish_variant(tags.get("language", ""), tags.get("title", ""))})
    return res


def build_plan(streams, title=None, clean=True, default_es=True, audio_keep="all", subs_keep="all", order=None):
    """Qué pistas salen, en qué orden y qué cambia en cada una.

    order = {"a": [...], "s": [...]} con los índices por tipo elegidos a mano: manda sobre los filtros
    y la primera pista de audio pasa a ser la predeterminada. Nunca se deja un vídeo sin audio.
    """
    by_type = {t: [s for s in streams if s["t"] == t] for t in "vas"}
    if order is not None:
        ff = {t: {s["ff"]: s for s in by_type[t]} for t in "as"}
        pick = {t: [ff[t][i] for i in order.get(t, []) if i in ff[t]] for t in "as"}
    else:
        pick = {"a": [s for s in by_type["a"] if KEEP_FILTERS[audio_keep](s["variant"])],
                "s": [s for s in by_type["s"] if KEEP_FILTERS[subs_keep](s["variant"])]}
    if not pick["a"]:
        pick["a"] = by_type["a"]
    out = by_type["v"] + pick["a"] + pick["s"]
    changes = {id(s): {} for s in out}
    if clean:
        for s in out:
            new = clean_name(s["name"])
            if new != s["name"]:
                changes[id(s)]["name"] = new

    audios, es = pick["a"], None
    if order is not None and audios:
        want_default = audios[0]
    elif default_es and audios:
        best = max(audios, key=lambda a: castellano_score(a["lang"], a["name"]))
        es = best if castellano_score(best["lang"], best["name"]) > 0 else None
        want_default = es
    else:
        want_default = None
    if want_default is None and audios and not any(a["default"] for a in audios):
        want_default = audios[0]          # se quitó la que era predeterminada
    if want_default is not None:
        for a in audios:
            want = a is want_default
            if a["default"] != want or len(audios) == 1:
                changes[id(a)]["default"] = want

    layout = any([s["ff"] for s in pick[t]] != [s["ff"] for s in by_type[t]] for t in "as")
    return {"title": title, "streams": [(s, changes[id(s)]) for s in out], "es": es, "layout": layout,
            "removed": {t: len(by_type[t]) - len(pick[t]) for t in "as"},
            "count": {t: len(by_type[t]) if t == "v" else len(pick[t]) for t in "vas"}}


def track_signature(streams):
    """Huella de las pistas para saber si varios capítulos comparten la misma elección."""
    return tuple((s["t"], s["ff"], s["lang"], s["variant"], s["codec"]) for s in streams if s["t"] in "as")


def tag_plan(path, title=None, clean=True, default_es=True, audio_keep="all", subs_keep="all", order=None):
    return build_plan(probe_streams(path), title, clean, default_es, audio_keep, subs_keep, order)


def plan_ffmpeg_args(plan):
    """-map de las pistas elegidas en su orden, y nombres/predeterminada con el índice de salida."""
    args = ["-map", "0:v?"]
    pos = {"v": 0, "a": 0, "s": 0}
    meta = []
    for st, ch in plan["streams"]:
        t = st["t"]
        if t != "v":
            args += ["-map", f"0:{t}:{st['ff']}"]
        sel = f"{t}:{pos[t]}"
        pos[t] += 1
        if "name" in ch:
            meta += [f"-metadata:s:{sel}", f"title={ch['name']}"]
        if "default" in ch:
            meta += [f"-disposition:{sel}", "+default" if ch["default"] else "-default"]
    return args + ["-map", "0:t?"] + meta


def plan_describe(plan):
    bits = []
    if any("name" in ch for _, ch in plan["streams"]):
        bits.append(tr("nombres limpiados"))
    if plan["es"]:
        bits.append(tr("audio castellano predeterminado"))
    removed = plan["removed"]["a"] + plan["removed"]["s"]
    if removed:
        bits.append(tr("1 pista quitada") if removed == 1 else tr("{n} pistas quitadas", n=removed))
    elif plan["layout"]:
        bits.append(tr("pistas reordenadas"))
    return ", ".join(bits)


def apply_plan_mkv(path, plan):
    """Aplica el plan a un MKV en el sitio con mkvpropedit (instantáneo, sin recomprimir)."""
    if not MKVPROPEDIT or not path.lower().endswith(".mkv"):
        return False, tr("solo MKV")
    if plan["layout"]:
        return False, tr("quitar o reordenar pistas necesita rehacer el archivo")
    cmd = [MKVPROPEDIT, path]
    if plan.get("title"):
        cmd += ["--edit", "info", "--set", f"title={plan['title']}"]
    for st, ch in plan["streams"]:
        if st["mkv"] is None or not ch:
            continue
        sel = ["--edit", f"track:{st['t']}{st['mkv']}"]
        ops = []
        if "name" in ch:
            ops += ["--set", f"name={ch['name']}"] if ch["name"] else ["--delete", "name"]
        if "default" in ch:
            ops += ["--set", f"flag-default={1 if ch['default'] else 0}"]
        if ops:
            cmd += sel + ops
    if len(cmd) == 2:
        return True, tr("nada que cambiar")
    st = os.stat(path)
    ok, out = run(cmd, capture=True)
    try:
        os.utime(path, (st.st_atime, st.st_mtime))
    except OSError:
        pass
    return ok, (out or "").strip().splitlines()[-1] if out else ""
