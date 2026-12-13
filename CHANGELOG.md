English · [Español](CHANGELOG-es_ES.md)

# Changelog

# 2.1.0
- Next to each page's title you see the space saved since you started using the app; hover it to see videos, images and audio separately. It counts files replaced by a smaller one (web copies and conversions to a new file save nothing) and does not go down when you remove a video from the history. It starts with what the videos in your history already saved

# 2.0.1
- The repository is now called Gestor-multimedia. The app looks for updates there, and the installer and README link to it. Links to the old name still redirect

# 2.0.0
- The app is now called «Media Manager» («Gestor multimedia» in Spanish), since it also handles images and tracks. It has a new «GM» icon. Your history and settings move to the new data folder on first start, and the Linux installer removes the old «Compresor de vídeo» entry
- New "Images" page: compresses JPEG, PNG, WebP and TIFF photos down to a maximum resolution you pick (720p to 8K, or original), keeping EXIF data, color profile and file date. A photo is replaced only if it saves at least 10 % (adjustable), so compressing twice does not degrade it
- "For web, at most N MB" for images: creates `name_web.jpg` (or `.png` if it has transparency) that fits the size a website asks for, such as 2 MB for an avatar. The original is not touched and the copy has no EXIF data, which can include your location
- "Web copy…" in the right-click menu of a video: creates `name_web.mp4` (H.264, accepted by any website) that fits the size you type, lowering the resolution if needed
- "Join N videos into one…" in the right-click menu when several videos are selected: joins them in name order (1-, 2-, … 10-) into an MP4 with the resolution of the first one; clips without sound get silence
- Drag files or a folder onto the window to process them without choosing a folder. Each file goes to its page (a GIF to Animations, an `.ogg` to Audio); if it fits the open page, it stays there
- New action bar on the Videos page, remembered between sessions: "Compress video", "Convert to MKV", "Title = file name", "Remove ads from tracks", "Castilian Spanish default", and which audio ("All", "Spanish only", "Castilian only") and subtitle tracks ("All", "Spanish only", "None") are kept
- Turning off "Compress video" only converts to MKV, cleans titles and track names, and removes or reorders tracks, copying the video as is (seconds instead of minutes). This also works on videos that are already compressed
- "Choose tracks…" in the right-click menu: tick the audio and subtitle tracks to keep and order them by dragging or with Alt+↑ / Alt+↓; the first audio becomes the default. "Spanish only" and "Castilian first" buttons do it in one click. Each track says whether it is Castilian, Latin American or Spanish of unknown variant. With several episodes selected, the choice is applied to all that have the same tracks
- A video never ends up without audio, and the output is checked to have exactly the chosen tracks before the original is replaced
- When compressing does not reduce the size, title, tracks and MKV conversion are still applied without recompressing
- "Import from old script…" in History also reads `comprimir.json` and the newer `multimediaUtils.json`; photos listed there are not added to the video history
- The window looks like a Windows 11 app: the background takes the desktop color (Mica Alt) and cards and tables stand out on it. On narrow windows, Audio and Subtitles wrap together and the title column keeps its width
- New "Audio" page: converts to MP3, M4A (AAC), Opus or FLAC in a new file next to the original (for example WhatsApp `.ogg` voice notes), skipping files already in that format, or compresses FLAC, WAV, AIFF and ALAC and replaces them after checking the result. Keeps tags and cover art; can set the title from the file name, remove ads from tags and shrink cover art to 1000 px
- New "Animations" page: converts GIFs, animated WebP and PNG stickers and short clips to GIF, animated WebP, MP4 or WebM in a new file, with options to remove transparency, limit size and frame rate, and fit under N MB
- Closing the app while images, audio or animations are being processed now asks first and stops the job, leaving the originals untouched
- Settings: JPEG quality and minimum saving for images, theme (System, Light, Dark) and language (English or Spanish)
- The app checks GitHub for a new version when it opens (can be turned off) and with "Check now" in Settings. The installed version downloads the update, verifies its SHA-256 and installs it; the portable version opens the download page
- Command line: `gestor-multimedia videos|images|join …` with the same options as the window (`gestor-multimedia-cli.exe` on Windows). Run it with `--help` for examples
- Windows installer `gestor-multimedia-X.Y.Z-windows-x64-setup.exe` (per user, no administrator rights). The Start menu shortcut is «Media Manager» or «Gestor multimedia», depending on the installer language. The zip and tar.gz downloads are now named `…-portable`
- English and Spanish README, how-to guide and changelog

# 1.0.1
- Redrawn "CV" icon so the letters can be read at small sizes

# 1.0.0
- First release: compresses movies and TV series to H.265 10-bit on the GPU (NVIDIA, Intel, VAAPI) or the CPU, keeping every audio, subtitle, chapter and attachment, HDR10 and Dolby Vision profile 8
- History so a video is never compressed twice, title from the file name, ads removed from track names and Castilian Spanish as default audio
