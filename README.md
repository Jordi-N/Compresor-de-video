English · [Español](README-es_ES.md)

# Media Manager

![Media Manager](docs/screenshot.png)

Desktop app for Windows 11 and Linux that shrinks movies, TV series and photos without visible quality loss, and converts audio files and animations. It re-encodes video to H.265 10-bit on the GPU and keeps the audio tracks, subtitles, chapters and attachments you choose (all of them by default). It also converts videos to MKV, cleans titles and track names, chooses the default audio, makes small copies for websites and joins clips. It replaces an older command-line script.

Step-by-step guide: [How to use Media Manager](docs/how-to-use.md). What changed in each version: [Changelog](CHANGELOG.md).

The language follows the system. To change it, open **Settings**, pick *English* or *Español* under *Language* and press *Restart now*.

The window uses PySide6 with [Fluent Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets), in English or Spanish, with a light or dark theme and Mica Alt on Windows 11. [FFmpeg](https://ffmpeg.org) encodes with NVIDIA NVENC, Intel Quick Sync, VAAPI (Linux) or the CPU (x265), tried in that order. [dovi_tool](https://github.com/quietvoid/dovi_tool) and [MKVToolNix](https://mkvtoolnix.download) keep Dolby Vision, and [Pillow](https://python-pillow.org) handles images and reads animated WebP and PNG.

## Features

Videos:

- Lists every video in a folder and its subfolders, with checkboxes, per-video progress and the time left. A history keeps a video from being compressed twice.
- Drag files or a folder onto the window to process them without choosing a folder; each file opens in its page.
- Each run does what you tick: compress, convert to MKV, set the title to the file name, remove ads like `[www.example.com][uploader]` from track names, make Castilian Spanish the default audio, and keep all, Spanish only or Castilian only audio and subtitle tracks.
- With *Compress video* off it only remuxes: MKV conversion, titles and tracks take seconds and the picture is untouched.
- *Choose tracks…* per video (or per series): tick the tracks to keep and drag them into order; the first audio becomes the default. Each track says whether it is Castilian, Latin American or Spanish of unknown variant.
- Keeps HDR10. Dolby Vision profile 8 movies keep their metadata on every frame, checked before the file is replaced.
- The original is replaced only after the output is verified (it plays, has exactly the chosen tracks and is smaller). Stopping deletes the partial file.
- *Web copy…* makes an H.264 MP4 under the size you type. *Join N videos into one…* joins clips in name order.

Images:

- Compresses JPEG, PNG, WebP and TIFF down to a maximum resolution (720p to 8K, or original), keeping EXIF, color profile and file date.
- *For web, at most N MB* makes `name_web.jpg` under that size (for sites that ask for "2 MB max"), without EXIF data, which can include your location.

Audio:

- *Convert* creates a new MP3, M4A (AAC), Opus or FLAC file next to the original, for example to play WhatsApp voice notes (`.ogg`) anywhere.
- *Compress lossless* re-encodes FLAC, WAV, AIFF and ALAC and replaces them after checking the result. Files that are already lossy are skipped, because recompressing them loses quality.
- Keeps tags and cover art. Optionally sets the title from the file name, removes ads like `[www.example.com]` from tags and shrinks cover art to 1000 px.

Animations:

- Lists GIFs, animated WebP and PNG (such as WhatsApp and Telegram stickers) and short MP4 or WebM clips. Still images stay on the Images page.
- Converts them to GIF, animated WebP, MP4 or WebM in a new file next to the original. It can remove transparency on a background color, limit the size and frame rate, and fit the result under N MB.

## Quality

The video default is H.265 10-bit at constant quality 26 with the NVENC `p5` preset. It was chosen by measuring [VMAF](https://github.com/Netflix/vmaf) on real 1080p clips (scores of 95 and above are generally indistinguishable from the original):

| Clip | Original | CQ 24 | CQ 26 (default) | CQ 28 |
|---|---|---|---|---|
| Live action, grainy | 100 % | 54 % · VMAF 99.5 | 41 % · 99.3 | 30 % · 98.9 |
| Live action, dark | 100 % | 45 % · 97.8 | 35 % · 97.0 | 27 % · 95.7 |
| Action, high bitrate | 100 % | 16 % · 96.4 | 11 % · 95.6 | 8 % · 94.7 |

At the same quality, H.265 10-bit came out about a third smaller than the H.264 the old script used. Slower NVENC settings (p7, multipass, look-ahead, spatial AQ) gave no measurable gain. x265 on the CPU is 15–20 % smaller but about 5× slower, so it is the fallback, not the default.

The image defaults (JPEG quality 85, WebP 80, 10 % minimum saving, 1440p) come from the old script and were not measured with a metric. All of them can be changed in **Settings**.

The audio defaults (MP3 VBR V2, AAC 192 kbps, Opus 128 kbps) and animation defaults (animated WebP quality 80, H.264 CRF 23, VP9 CRF 32) are common starting values, also not measured. Audio quality is chosen in the page's action bar.

## Install

### Windows

Download `gestor-multimedia-X.Y.Z-windows-x64-setup.exe` from [Releases](https://github.com/Jordi-N/Gestor-multimedia/releases/latest) and run it. It installs for the current user, without administrator rights, and updates itself from **Settings › Updates**. FFmpeg, dovi_tool and MKVToolNix are included.

Portable alternative: `gestor-multimedia-X.Y.Z-windows-x64-portable.zip`. Extract it anywhere and run `Gestor multimedia.exe`. It tells you when there is a new version but does not update itself.

The executables are not code-signed, so SmartScreen may warn: choose *More info*, then *Run anyway*.

### Linux

Install FFmpeg and MKVToolNix from your distribution, then the app:

```sh
sudo apt install ffmpeg mkvtoolnix          # Debian / Ubuntu
sudo dnf install ffmpeg mkvtoolnix          # Fedora (FFmpeg from RPM Fusion)
sudo pacman -S ffmpeg mkvtoolnix-cli        # Arch

tar xzf gestor-multimedia-X.Y.Z-linux-x64-portable.tar.gz
cd gestor-multimedia-X.Y.Z-linux-x64-portable
./install.sh                                # into ~/.local, no sudo
```

It appears as «Media Manager» in the application menu and updates itself. Without `install.sh` it runs as a portable app: `./gestor-multimedia/gestor-multimedia`. Remove it with `./install.sh --uninstall`. NVIDIA needs the proprietary driver; AMD and Intel use VAAPI (`VAAPI_DEVICE` overrides `/dev/dri/renderD128`).

### From source

```sh
pip install -r requirements.txt
python scripts/get_tools.py    # Windows: FFmpeg, dovi_tool, MKVToolNix · Linux: dovi_tool
python app.py
```

## Command line

The same engine runs without a window. It uses the settings saved by the app; options override them.

```sh
gestor-multimedia videos "D:\Movies" -r
gestor-multimedia videos "D:\Series\Loki" -r --no-compress --audio spanish --subs none
gestor-multimedia images "C:\Photos\avatar.png" --web 2
gestor-multimedia join "C:\Videos\trip" --output "C:\Videos\trip.mp4"
```

On Windows use `gestor-multimedia-cli.exe` from the installation folder; from source, `python app.py …`. `--help` on each command lists every option.

## Structure

| Path | Content |
|---|---|
| `app.py` | Entry point: the window, or the command line when it gets arguments |
| `app/core` | Engine, no UI: tools, settings and history, scanning, tracks, encoders, compression, web copies and joins, images, audio, animations, updates |
| `app/ui` | Window: one file per page (videos, queue, images, audio, animations, history, settings, updates), dialogs and threads |
| `app/cli.py` | Command line |
| `app/i18n.py` | English and Spanish texts |
| `tests` | Pytest tests, including real encodes of synthetic videos and images |
| `scripts` | Pinned tool downloads with SHA-256, and release notes from the changelog |
| `packaging` | PyInstaller spec, Inno Setup script, Linux installer and `.desktop` file |

## Development

```sh
pip install -r requirements-dev.txt
python scripts/get_tools.py
python -m pytest tests
```

The tests need FFmpeg with libx265; `mkvpropedit` is needed for the in-place tests.

## Release

1. Add a `# X.Y.Z` section to [CHANGELOG.md](CHANGELOG.md) and [CHANGELOG-es_ES.md](CHANGELOG-es_ES.md).
2. Raise `__version__` in [`app/__init__.py`](app/__init__.py) and push to `main`.

The [`Release` workflow](.github/workflows/release.yml) runs the tests, builds the Windows installer and portable zip and the Linux portable tar.gz, tags the commit `vX.Y.Z` and publishes the release with both changelog sections as notes. It stops if the changelog lacks the section.

To build locally:

```sh
python scripts/get_tools.py
pyinstaller --noconfirm packaging/gestor-multimedia.spec
iscc /DVersion=X.Y.Z packaging\windows\gestor-multimedia.iss     # Windows installer, needs Inno Setup 6
```

## Data

| File | Windows | Linux |
|---|---|---|
| History | `%APPDATA%\GestorMultimedia\historial.json` | `~/.config/gestor-multimedia/historial.json` |
| Settings | `%APPDATA%\GestorMultimedia\ajustes.json` | `~/.config/gestor-multimedia/ajustes.json` |
| Space saved | `%APPDATA%\GestorMultimedia\ahorro.json` | `~/.config/gestor-multimedia/ahorro.json` |

The history is keyed by file path. Compressed files also carry the comment `multimedia-utils-py`, the same marker the old script wrote, so they are recognised even without the history. The old script's `multimedia_utils.json` can be imported from the **History** page.

## License

[GPL-3.0](LICENSE). Fluent Widgets is GPL-3.0, which this license follows.

The Windows package includes [FFmpeg](https://ffmpeg.org) (GPL, [Gyan](https://www.gyan.dev/ffmpeg/builds/) build), [MKVToolNix](https://mkvtoolnix.download) (GPL-2.0) and [dovi_tool](https://github.com/quietvoid/dovi_tool) (MIT), each with its own license file under `_internal/herramientas`. The Linux package includes dovi_tool.

## Privacy

The only network request is the update check: it asks the GitHub API for the latest release of this repository when the app opens and when you click *Check now*. Turn it off in **Settings › Updates**. Nothing about your files is sent.
