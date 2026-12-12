# Compresor de vídeo — agent rules

Desktop app that re-encodes movies and TV series to H.265 10-bit without visible quality loss. Runs on Windows 11 and Linux.

## Layout

| Path | Content |
|---|---|
| `engine.py` | Scanning, ffprobe, encoder detection, compression, Dolby Vision, track names, history. No Qt. |
| `app.py` | PySide6 + Fluent Widgets window, worker threads, theme. |
| `tests` | Pytest. Pure logic plus a real encode of a synthetic movie. |
| `scripts/get_tools.py` | Pinned FFmpeg / dovi_tool / MKVToolNix downloads with SHA-256. |
| `packaging` | PyInstaller spec, Linux `install.sh` and `.desktop`. Built by `.github/workflows/release.yml` on `v*` tags. |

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
| R2 | Never drop an audio or subtitle track. Track changes are limited to names and the default flag. |
| R3 | The original is replaced only after the output is verified (probe, size, Dolby Vision frame count). Any failure or cancel leaves the original untouched and removes temporary files. |
| R4 | Encoder defaults change only with VMAF measurements on real clips, recorded in the README. |
| R5 | Keep Windows and Linux on one code path; isolate platform differences in small helpers (`_app_dir`, `_tool`, `keep_awake`, `system_theme`, `show_in_folder`). |
| R6 | Choose the simplest complete solution for current requirements. No speculative abstraction, unused options or forwarding wrappers. |
| R7 | Delete everything a change leaves unused: code, settings, tests and packages. Git history is the only backup. |
| R8 | Tests: logic that can run without Qt or a GPU belongs in `engine.py` as a pure function with tests. Run `python -m pytest tests` before declaring work done. |
| R9 | Pin external tool versions and their SHA-256 in `scripts/get_tools.py`. |
| R10 | Never commit or push unless asked; "commit" includes push. Stage explicit task paths only. Destructive git commands require a literal request. |
| R11 | Product decisions (what is shown, defaults that affect quality or size, which tracks become default) belong to the user; technical decisions are yours. |

After three failed fixes, stop and name the doubtful assumption.
