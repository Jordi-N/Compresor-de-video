# Gestor multimedia — agent rules

Desktop app and CLI that re-encodes movies and TV series to H.265 10-bit without visible quality loss, edits their tracks, compresses images, and converts audio and animations. Runs on Windows 11 and Linux, in English or Spanish.

## Layout

| Path | Content |
|---|---|
| `app.py` | Entry point: the window, or `app/cli.py` when it gets arguments. |
| `app/core` | Engine, no Qt, one module per area: `system` (tools, processes), `store` (settings, history), `media` (scan, ffprobe), `tracks`, `encoders`, `compress`, `jobs` (web copy, join), `images`, `audio`, `animations`, `updates`. UI code imports it as `from app import core as E`. |
| `app/ui` | PySide6 + Fluent Widgets. `window.py` joins one mixin per page (`videos`, `queue`, `history`, `settings`, `updates`); `images_page`, `audio_page`, `animations_page`, `dialogs`, `threads`, `common`. |
| `app/cli.py`, `app/i18n.py` | Command line; English/Spanish texts (`tr()` with the Spanish text as key). |
| `tests` | Pytest. Pure logic plus real encodes of synthetic videos and images. |
| `scripts` | `get_tools.py`: pinned FFmpeg / dovi_tool / MKVToolNix with SHA-256. `release_notes.py`: changelog section for a version. |
| `packaging` | PyInstaller spec, Inno Setup script, Linux `install.sh` and `.desktop`. |
| `.github/workflows/release.yml` | Raising `__version__` in `app/__init__.py` on `main` builds, tags and publishes the release. |

```sh
pip install -r requirements-dev.txt
python scripts/get_tools.py
python -m pytest tests
```

## Language

Think and code in English: identifiers, test names and instruction documents (this file). Code comments are sparse and in Spanish. User messages, commits and UI strings are in Spanish, keeping technical terms and identifiers unchanged.

## Rules

| Rule | Requirement |
|---|---|
| R1 | Never modify a user's movie while testing. Tests and experiments work on copies or synthetic files. |
| R2 | Drop or reorder audio and subtitle tracks only when the user chose it (action bar filters or *Choose tracks*). The default keeps every track. Never leave a video without audio, and verify that the output has exactly the planned tracks. |
| R3 | The original is replaced only after the output is verified (probe, size, Dolby Vision frame count). Any failure or cancel leaves the original untouched and removes temporary files. |
| R4 | Encoder defaults change only with VMAF measurements on real clips, recorded in the README. |
| R5 | Keep Windows and Linux on one code path; isolate platform differences in small helpers (`_app_dir`, `_tool`, `keep_awake`, `system_theme`, `show_in_folder`). |
| R6 | Choose the simplest complete solution for current requirements. No speculative abstraction, unused options or forwarding wrappers. |
| R7 | Delete everything a change leaves unused: code, settings, tests and packages. Git history is the only backup. |
| R8 | Tests: logic that can run without Qt or a GPU belongs in `app/core` as a pure function with tests. Run `python -m pytest tests` before declaring work done. |
| R9 | Pin external tool versions and their SHA-256 in `scripts/get_tools.py`. |
| R10 | Never commit or push unless asked; "commit" includes push. Stage explicit task paths only. Destructive git commands require a literal request. |
| R11 | Product decisions (what is shown, defaults that affect quality or size, which tracks become default) belong to the user; technical decisions are yours. A limit or default the user may want to change goes in the UI (action bar or Settings), not only in code. |
| R12 | Every user-visible text goes through `tr()` with an English entry; `tests/test_i18n.py` enforces it. README, how-to guide and changelog exist in English and `-es_ES`; change both. |
| R13 | User-visible changes go in `CHANGELOG.md` and `CHANGELOG-es_ES.md` under the next version; the release notes are taken from there. |
| R14 | Check UI changes with offscreen screenshots (`QT_QPA_PLATFORM=offscreen`, `QT_QPA_FONTDIR` pointing at system fonts) using temporary data folders. |

After three failed fixes, stop and name the doubtful assumption.
