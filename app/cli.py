"""Línea de comandos: el mismo motor que la ventana, para scripts o un NAS. Usa los ajustes guardados en la app."""
import argparse
import os
import sys

from app import core as E
from app.i18n import tr

EXAMPLES = tr("""ejemplos:
  %(prog)s videos "D:\\Películas" -r
  %(prog)s videos "D:\\Series\\Loki" -r --no-compress --audio spanish --subs none
  %(prog)s videos "C:\\Vídeos\\clip.mp4" --web 25
  %(prog)s images "C:\\Fotos" -r --max-res 1080p
  %(prog)s images "C:\\Fotos\\avatar.png" --web 2
  %(prog)s join "C:\\Vídeos\\viaje" --output "C:\\Vídeos\\viaje.mp4"
""")


def parser():
    p = argparse.ArgumentParser(prog="gestor-multimedia", description=tr("Comprime vídeos e imágenes sin perder calidad visible."),
                                epilog=EXAMPLES, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    v = sub.add_parser("videos", help=tr("Comprimir vídeos, convertir a MKV, limpiar títulos y pistas."))
    v.add_argument("path", help=tr("Vídeo o carpeta."))
    v.add_argument("-r", "--recursive", action="store_true", help=tr("Incluir subcarpetas."))
    v.add_argument("--no-compress", action="store_true", help=tr("No recomprimir: solo MKV, título y pistas."))
    v.add_argument("--keep-extension", action="store_true", help=tr("No convertir AVI/MP4/… a MKV."))
    v.add_argument("--no-title", action="store_true", help=tr("No poner el nombre del archivo como título."))
    v.add_argument("--no-clean", action="store_true", help=tr("No quitar publicidad de los nombres de pista."))
    v.add_argument("--no-castellano", action="store_true", help=tr("No marcar el castellano como audio predeterminado."))
    v.add_argument("--audio", choices=["all", "spanish", "castellano"], help=tr("Audios que se quedan: all, spanish, castellano."))
    v.add_argument("--subs", choices=["all", "spanish", "none"], help=tr("Subtítulos que se quedan."))
    v.add_argument("--encoder", choices=["auto", "nvenc", "qsv", "vaapi", "cpu"])
    v.add_argument("--quality", type=int, help=tr("Calidad (CQ): más bajo = más calidad y más peso. Recomendado 26."))
    v.add_argument("--force", action="store_true", help=tr("Comprimir también los que ya están en el historial."))
    v.add_argument("--web", type=float, metavar="MB", help=tr("Crear copias «_web.mp4» de MB megas como máximo."))

    i = sub.add_parser("images", help=tr("Comprimir imágenes o crear copias para web."))
    i.add_argument("path", help=tr("Imagen o carpeta."))
    i.add_argument("-r", "--recursive", action="store_true", help=tr("Incluir subcarpetas."))
    i.add_argument("--max-res", choices=list(E.RESOLUTIONS), help=tr("Resolución máxima (por defecto la de Ajustes)."))
    i.add_argument("--quality", type=int, help=tr("Calidad de JPEG (por defecto la de Ajustes)."))
    i.add_argument("--web", type=float, metavar="MB", help=tr("Crear copias «_web» de MB megas como máximo."))

    j = sub.add_parser("join", help=tr("Unir los vídeos de una carpeta, por orden de nombre, en un MP4."))
    j.add_argument("path", help=tr("Carpeta con los vídeos."))
    j.add_argument("--output", help=tr("Vídeo resultante (por defecto <carpeta>.mp4 junto a la carpeta)."))
    return p


def files_of(path, recursive, exts):
    if os.path.isfile(path):
        return [path] if os.path.splitext(path)[1].lower() in exts else []
    return E.collect_media(path, recursive, exts)


def progress(pct, eta):
    print(f"\r  {pct:5.1f} %" + ("  " + tr("quedan {time}", time=E.human_time(eta)) + "   " if eta else "   "), end="", flush=True)


def status(text):
    print(f"\r  {text}", " " * 20, flush=True)


def run_job(job):
    try:
        res = job.run()
    except E.Cancelled:
        raise
    except Exception as ex:
        print("\n  " + tr("Error: {error}", error=ex))
        return None
    print()
    return res


def cmd_videos(a, s):
    if a.no_compress:
        s["compress"] = False
    s["keep_extension"] |= a.keep_extension
    s["update_title"] &= not a.no_title
    s["clean_names"] &= not a.no_clean
    s["default_castellano"] &= not a.no_castellano
    for key, val in (("audio_keep", a.audio), ("subs_keep", a.subs), ("encoder", a.encoder)):
        if val:
            s[key] = val
    if a.quality:
        s["gpu_cq"], s["cpu_crf"] = a.quality, a.quality - 4
    files = files_of(a.path, a.recursive, E.VIDEO_EXTENSIONS)
    history = E.History()
    if s["compress"] and not a.web and not a.force:
        files = [f for f in files if not history.has(f) and E.probe(f)["comment"] != E.MARKER]
    if not files:
        print(tr("No hay vídeos pendientes."))
        return 0
    chain = E.detect_encoders(s["encoder"], s["codec"]) if s["compress"] and not a.web else []
    savings = E.Savings(history.items)
    errors = 0
    for n, f in enumerate(files, 1):
        print(f"[{n}/{len(files)}] {os.path.basename(f)} ({E.human_size(os.path.getsize(f))})")
        if a.web:
            res = run_job(E.WebVideo(f, int(a.web * E.MB), progress, status))
        else:
            res = run_job(E.Compressor(f, s, chain, E.probe(f), progress, status))
        if res is None:
            errors += 1
            continue
        if res["result"] == "ok":
            savings.add("videos", res["original"], res["nuevo"])
        if res["result"] in ("ok", "sin_ganancia"):
            history.add(res["path"], original=res["original"], nuevo=res["nuevo"], encoder=res["encoder"],
                        resultado=res["result"], antes=os.path.basename(f), etiquetas=res.get("tags", ""))
        gain = f" (−{(1 - res['nuevo'] / res['original']) * 100:.0f}%)" if res["nuevo"] < res["original"] else ""
        print(f"  {res['result']}: {E.human_size(res['nuevo'])}{gain} {res.get('tags', '')}".rstrip())
    return 1 if errors else 0


def cmd_images(a, s):
    files = files_of(a.path, a.recursive, E.IMAGE_EXTENSIONS)
    savings = E.Savings(E.History().items)
    errors = saved = 0
    for f in files:
        try:
            res = E.compress_image(f, a.max_res or s["image_max_res"], a.web, a.quality or s["image_quality"],
                                   s["image_min_gain"])
        except Exception as ex:
            print(tr("{name}: error: {error}", name=os.path.basename(f), error=ex))
            errors += 1
            continue
        if res["result"] == "ok":
            saved += res["original"] - res["nuevo"]
            savings.add("images", res["original"], res["nuevo"])
        print(f"{os.path.basename(f)}: {res['result']} {E.human_size(res['original'])} -> {E.human_size(res['nuevo'])}")
    print(tr("{n} imágenes, {size} ahorrados.", n=len(files), size=E.human_size(saved)))
    return 1 if errors else 0


def cmd_join(a, s):
    folder = os.path.abspath(a.path)
    files = E.collect_media(folder, False)
    out = a.output or folder + ".mp4"
    if len(files) < 2:
        print(tr("Hacen falta al menos dos vídeos en {folder}.", folder=folder))
        return 1
    chain = E.detect_encoders(s["encoder"], s["codec"])
    res = run_job(E.Joiner(files, out, chain, s, progress, status))
    if res:
        print(tr("Unido en {path} ({size}).", path=res["path"], size=E.human_size(res["nuevo"])))
    return 0 if res else 1


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")   # tildes bien también en consolas cp1252
    a = parser().parse_args(argv)
    if not E.FFMPEG or not E.FFPROBE:
        print(tr("No encuentro ffmpeg/ffprobe."))
        return 1
    if not os.path.exists(a.path):
        print(tr("No existe: {path}", path=a.path))
        return 1
    s = {**E.DEFAULT_SETTINGS, **E.load_json(E.SETTINGS_FILE, {})}
    try:
        return {"videos": cmd_videos, "images": cmd_images, "join": cmd_join}[a.command](a, s)
    except KeyboardInterrupt:
        print("\n" + tr("Detenido. El archivo a medias se ha borrado y el original sigue intacto."))
        return 130


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
