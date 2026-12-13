English · [Español](how-to-use-es_ES.md)

# How to use Media Manager

The app has six pages in the left bar: **Videos**, **Images**, **Audio**, **Animations**, **History** and, at the bottom, **Settings**.

## Compress a folder of movies or series

1. In **Videos**, press *Choose…* and pick the folder (or paste the path and press Enter). With *Subfolders* on, it also looks inside subfolders.
2. Check the action bar (explained in the next section). By default it compresses, converts to MKV, sets the file name as the title, removes ads from track names and makes Castilian Spanish the default audio.
3. Tick the videos you want. *Check pending* ticks every video not compressed yet; *Uncheck all* clears the ticks.
4. Press *Compress checked*.

Each row shows its progress and time left; the bottom shows the total and how much you have saved so far. The computer does not go to sleep while it works. *Stop* deletes the half-written file and leaves the original untouched.

A compressed video goes to **History** and is not compressed again, even if you scan the folder again. If a movie fails, hover over *Error* to see why.

The *All*, *Pending*, *Compressed* and *Failed* filters show only those rows. *Sort: largest first* lets you start with the files that save the most.

## Drag files onto the window

To process one file or a few loose files, drag them onto the window from the file explorer. Each one opens in the page that handles it: a movie in **Videos**, a photo in **Images**, an `.ogg` in **Audio**, a GIF or sticker in **Animations**. If the open page accepts some of them, they stay there; files of another type are left out and a message tells you how many. A dragged folder opens in the page you are on.

## Choose what is done: the action bar

| Action | What it does |
|---|---|
| *Compress video* | Re-encodes to H.265. Turn it off to do only the rest, copying the video as is, in seconds. |
| *Convert to MKV* | AVI, MP4, MOV… are saved as MKV. |
| *Title = file name* | The player shows the file name instead of titles such as «www.…». |
| *Remove ads from tracks* | Removes «[www.newpct1.com][toni32]» and similar from audio and subtitle names. |
| *Castilian Spanish default* | Makes the Castilian (not Latin American) audio the default. |
| *Audio* | *All*, *Spanish only* (Castilian and Latin American) or *Castilian only*. Tracks that do not match are deleted from the file. |
| *Subtitles* | *All*, *Spanish only* or *None*. |

Your choices are remembered for next time.

A video never ends up without audio: if the filter keeps none (for example, *Castilian only* on an English-only movie), every audio track is kept.

Some files label a Latin American track as plain «Spanish». Those tracks show as *Spanish (Castilian or Latin American?)*, and *Castilian only* keeps them so the Castilian audio is not lost by mistake.

## Clean up or convert without compressing

To convert to MKV, clean titles or remove tracks without touching the picture:

1. Turn off *Compress video*. The button becomes *Apply to checked*.
2. Tick the videos. This time you can also tick videos that are already compressed.
3. Press *Apply to checked*.

For a few videos without changing the bar, select them, right-click and choose *Apply title and tracks without compressing*.

## Choose the tracks of a video or a series

1. Right-click the video and choose *Choose tracks…*. If you select several episodes first, the choice applies to every one with the same tracks.
2. Tick the tracks to keep; unticked tracks will be deleted.
3. Order them by dragging or with the ↑ ↓ buttons (or Alt+↑ / Alt+↓). The first ticked audio becomes the default, and the list marks it with *Default —*.
4. Shortcuts: *Spanish only* keeps only Spanish tracks; *Castilian first* moves Castilian to the top; *Reset* brings all of them back.
5. Press *Apply*. The row shows *Tracks chosen manually*.
6. Press *Compress checked* or *Apply to checked*.

To discard the choice, right-click and choose *Clear track choice*.

## Make a small copy of a video for a website

1. Right-click the video and choose *Web copy…*.
2. Type the maximum size in MB (for example 25 for an email) and press *Create copy*.

It creates `name_web.mp4` next to the original, in H.264, without metadata. If the size is not enough for the original resolution, it drops to 720p, 480p… A video too long for that size fails instead of coming out unrecognizable.

## Join several videos

1. Select the videos with Ctrl or Shift.
2. Right-click and choose *Join N videos into one…*.
3. Choose where to save the MP4.

