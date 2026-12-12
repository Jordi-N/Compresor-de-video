"""Descarga las herramientas externas a ./herramientas (versiones fijas, con comprobación SHA-256).

Uso:  python scripts/get_tools.py            # las de tu sistema (Windows o Linux)
      python scripts/get_tools.py --no-ffmpeg

Windows: ffmpeg/ffprobe (build "essentials" de Gyan), dovi_tool y MKVToolNix portable (mkvmerge, mkvpropedit).
Linux:   dovi_tool. ffmpeg y MKVToolNix se instalan con el gestor de paquetes (ver README).
"""
import hashlib
import io
import os
import sys
import tarfile
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(ROOT, "herramientas")

TOOLS = {
    "win32": [
        {"name": "dovi_tool",
         "url": "https://github.com/quietvoid/dovi_tool/releases/download/2.3.4/dovi_tool-2.3.4-x86_64-pc-windows-msvc.zip",
         "sha256": "0d9733d311dfe49f9dca0c350f7e6d978182673d333c6f07f7365daf9e6c81eb",
         "files": {"dovi_tool.exe": "dovi_tool.exe"}},
        {"name": "mkvtoolnix",
         "url": "https://mkvtoolnix.download/windows/releases/99.0/mkvtoolnix-64-bit-99.0.zip",
         "sha256": "9929554403e1ed920baa708a0f77967816f5f1c02de0b44ae320d6f8c367e876",
         "files": {"mkvtoolnix/mkvmerge.exe": "mkvtoolnix/mkvmerge.exe",
                   "mkvtoolnix/mkvpropedit.exe": "mkvtoolnix/mkvpropedit.exe",
                   "mkvtoolnix/doc/COPYING.txt": "mkvtoolnix/COPYING.txt"}},
        {"name": "ffmpeg",
         "url": "https://github.com/GyanD/codexffmpeg/releases/download/7.1.1/ffmpeg-7.1.1-essentials_build.zip",
         "sha256": "04861d3339c5ebe38b56c19a15cf2c0cc97f5de4fa8910e4d47e5e6404e4a2d4",
         "files": {"bin/ffmpeg.exe": "ffmpeg/ffmpeg.exe",
                   "bin/ffprobe.exe": "ffmpeg/ffprobe.exe",
                   "ffmpeg-7.1.1-essentials_build/LICENSE": "ffmpeg/LICENSE"}},
    ],
    "linux": [
        {"name": "dovi_tool",
         "url": "https://github.com/quietvoid/dovi_tool/releases/download/2.3.4/dovi_tool-2.3.4-x86_64-unknown-linux-musl.tar.gz",
         "sha256": "1844258e13c26607b32224bf1fa82b595d3b35949f5467405fda560daad32b3f",
         "files": {"dovi_tool": "dovi_tool"}},
    ],
}


def fetch(url):
    print(f"  descargando {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "compresor-peliculas"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def _match(name, src):
    return name == src or name.endswith("/" + src)


def extract(data, url, wanted):
    """Devuelve {destino: bytes} buscando cada archivo por el final de su ruta dentro del paquete."""
    found = {}
    if url.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = z.namelist()
            for src, dst in wanted.items():
                m = next((n for n in names if _match(n, src)), None)
                if m:
                    found[dst] = z.read(m)
    else:
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            members = [m for m in t.getmembers() if m.isfile()]
            for src, dst in wanted.items():
                m = next((m for m in members if _match(m.name, src)), None)
                if m:
                    found[dst] = t.extractfile(m).read()
    missing = set(wanted.values()) - set(found)
    if missing:
        raise SystemExit(f"No se encontró {', '.join(sorted(missing))} en {url}")
    return found


def main():
    plat = "win32" if sys.platform == "win32" else "linux" if sys.platform.startswith("linux") else None
    if not plat:
        raise SystemExit("Solo Windows y Linux.")
    skip = {a[5:] for a in sys.argv[1:] if a.startswith("--no-")}
    for tool in TOOLS[plat]:
        if tool["name"] in skip:
            continue
        print(tool["name"])
        data = fetch(tool["url"])
        digest = hashlib.sha256(data).hexdigest()
        if digest != tool["sha256"]:
            raise SystemExit(f"SHA-256 incorrecto para {tool['url']}\n  esperado {tool['sha256']}\n  obtenido {digest}")
        for dst, content in extract(data, tool["url"], tool["files"]).items():
            path = os.path.join(DEST, dst)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(content)
            if plat == "linux" and "." not in os.path.basename(dst):
                os.chmod(path, 0o755)
            print(f"  -> herramientas/{dst}")
    print("Listo.")


if __name__ == "__main__":
    main()
