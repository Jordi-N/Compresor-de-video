[English](README.md) · Español

# Gestor multimedia

![Gestor multimedia](docs/screenshot-es_ES.png)

App de escritorio para Windows 11 y Linux que reduce el tamaño de películas, series y fotos sin pérdida de calidad visible, y convierte audios y animaciones. Recodifica el vídeo a H.265 10 bits con la gráfica y conserva los audios, subtítulos, capítulos y adjuntos que elijas (todos, si no eliges). Además convierte vídeos a MKV, limpia títulos y nombres de pista, elige el audio predeterminado, crea copias pequeñas para webs y une clips. Sustituye a un script antiguo de línea de comandos.

Guía paso a paso: [Cómo usar Gestor multimedia](docs/how-to-use-es_ES.md). Qué cambió en cada versión: [Registro de cambios](CHANGELOG-es_ES.md).

El idioma sigue al del sistema. Para cambiarlo, abre **Ajustes**, elige *Español* o *English* en *Idioma* y pulsa *Reiniciar ahora*.

La ventana usa PySide6 con [Fluent Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets), en español o inglés, con tema claro u oscuro y Mica Alt en Windows 11. [FFmpeg](https://ffmpeg.org) codifica con NVIDIA NVENC, Intel Quick Sync, VAAPI (Linux) o la CPU (x265), probados en ese orden. [dovi_tool](https://github.com/quietvoid/dovi_tool) y [MKVToolNix](https://mkvtoolnix.download) conservan el Dolby Vision, y [Pillow](https://python-pillow.org) trata las imágenes y lee los WebP y PNG animados.

## Qué hace

Vídeos:

- Lista todos los vídeos de una carpeta y sus subcarpetas, con casillas, progreso por vídeo y tiempo restante. Un historial evita comprimir dos veces el mismo vídeo.
- Arrastra archivos o una carpeta a la ventana para tratarlos sin elegir carpeta; cada archivo se abre en su página.
- Cada tanda hace lo que marques: comprimir, convertir a MKV, poner el nombre del archivo como título, quitar publicidad como `[www.ejemplo.com][usuario]` de los nombres de pista, poner el castellano como audio predeterminado, y conservar todos los audios y subtítulos, solo los españoles o solo los castellanos.
- Con *Comprimir vídeo* apagado solo se rehace el contenedor: el paso a MKV, los títulos y las pistas tardan segundos y la imagen no se toca.
- *Elegir pistas…* por vídeo (o por serie): marca las pistas que se quedan y arrástralas para ordenarlas; el primer audio pasa a ser el predeterminado. Cada pista indica si es castellano, latino o español sin precisar.
- Conserva el HDR10. Las películas Dolby Vision perfil 8 mantienen sus datos en cada fotograma; se comprueba antes de reemplazar el archivo.
- El original solo se reemplaza cuando el resultado está verificado (se reproduce, tiene exactamente las pistas elegidas y pesa menos). Detener borra el archivo a medias.
- *Copia para web…* crea un MP4 H.264 por debajo del tamaño que escribas. *Unir N vídeos en uno…* une clips por orden de nombre.

Imágenes:

- Comprime JPEG, PNG, WebP y TIFF hasta una resolución máxima (de 720p a 8K, u original), conservando EXIF, perfil de color y fecha del archivo.
- *Para web, como máximo N MB* crea `nombre_web.jpg` por debajo de ese tamaño (para webs que piden «máximo 2 MB»), sin datos EXIF, que pueden incluir tu ubicación.

Audio:

- *Convertir* crea un MP3, M4A (AAC), Opus o FLAC nuevo junto al original; por ejemplo, para oír las notas de voz de WhatsApp (`.ogg`) en cualquier sitio.
- *Comprimir sin pérdida* recodifica FLAC, WAV, AIFF y ALAC y los reemplaza tras comprobar el resultado. Los que ya tienen pérdida se saltan, porque recomprimirlos empeora el sonido.
- Conserva etiquetas y carátula. Si lo marcas, pone el nombre del archivo como título, quita publicidad como `[www.ejemplo.com]` de las etiquetas y reduce las carátulas a 1000 px.

Animaciones:

- Lista GIF, WebP y PNG animados (como los stickers de WhatsApp y Telegram) y clips cortos MP4 o WebM. Las imágenes fijas siguen en la página Imágenes.
- Los convierte a GIF, WebP animado, MP4 o WebM en un archivo nuevo junto al original. Puede quitar la transparencia sobre un color de fondo, limitar el tamaño y los fps y hacer que el resultado quepa en N MB.

## Calidad

En vídeo se usa por defecto H.265 10 bits a calidad constante 26 con el preset `p5` de NVENC. Se eligió midiendo [VMAF](https://github.com/Netflix/vmaf) en clips reales a 1080p (a partir de 95 no suele distinguirse del original):

| Clip | Original | CQ 24 | CQ 26 (por defecto) | CQ 28 |
|---|---|---|---|---|
| Imagen real, con grano | 100 % | 54 % · VMAF 99,5 | 41 % · 99,3 | 30 % · 98,9 |
| Imagen real, oscura | 100 % | 45 % · 97,8 | 35 % · 97,0 | 27 % · 95,7 |
| Acción, bitrate alto | 100 % | 16 % · 96,4 | 11 % · 95,6 | 8 % · 94,7 |

Con la misma calidad, H.265 10 bits pesó cerca de un tercio menos que el H.264 del script antiguo. Los ajustes más lentos de NVENC (p7, multipasada, look-ahead, AQ espacial) no mejoraron nada medible. x265 en la CPU pesa un 15–20 % menos pero es unas 5 veces más lento, así que queda como alternativa, no como opción por defecto.

Los valores de imagen (calidad JPEG 85, WebP 80, ahorro mínimo del 10 %, 1440p) vienen del script antiguo y no se han medido con ninguna métrica. Todos se cambian en **Ajustes**.

Los valores de audio (MP3 VBR V2, AAC 192 kbps, Opus 128 kbps) y de animaciones (WebP animado calidad 80, H.264 CRF 23, VP9 CRF 32) son puntos de partida habituales y tampoco se han medido. La calidad del audio se elige en la barra de acciones de su página.

## Instalación

### Windows

Descarga `gestor-multimedia-X.Y.Z-windows-x64-setup.exe` de [Releases](https://github.com/Jordi-N/Gestor-multimedia/releases/latest) y ejecútalo. Se instala para tu usuario, sin permisos de administrador, y se actualiza sola desde **Ajustes › Actualizaciones**. Incluye FFmpeg, dovi_tool y MKVToolNix.

Alternativa portable: `gestor-multimedia-X.Y.Z-windows-x64-portable.zip`. Descomprímelo donde quieras y abre `Gestor multimedia.exe`. Avisa cuando hay una versión nueva, pero no se actualiza sola.

Los ejecutables no están firmados, así que SmartScreen puede avisar: pulsa *Más información* y luego *Ejecutar de todas formas*.

### Linux

Instala FFmpeg y MKVToolNix desde tu distribución y después la app:

```sh
sudo apt install ffmpeg mkvtoolnix          # Debian / Ubuntu
sudo dnf install ffmpeg mkvtoolnix          # Fedora (FFmpeg desde RPM Fusion)
sudo pacman -S ffmpeg mkvtoolnix-cli        # Arch

tar xzf gestor-multimedia-X.Y.Z-linux-x64-portable.tar.gz
cd gestor-multimedia-X.Y.Z-linux-x64-portable
./install.sh                                # en ~/.local, sin sudo
```

Aparece como «Gestor multimedia» en el menú de aplicaciones y se actualiza sola. Sin `install.sh` funciona como portable: `./gestor-multimedia/gestor-multimedia`. Se desinstala con `./install.sh --uninstall`. NVIDIA necesita el driver propietario; AMD e Intel usan VAAPI (`VAAPI_DEVICE` cambia `/dev/dri/renderD128`).

### Desde el código

```sh
pip install -r requirements.txt
python scripts/get_tools.py    # Windows: FFmpeg, dovi_tool, MKVToolNix · Linux: dovi_tool
python app.py
```

## Línea de comandos

El mismo motor funciona sin ventana. Usa los ajustes guardados por la app; las opciones los sustituyen.

```sh
gestor-multimedia videos "D:\Películas" -r
gestor-multimedia videos "D:\Series\Loki" -r --no-compress --audio spanish --subs none
gestor-multimedia images "C:\Fotos\avatar.png" --web 2
gestor-multimedia join "C:\Vídeos\viaje" --output "C:\Vídeos\viaje.mp4"
```

En Windows usa `gestor-multimedia-cli.exe` de la carpeta de instalación; desde el código, `python app.py …`. `--help` en cada orden muestra todas las opciones.

## Estructura

| Ruta | Contenido |
|---|---|
| `app.py` | Punto de entrada: la ventana, o la línea de comandos si recibe argumentos |
| `app/core` | Motor, sin interfaz: herramientas, ajustes e historial, escaneo, pistas, encoders, compresión, copias web y uniones, imágenes, audio, animaciones, actualizaciones |
| `app/ui` | Ventana: un archivo por página (vídeos, cola, imágenes, audio, animaciones, historial, ajustes, actualizaciones), diálogos e hilos |
| `app/cli.py` | Línea de comandos |
| `app/i18n.py` | Textos en español e inglés |
| `tests` | Pruebas con pytest, incluidas compresiones reales de vídeos e imágenes sintéticos |
| `scripts` | Descarga de herramientas con versión fija y SHA-256, y notas de release desde el registro de cambios |
| `packaging` | Spec de PyInstaller, script de Inno Setup, instalador de Linux y archivo `.desktop` |

## Desarrollo

```sh
pip install -r requirements-dev.txt
python scripts/get_tools.py
python -m pytest tests
```

Las pruebas necesitan FFmpeg con libx265; `mkvpropedit` hace falta para las pruebas que editan en el sitio.

## Publicar una versión

1. Añade una sección `# X.Y.Z` a [CHANGELOG.md](CHANGELOG.md) y a [CHANGELOG-es_ES.md](CHANGELOG-es_ES.md).
2. Sube `__version__` en [`app/__init__.py`](app/__init__.py) y haz push a `main`.

El [workflow `Release`](.github/workflows/release.yml) pasa las pruebas, construye el instalador y el zip portable de Windows y el tar.gz portable de Linux, etiqueta el commit `vX.Y.Z` y publica la release con las dos secciones del registro de cambios como notas. Se detiene si falta la sección.

Para compilar en local:

```sh
python scripts/get_tools.py
pyinstaller --noconfirm packaging/gestor-multimedia.spec
iscc /DVersion=X.Y.Z packaging\windows\gestor-multimedia.iss     # instalador de Windows, necesita Inno Setup 6
```

## Datos

| Archivo | Windows | Linux |
|---|---|---|
| Historial | `%APPDATA%\GestorMultimedia\historial.json` | `~/.config/gestor-multimedia/historial.json` |
| Ajustes | `%APPDATA%\GestorMultimedia\ajustes.json` | `~/.config/gestor-multimedia/ajustes.json` |
| Espacio ahorrado | `%APPDATA%\GestorMultimedia\ahorro.json` | `~/.config/gestor-multimedia/ahorro.json` |

El historial usa la ruta del archivo como clave. Los archivos comprimidos llevan además el comentario `multimedia-utils-py`, la misma marca que ponía el script antiguo, así que se reconocen aunque no estén en el historial. El `multimedia_utils.json` del script antiguo se importa desde la página **Historial**.

## Licencia

[GPL-3.0](LICENSE). Fluent Widgets es GPL-3.0, y esta licencia la sigue.

El paquete de Windows incluye [FFmpeg](https://ffmpeg.org) (GPL, compilación de [Gyan](https://www.gyan.dev/ffmpeg/builds/)), [MKVToolNix](https://mkvtoolnix.download) (GPL-2.0) y [dovi_tool](https://github.com/quietvoid/dovi_tool) (MIT), cada uno con su licencia en `_internal/herramientas`. El paquete de Linux incluye dovi_tool.

## Privacidad

La única conexión a la red es la comprobación de actualizaciones: pide a la API de GitHub la última release de este repositorio al abrir la app y al pulsar *Buscar ahora*. Se apaga en **Ajustes › Actualizaciones**. No se envía nada sobre tus archivos.