They are joined in name order, reading numbers as numbers (2- comes before 10-). All of them take the resolution of the first one, with black bars if they do not fit, and the highest frame rate. Clips without sound get silence.

## Compress photos

1. In **Images**, press *Folder…*, or *Images…* to pick single photos.
2. Choose the *Maximum resolution*. Larger photos are scaled down without distortion; portrait photos are compared with the size rotated.
3. Press *Compress checked*.

The photo is replaced, keeping EXIF data, color profile and date. If it does not save at least 10 % (change it in **Settings**), it is left as it was, so compressing it twice does not degrade it.

## Shrink a photo for a website (for example, a 2 MB avatar)

1. In **Images**, pick the photo with *Images…*.
2. Tick *For web, at most* and type the size, for example 2 MB.
3. Press *Create web copies*.

It creates `name_web.jpg` next to the original, which is not touched. It lowers the quality first and, if that is not enough, the resolution. The copy has no EXIF data, which can include where the photo was taken. Images with transparency come out as PNG.

## Convert audio (for example, WhatsApp voice notes)

1. In **Audio**, press *Folder…*, or *Audio files…* to pick single files.
2. Leave *Mode* on *Convert (creates a new file)* and choose the *Format*: MP3 plays everywhere; Opus is smaller but does not keep cover art.
3. Press *Convert checked*.

It creates `name.mp3` (or the chosen format) next to the original, which is not touched. If that name exists, it adds «(1)». A file already in the chosen format (an MP3 to MP3) is skipped, since it would come out the same. Tags and cover art are kept. With *Title = file name*, *Remove ads from tags* and *Shrink cover art to 1000 px* you also clean up the new file.

## Compress lossless music

1. In **Audio**, set *Mode* to *Compress lossless (replaces)*.
2. Choose the *Format* and *Quality*, for example MP3 VBR V2.
3. Press *Compress checked*.

Only FLAC, WAV, AIFF and ALAC are compressed. Each one is replaced after checking that the new file plays, lasts the same and is smaller; the file date is kept. MP3, AAC and other lossy files are skipped with *Already lossy (no changes)*, because recompressing them loses quality.

## Convert animations and stickers

1. In **Animations**, press *Folder…*, or *Animations…* to pick single files. GIFs, animated WebP and PNG, and short MP4 or WebM clips are listed; still images are not.
2. Choose *Convert to*: GIF plays everywhere, animated WebP is the format of WhatsApp and Telegram stickers, MP4 is the smallest and WebM is small and keeps transparency.
3. Optional: *Remove transparency* puts it on the color you pick (MP4 always uses that color). *Maximum size* and *Maximum FPS* make it smaller.
4. Optional: tick *For web, at most* and type the size; it lowers the frame rate and size until it fits, or shows an error if it cannot.
5. Press *Convert checked*.

It creates the new file next to the original, which is not touched. If that name exists, it adds «(1)».

## Settings

- **Video**: encoder, format (H.265 10-bit, H.265 8-bit or H.264), quality (26 recommended; lower means better quality and bigger files) and whether the compressed version is discarded when it is not smaller.
- **Images**: JPEG quality (85 recommended) and minimum saving to replace (10 %).
- **General**: theme, language (applied on restart; *Restart now* does it) and updates.

## Update

The app looks for a new version when it opens, and with *Check now* in **Settings › Updates**. If there is one, a notice appears at the top right:

- Installed version: press *Update*. It downloads the installer, checks its SHA-256, closes, installs and opens again.
- Portable version: press *View download* and get the new zip or tar.gz.

## Command line

```sh
gestor-multimedia videos "D:\Series\Loki" -r --no-compress --audio spanish --subs none
gestor-multimedia images "C:\Photos" -r --max-res 1080p
gestor-multimedia images "C:\Photos\avatar.png" --web 2
gestor-multimedia videos "C:\Videos\clip.mp4" --web 25
gestor-multimedia join "C:\Videos\trip"
```

It uses the settings saved by the app; options override them for that run only. Compressed videos are recorded in the same history. On Windows it is `gestor-multimedia-cli.exe`, in the installation folder. `gestor-multimedia videos --help` lists every option.
