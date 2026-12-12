# Compresor de películas

![Compresor de películas](docs/screenshot.png)

Desktop app for Windows 11 and Linux that shrinks a movie library without visible quality loss. It re-encodes the video to H.265 10-bit on the GPU and keeps every audio track, subtitle, chapter and attachment. It replaces an older command-line script.

- **UI:** PySide6 with [Fluent Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets). It follows the system light/dark theme live, with Mica on Windows 11.
- **Encoding:** [FFmpeg](https://ffmpeg.org) with NVIDIA NVENC, Intel Quick Sync, VAAPI (Linux) or the CPU (x265), tried in that order.
- **Dolby Vision:** kept with [dovi_tool](https://github.com/quietvoid/dovi_tool) and [MKVToolNix](https://mkvtoolnix.download).

## What it does

- Lists every video in a folder and its subfolders, with checkboxes, per-movie progress and the time left.
- Keeps a history, so a movie is never compressed twice, even after new ones are added.
- Keeps the original file when the compressed version is not smaller, or when the output fails to verify.
- Sets the movie title to the file name, removing titles such as `www.example.com`.
- Removes ads like `[www.example.com][uploader]` from audio and subtitle track names.
- Makes Castilian Spanish the default audio track. Latin American Spanish and all other tracks are kept.
- Keeps HDR10. Dolby Vision profile 8 movies keep their metadata on every frame, and the app checks this before replacing the file.
- Fixes the title and audio without compressing, from the right-click menu. This works in place on MKV files with `mkvpropedit`.
- Stops the computer from sleeping while it works. Stopping deletes the partial file and leaves the original untouched.

## Quality

The default is H.265 10-bit at constant quality 26 with the NVENC `p5` preset. It was chosen by measuring [VMAF](https://github.com/Netflix/vmaf) on real 1080p clips (scores of 95 and above are generally indistinguishable from the original):

| Clip | Original | CQ 24 | CQ 26 (default) | CQ 28 |
|---|---|---|---|---|
| Live action, grainy | 100 % | 54 % · VMAF 99.5 | 41 % · 99.3 | 30 % · 98.9 |
| Live action, dark | 100 % | 45 % · 97.8 | 35 % · 97.0 | 27 % · 95.7 |
| Action, high bitrate | 100 % | 16 % · 96.4 | 11 % · 95.6 | 8 % · 94.7 |

At the same size, H.265 10-bit came out about a third smaller than the H.264 the old script used. Slower NVENC settings (p7, multipass, look-ahead, spatial AQ) gave no measurable gain. x265 on the CPU is 15–20 % smaller but about 5× slower, so it is the fallback, not the default. Quality can be changed in **Ajustes**.

## Install

### Windows

Download `compresor-peliculas-windows-x64.zip` from [Releases](https://github.com/Jordi-N/Compresor-de-peliculas/releases/latest), extract it and run `Compresor de peliculas.exe`. FFmpeg, dovi_tool and MKVToolNix are included. The executable is not code-signed, so SmartScreen may warn: choose «Más información» → «Ejecutar de todas formas».

### Linux

Install FFmpeg and MKVToolNix from your distribution, then the app:

```sh
sudo apt install ffmpeg mkvtoolnix          # Debian / Ubuntu
sudo dnf install ffmpeg mkvtoolnix          # Fedora (FFmpeg from RPM Fusion)
sudo pacman -S ffmpeg mkvtoolnix-cli        # Arch

tar xzf compresor-peliculas-linux-x64.tar.gz
cd compresor-peliculas-linux-x64
./install.sh                                # into ~/.local, no sudo
```

It appears as «Compresor de películas» in the application menu. Remove it with `./install.sh --uninstall`. dovi_tool is included. NVIDIA needs the proprietary driver; AMD and Intel use VAAPI (`VAAPI_DEVICE` overrides `/dev/dri/renderD128`).

### From source

```sh
pip install -r requirements.txt
python scripts/get_tools.py    # Windows: FFmpeg, dovi_tool, MKVToolNix · Linux: dovi_tool
python app.py
```

## Structure

| Path | Content |
|---|---|
| `engine.py` | Scanning, probing, encoder detection, compression, Dolby Vision, track names and history. No UI. |
| `app.py` | Window, threads and theme |
| `tests` | Pytest tests: track-name cleanup, audio choice and a real encode of a synthetic movie |
| `scripts/get_tools.py` | Downloads the external tools at pinned versions and checks their SHA-256 |
| `packaging` | PyInstaller spec and the Linux installer and `.desktop` file |

## Development

```sh
pip install -r requirements-dev.txt
python scripts/get_tools.py
python -m pytest tests
```

The tests need FFmpeg with libx265; `mkvpropedit` is needed for the in-place test.

## Release

Push a version tag and the `Release` workflow builds the Windows `.zip` and the Linux `.tar.gz` and publishes them:

```sh
git tag v1.0.0
git push origin v1.0.0
```

To build locally:

```sh
python scripts/get_tools.py
pyinstaller --noconfirm packaging/compresor-peliculas.spec
```

## Data

| File | Windows | Linux |
|---|---|---|
| History | `%APPDATA%\CompresorPeliculas\historial.json` | `~/.config/compresor-peliculas/historial.json` |
| Settings | `%APPDATA%\CompresorPeliculas\ajustes.json` | `~/.config/compresor-peliculas/ajustes.json` |

The history is keyed by file path. Compressed files also carry the comment `multimedia-utils-py`, the same marker the old script wrote, so they are recognised even without the history. The old script's `multimedia_utils.json` can be imported from the **Historial** page.

## License

[GPL-3.0](LICENSE). Fluent Widgets is GPL-3.0, which this license follows.

The Windows package includes [FFmpeg](https://ffmpeg.org) (GPL, [Gyan](https://www.gyan.dev/ffmpeg/builds/) build), [MKVToolNix](https://mkvtoolnix.download) (GPL-2.0) and [dovi_tool](https://github.com/quietvoid/dovi_tool) (MIT), each with its own license file under `_internal/herramientas`. The Linux package includes dovi_tool.

## Privacy

This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it.
