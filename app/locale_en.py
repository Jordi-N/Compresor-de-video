"""Inglés de cada texto de la interfaz. Clave = el texto en español tal cual aparece en tr()."""

EN = {
    # cli.py
    "ejemplos:\n"
    "  %(prog)s videos \"D:\\Películas\" -r\n"
    "  %(prog)s videos \"D:\\Series\\Loki\" -r --no-compress --audio spanish --subs none\n"
    "  %(prog)s videos \"C:\\Vídeos\\clip.mp4\" --web 25\n"
    "  %(prog)s images \"C:\\Fotos\" -r --max-res 1080p\n"
    "  %(prog)s images \"C:\\Fotos\\avatar.png\" --web 2\n"
    "  %(prog)s join \"C:\\Vídeos\\viaje\" --output \"C:\\Vídeos\\viaje.mp4\"\n":
    "examples:\n"
    "  %(prog)s videos \"D:\\Movies\" -r\n"
    "  %(prog)s videos \"D:\\Series\\Loki\" -r --no-compress --audio spanish --subs none\n"
    "  %(prog)s videos \"C:\\Videos\\clip.mp4\" --web 25\n"
    "  %(prog)s images \"C:\\Photos\" -r --max-res 1080p\n"
    "  %(prog)s images \"C:\\Photos\\avatar.png\" --web 2\n"
    "  %(prog)s join \"C:\\Videos\\trip\" --output \"C:\\Videos\\trip.mp4\"\n",
    "Comprime vídeos e imágenes sin perder calidad visible.": "Compresses videos and images with no visible quality loss.",
    "Comprimir vídeos, convertir a MKV, limpiar títulos y pistas.": "Compress videos, convert to MKV, clean up titles and tracks.",
    "Vídeo o carpeta.": "Video or folder.",
    "Incluir subcarpetas.": "Include subfolders.",
    "No recomprimir: solo MKV, título y pistas.": "Don't re-encode: only MKV, title and tracks.",
    "No convertir AVI/MP4/… a MKV.": "Don't convert AVI/MP4/… to MKV.",
    "No poner el nombre del archivo como título.": "Don't use the file name as the title.",
    "No quitar publicidad de los nombres de pista.": "Don't remove ads from track names.",
    "No marcar el castellano como audio predeterminado.": "Don't make Castilian Spanish the default audio.",
    "Audios que se quedan: all, spanish, castellano.": "Audio tracks to keep: all, spanish, castellano.",
    "Subtítulos que se quedan.": "Subtitles to keep.",
    "Calidad (CQ): más bajo = más calidad y más peso. Recomendado 26.":
        "Quality (CQ): lower = better quality and bigger files. Recommended: 26.",
    "Comprimir también los que ya están en el historial.": "Also compress videos already in the history.",
    "Crear copias «_web.mp4» de MB megas como máximo.": "Create “_web.mp4” copies of at most MB megabytes.",
    "Comprimir imágenes o crear copias para web.": "Compress images or create web copies.",
    "Imagen o carpeta.": "Image or folder.",
    "Resolución máxima (por defecto la de Ajustes).": "Maximum resolution (default: the one in Settings).",
    "Calidad de JPEG (por defecto la de Ajustes).": "JPEG quality (default: the one in Settings).",
    "Crear copias «_web» de MB megas como máximo.": "Create “_web” copies of at most MB megabytes.",
    "Unir los vídeos de una carpeta, por orden de nombre, en un MP4.": "Join the videos in a folder, in name order, into one MP4.",
    "Carpeta con los vídeos.": "Folder with the videos.",
    "Vídeo resultante (por defecto <carpeta>.mp4 junto a la carpeta).":
        "Output video (default: <folder>.mp4 next to the folder).",
    "No hay vídeos pendientes.": "No pending videos.",
    "Hacen falta al menos dos vídeos en {folder}.": "At least two videos are needed in {folder}.",
    "Unido en {path} ({size}).": "Joined into {path} ({size}).",
    "No encuentro ffmpeg/ffprobe.": "Can't find ffmpeg/ffprobe.",
    "No existe: {path}": "Doesn't exist: {path}",
    "Error: {error}": "Error: {error}",
    "{name}: error: {error}": "{name}: error: {error}",
    "Detenido. El archivo a medias se ha borrado y el original sigue intacto.":
        "Stopped. The partial file was deleted and the original is untouched.",
    "quedan {time}": "{time} left",
    "{n} imágenes, {size} ahorrados.": "{n} images, {size} saved.",

    # core/compress.py, core/jobs.py, core/images.py
    "Dolby Vision: leyendo datos del original…": "Dolby Vision: reading data from the original…",
    "Dolby Vision: preparando vídeo…": "Dolby Vision: preparing video…",
    "Dolby Vision: insertando datos…": "Dolby Vision: inserting data…",
    "Dolby Vision: empaquetando…": "Dolby Vision: packaging…",
    "Dolby Vision: comprobando…": "Dolby Vision: checking…",
    "Dolby Vision: los datos no cuadran ({b} de {a} fotogramas). Se mantiene el original.":
        "Dolby Vision: the data doesn't match ({b} of {a} frames). The original is kept.",
    "El vídeo generado no tiene las pistas esperadas ({a} audios y {s} subtítulos en vez de {want_a} y {want_s}). "
    "Se mantiene el original.":
        "The output video doesn't have the expected tracks ({a} audio and {s} subtitle tracks instead of {want_a} "
        "and {want_s}). The original is kept.",
    "Ya existe {name}; no se sobrescribe.": "{name} already exists; it won't be overwritten.",
    "Verificando…": "Verifying…",
    "Faltan dovi_tool/mkvmerge en la carpeta 'herramientas' para conservar el Dolby Vision.":
        "dovi_tool/mkvmerge are missing from the 'herramientas' folder, so Dolby Vision can't be kept.",
    "Arreglando título y pistas…": "Fixing title and tracks…",
    "Probando encoder…": "Testing encoder…",
    "Comprimiendo ({encoder})": "Compressing ({encoder})",
    "ffmpeg falló: {error}": "ffmpeg failed: {error}",
    "El vídeo generado parece corrupto. Se mantiene el original.": "The output video looks corrupt. The original is kept.",
    "ha fallado un paso": "a step failed",
    "mkvpropedit falló: {error}": "mkvpropedit failed: {error}",
    "Ningún encoder ha podido leer este vídeo.": "No encoder could read this video.",
    "Convirtiendo a MKV…": "Converting to MKV…",
    "Rehaciendo pistas…": "Rebuilding tracks…",
    "código {code}": "code {code}",
    "No cabe en {mb} MB ni a la resolución mínima.": "Doesn't fit in {mb} MB, even at the lowest resolution.",
    "No se consiguió bajar de {size}.": "Couldn't get it below {size}.",
    "Uniendo {n} vídeos ({encoder})": "Joining {n} videos ({encoder})",
    "Este vídeo es demasiado largo para caber en {size}.": "This video is too long to fit in {size}.",
    "Copia web: {height}p a {kbps} kbps…": "Web copy: {height}p at {kbps} kbps…",
    "Sin pista de vídeo: {files}": "No video track: {files}",

    # core/tracks.py
    "nombres limpiados": "names cleaned",
    "audio castellano predeterminado": "Castilian Spanish audio set as default",
    "solo MKV": "MKV only",
    "quitar o reordenar pistas necesita rehacer el archivo": "removing or reordering tracks needs the file rebuilt",
    "nada que cambiar": "nothing to change",
    "1 pista quitada": "1 track removed",
    "{n} pistas quitadas": "{n} tracks removed",
    "pistas reordenadas": "tracks reordered",

    # core/updates.py
    "La release no publica el SHA-256 del archivo; descárgalo a mano desde GitHub.":
        "The release doesn't publish the file's SHA-256; download it manually from GitHub.",
    "El archivo descargado no coincide con el SHA-256 de la release.":
        "The downloaded file doesn't match the release's SHA-256.",

    # ui/common.py
    "Título": "Title",
    "Tamaño": "Size",
    "Duración": "Duration",
    "Vídeo": "Video",
    "Estado": "Status",
    "Progreso": "Progress",
    "Resultado": "Result",
    "Pendiente": "Pending",
    "En cola": "Queued",
    "Comprimiendo": "Compressing",
    "Comprimida": "Compressed",
    "Error": "Error",
    "Castellano": "Castilian Spanish",
    "Latino": "Latin American Spanish",
    "Español (¿castellano o latino?)": "Spanish (Castilian or Latin American?)",
    "script antiguo": "old script",
    "detectada por metadatos": "detected from metadata",
    "marcada a mano": "marked manually",
    "mono": "mono",
    "estéreo": "stereo",
    "{n} canales": "{n} channels",
    "sin idioma": "no language",
    "(sin nombre)": "(no name)",
    "Predeterminada — ": "Default — ",
    "Comprimiendo vídeos": "Compressing videos",

    # ui/dialogs.py
    "Tamaño máximo (MB):": "Maximum size (MB):",
    "Tamaño máximo en megabytes": "Maximum size in megabytes",
    "Crear copia": "Create copy",
    "Cancelar": "Cancel",
    "Pistas de «{name}»": "Tracks of “{name}”",
    "Marca las pistas que se quedan; las desmarcadas se borran del archivo. Ordénalas arrastrando o con "
    "Alt+↑ / Alt+↓: el primer audio será el predeterminado.":
        "Check the tracks to keep; unchecked ones are deleted from the file. Reorder them by dragging or with "
        "Alt+↑ / Alt+↓: the first audio track becomes the default.",
    "Audio": "Audio",
    "Subtítulos": "Subtitles",
    "Subir": "Move up",
    "Bajar": "Move down",
    "{action} pista de {kind}": "{action} {kind} track",
    "Solo español": "Spanish only",
    "Deja marcadas solo las pistas en español (castellano y latino).":
        "Keep only the Spanish tracks checked (Castilian and Latin American).",
    "Castellano primero": "Castilian first",
    "Sube el audio en castellano al primer puesto.": "Move the Castilian Spanish audio to the top.",
    "Restablecer": "Reset",
    "Todas marcadas y en el orden original.": "All checked, in the original order.",
    "Aplicar": "Apply",
    "Se queda": "Kept",
    "Se borrará del archivo": "Will be deleted from the file",
    "Deja al menos una pista de audio marcada.": "Keep at least one audio track checked.",
    "No hay audio en español: el audio se deja como estaba.": "There's no Spanish audio: audio is left as it was.",
    "No encuentro ningún audio en castellano.": "Can't find any Castilian Spanish audio.",

    # ui/history.py
    "Historial": "History",
    "Los vídeos de esta lista no se vuelven a comprimir, aunque escanees de nuevo. "
    "Quita una para que vuelva a quedar pendiente.":
        "Videos in this list aren't compressed again, even if you scan again. Remove one to make it pending again.",
    "Importar del script antiguo…": "Import from old script…",
    "Quitar seleccionadas": "Remove selected",
    "Fecha": "Date",
    "Antes": "Before",
    "Después": "After",
    "Ahorro": "Saved",
    "Encoder / origen": "Encoder / source",
    "{n} vídeos · {size} ahorrados en total": "{n} videos · {size} saved in total",
    # window.py
    "{size} ahorrados": "{size} saved",
    "Espacio ahorrado desde que usas la app\nVídeos: {videos}\nImágenes: {images}\nAudio: {audio}":
    "Space saved since you started using the app\nVideos: {videos}\nImages: {images}\nAudio: {audio}",
    "Selecciona primero alguna fila.": "Select a row first.",
    "JSON del script antiguo (multimediaUtils.json, comprimir.json…)": "Old script JSON (multimediaUtils.json, comprimir.json…)",
    "{n} vídeos importados al historial.": "{n} videos imported into the history.",

    # ui/images_page.py
    "1440p (recomendado)": "1440p (recommended)",
    "Original (no reducir)": "Original (don't shrink)",
    "Nombre": "Name",
    "Resolución": "Resolution",
    "Imágenes": "Images",
    "Carpeta de fotos, o elige imágenes sueltas": "Photo folder, or pick individual images",
    "Carpeta…": "Folder…",
    "Imágenes…": "Images…",
    "Subcarpetas": "Subfolders",
    "Resolución máxima:": "Maximum resolution:",
    "Las fotos más grandes se reducen sin deformarse; las más pequeñas no se tocan.":
        "Larger photos are scaled down without distortion; smaller ones are left alone.",
    "Para web, como máximo": "For web, at most",
    "Para formularios que piden «máximo 2 MB»: crea «nombre_web.jpg» junto a la original, sin tocarla y sin datos "
    "EXIF (que pueden llevar la ubicación).":
        "For forms that ask for “2 MB max”: creates “name_web.jpg” next to the original, without touching it and "
        "without EXIF data (which can include the location).",
    "Tamaño máximo para web en megabytes": "Maximum web size in megabytes",
    "Elige una carpeta o unas imágenes": "Choose a folder or some images",
    "Detener": "Stop",
    "Comprimir marcadas": "Compress checked",
    "Carpeta de imágenes": "Image folder",
    "Imágenes ({exts})": "Images ({exts})",
    "Esa carpeta no existe o no está disponible.": "That folder doesn't exist or isn't available.",
    "crear copia web": "create a web copy",
    "comprimir": "compress",
    "{n} de {total} marcadas para {verb} · {size}": "{n} of {total} checked to {verb} · {size}",
    "Crear copias web": "Create web copies",
    "Comprimiendo…": "Compressing…",
    "Copia web: {size} {pct}": "Web copy: {size} {pct}",
    "Ya estaba optimizada (sin cambios)": "Already optimized (no changes)",
    "Imágenes terminadas: {size} ahorrados": "Images done: {size} saved",
    ", {n} con error": ", {n} with errors",

    # ui/queue.py
    "No encuentro {tools} en el equipo.": "Can't find {tools} on this computer.",
    "sin recomprimir": "no re-encoding",
    "copia web (CPU)": "web copy (CPU)",
    "Detectando la tarjeta gráfica…": "Detecting the graphics card…",
    "Preparando…": "Preparing…",
    "Procesando": "Processing",
    "Creando copia web": "Creating web copy",
    "Uniendo": "Joining",
    "Uniendo {n} vídeos en {name}": "Joining {n} videos into {name}",
    "{verb} {n} de {total}: {name}": "{verb} {n} of {total}: {name}",
    "quedan {time} en esta": "{time} left on this one",
    "ahorrado en esta sesión: {size}": "saved this session: {size}",
    "Copia web: {size}": "Web copy: {size}",
    "Unido: {size}": "Joined: {size}",
    "Sin comprimir: {detail}": "Not compressed: {detail}",
    "convertida a MKV": "converted to MKV",
    "Pasa el ratón por «Error»": "Hover over “Error”",
    "Deteniendo… (se borra el archivo a medias, el original no se toca)":
        "Stopping… (the partial file is deleted, the original isn't touched)",
    "{n} comprimidas, {size} ahorrados": "{n} compressed, {size} saved",
    "{n} procesadas sin comprimir": "{n} processed without compressing",
    "{n} copias web creadas junto al original": "{n} web copies created next to the originals",
    "vídeo unido en {path}": "video joined into {path}",
    "Detenido: {msg}": "Stopped: {msg}",
    "Terminado: {msg}": "Done: {msg}",

    # ui/settings.py
    "Ajustes": "Settings",
    "Automático (NVIDIA → Intel → CPU)": "Automatic (NVIDIA → Intel → CPU)",
    "Automático (NVIDIA → VAAPI → Intel → CPU)": "Automatic (NVIDIA → VAAPI → Intel → CPU)",
    "Solo CPU (lento)": "CPU only (slow)",
    "Encoder": "Encoder",
    "Con qué se comprime. Si falla, prueba el siguiente.": "What compresses the video. If it fails, the next one is tried.",
    "H.265 10 bits (recomendado)": "H.265 10-bit (recommended)",
    "H.265 8 bits": "H.265 8-bit",
    "H.264 (como el script antiguo)": "H.264 (like the old script)",
    "Formato de vídeo": "Video format",
    "Medido con películas reales: H.265 10 bits pesa un tercio menos que H.264 con la misma calidad y conserva el HDR. "
    "Solo teles anteriores a ~2016 podrían no leerlo.":
        "Measured on real movies: H.265 10-bit is a third smaller than H.264 at the same quality and keeps HDR. "
        "Only TVs from before ~2016 might not play it.",
    "Calidad": "Quality",
    "Más bajo = más calidad y más peso. 26 (recomendado) es indistinguible del original en las pruebas; "
    "24 da aún más margen.":
        "Lower = better quality and bigger files. 26 (recommended) was indistinguishable from the original in tests; "
        "24 gives extra headroom.",
    "Descartar si no pesa menos": "Discard if not smaller",
    "Si la versión comprimida ocupa igual o más, se conserva el vídeo original (sí se aplican título, pistas y MKV).":
        "If the compressed version is the same size or larger, the original video is kept (title, tracks and MKV "
        "are still applied).",
    "Sí": "Yes",
    "No": "No",
    "Calidad de JPEG": "JPEG quality",
    "Más alto = más calidad y más peso. 85 (recomendado) viene del script antiguo; WebP usa 5 menos.":
        "Higher = better quality and bigger files. 85 (recommended) comes from the old script; WebP uses 5 less.",
    "Ahorro mínimo para reemplazar": "Minimum saving to replace",
    "Si la imagen comprimida no ahorra al menos esto, se deja la original. Evita degradar fotos que ya estaban "
    "comprimidas (10 %, recomendado).":
        "If the compressed image doesn't save at least this much, the original is kept. Avoids degrading photos "
        "that were already compressed (10%, recommended).",
    "General": "General",
    "Tema": "Theme",
    "Claro, oscuro o el que tenga el sistema.": "Light, dark or the system setting.",
    "Como el sistema": "Use system setting",
    "Claro": "Light",
    "Oscuro": "Dark",
    "Idioma": "Language",
    "Se aplica al reiniciar la app.": "Applies after restarting the app.",
    "Al abrir": "On startup",
    "Buscar ahora": "Check now",
    "Actualizaciones": "Updates",
    "Versión {version}. Busca en GitHub si hay una nueva; la versión instalada se actualiza sola, la portable "
    "te lleva a la descarga.":
        "Version {version}. Checks GitHub for a new one; the installed version updates itself, the portable one "
        "takes you to the download.",
    "no encontrado": "not found",
    "Historial: {path}": "History: {path}",
    "El idioma cambia al reiniciar la app.": "The language changes after restarting the app.",
    "Reiniciar ahora": "Restart now",

    # ui/updates.py
    "No se pudo consultar GitHub. Revisa la conexión.": "Couldn't reach GitHub. Check your connection.",
    "Tienes la última versión ({version}).": "You have the latest version ({version}).",
    "Hay una versión nueva: {new} (tienes {version}).": "A new version is available: {new} (you have {version}).",
    "Actualizar": "Update",
    "Ver descarga": "View download",
    "Espera a que termine la compresión para actualizar.": "Wait for compression to finish before updating.",
    "Descargando la actualización…": "Downloading the update…",
    "Descargando la actualización… {pct:.0f} %": "Downloading the update… {pct:.0f}%",

    # ui/videos.py
    "Vídeos": "Videos",
    "Carpeta de películas o series, p. ej. D:\\Películas": "Movies or series folder, e.g. D:\\Movies",
    "Elegir…": "Choose…",
    "Volver a escanear": "Scan again",
    "Todas": "All",
    "Pendientes": "Pending",
    "Comprimidas": "Compressed",
    "Con error": "Failed",
    "Orden: nombre": "Sort: name",
    "Orden: más grandes primero": "Sort: largest first",
    "Marcar pendientes": "Check pending",
    "Desmarcar todo": "Uncheck all",
    "Elige una carpeta para empezar": "Choose a folder to start",
    "Todos": "All",
    "Solo castellano": "Castilian only",
    "Ninguno": "None",
    "Comprimir vídeo": "Compress video",
    "Recomprime a H.265. Apágalo para solo convertir, limpiar o quitar pistas (rápido, sin tocar la imagen).":
        "Re-encodes to H.265. Turn it off to only convert, clean up or remove tracks (fast, the picture is untouched).",
    "Convertir a MKV": "Convert to MKV",
    "AVI, MP4, MOV… pasan a MKV.": "AVI, MP4, MOV… become MKV.",
    "Título = nombre del archivo": "Title = file name",
    "El reproductor muestra el nombre del archivo en vez de «www.…».": "The player shows the file name instead of “www.…”.",
    "Quitar publicidad de pistas": "Remove ads from tracks",
    "Borra «[www.newpct1.com][toni32]» y similares de los nombres.": "Removes “[www.newpct1.com][toni32]” and the like from names.",
    "Castellano predeterminado": "Castilian Spanish default",
    "Marca el audio en castellano (no el latino) como predeterminado.":
        "Makes the Castilian Spanish audio (not Latin American) the default.",
    "Audio:": "Audio:",
    "Qué audios se quedan. «Solo castellano» conserva también los «Español» sin precisar. "
    "Nunca se deja un vídeo sin audio.":
        "Which audio tracks to keep. “Castilian only” also keeps unspecified “Spanish” tracks. "
        "A video is never left without audio.",
    "Subtítulos:": "Subtitles:",
    "Qué subtítulos se quedan; el resto se borra del archivo.": "Which subtitles to keep; the rest are deleted from the file.",
    "Carpeta de vídeos": "Video folder",
    "Espera a que termine la compresión para volver a escanear.": "Wait for compression to finish before scanning again.",
    "Ya comprimida": "Already compressed",
    "Dolby Vision: faltan herramientas": "Dolby Vision: tools missing",
    "Dolby Vision: se conserva al comprimir": "Dolby Vision: kept when compressing",
    "Abrir en el Explorador": "Show in File Explorer",
    "Abrir carpeta": "Open folder",
    "Marcar como pendiente (volver a comprimir)": "Mark as pending (compress again)",
    "Marcar como ya comprimida (no tocar)": "Mark as already compressed (leave as is)",
    "{n} vídeos": "{n} videos",
    "Elegir pistas…": "Choose tracks…",
    "Quitar la elección de pistas": "Clear track choice",
    "Aplicar título y pistas sin comprimir": "Apply title and tracks without compressing",
    "Copia para web…": "Web copy…",
    "Unir {n} vídeos en uno…": "Join {n} videos into one…",
    "Este vídeo no tiene pistas de audio ni subtítulos.": "This video has no audio or subtitle tracks.",
    "Aplicado a {n} de {total}: el resto tiene otras pistas.": "Applied to {n} of {total}: the rest have different tracks.",
    "Copia para web": "Web copy",
    "Crea «nombre_web.mp4» (H.264, lo que acepta cualquier web) junto al original, sin tocarlo y sin metadatos. "
    "Si hace falta, baja la resolución.":
        "Creates “name_web.mp4” (H.264, accepted by any website) next to the original, without touching it and "
        "without metadata. Lowers the resolution if needed.",
    "Guardar el vídeo unido": "Save the joined video",
    "Pistas elegidas a mano": "Tracks chosen manually",
    "Marcada a mano": "Marked manually",
    "Sin ganancia (original)": "No gain (original kept)",
    "procesar sin comprimir": "process without compressing",
    "{n} marcadas para {verb} · {size}": "{n} checked to {verb} · {size}",
    "{n} vídeos · {done} ya comprimidos · {pend} pendientes": "{n} videos · {done} already compressed · {pend} pending",
    "Aplicar a marcadas": "Apply to checked",

    # ui/window.py
    "Gestor multimedia": "Media Manager",
    "Ninguno de esos archivos se puede tratar aquí.": "None of those files can be processed here.",
    "{n} archivos son de otro tipo y se han dejado fuera.": "{n} files are of another type and were left out.",
    "Espera a que termine el trabajo en curso.": "Wait for the current job to finish.",
    "¿Detener el trabajo en curso?": "Stop the current job?",
    "Hay archivos procesándose. Si cierras, se borra el archivo a medias y el original queda intacto.":
        "Files are being processed. If you close, the partial file is deleted and the original stays untouched.",
    "Cerrar": "Close",
    "Seguir trabajando": "Keep working",
    # core/audio.py, ui/audio_page.py
    "No tiene pista de audio.": "It has no audio track.",
    "La salida no tiene audio.": "The output has no audio.",
    "La duración de la salida no coincide con la del original.": "The output's duration doesn't match the original's.",
    "FLAC (sin pérdida)": "FLAC (lossless)",
    "Convertir (crea un archivo nuevo)": "Convert (creates a new file)",
    "Comprimir sin pérdida (reemplaza)": "Compress lossless (replaces)",
    "32 kbps (voz)": "32 kbps (voice)",
    "Compresión máxima": "Maximum compression",
    "Compresión normal": "Normal compression",
    "Formato": "Format",
    "{codec} · sin pérdida": "{codec} · lossless",
    "Carpeta de audios, o elige archivos sueltos": "Audio folder, or pick individual files",
    "Carpeta de audios": "Audio folder",
    "Audios…": "Audio files…",
    "Modo:": "Mode:",
    "Convertir deja el original y crea otro archivo al lado (si el nombre existe, añade «(1)»). Comprimir solo toca "
    "FLAC, WAV, AIFF y ALAC: los reemplaza tras comprobar el resultado; los que ya tienen pérdida se saltan.":
        "Convert keeps the original and creates another file next to it (if the name exists, it adds “(1)”). "
        "Compress only touches FLAC, WAV, AIFF and ALAC: it replaces them after checking the result; files that "
        "are already lossy are skipped.",
    "Formato:": "Format:",
    "MP3 lo reproduce todo. Opus suele ocupar menos con calidad parecida, pero no guarda carátulas.":
        "MP3 plays everywhere. Opus is usually smaller at similar quality, but it doesn't keep cover art.",
    "Calidad:": "Quality:",
    "Valores de partida habituales, sin mediciones propias. Más kbps = más calidad y más peso.":
        "Common starting values, not measured by this app. More kbps = more quality and larger files.",
    "Escribe como título el nombre del archivo, sin la extensión.":
        "Writes the file name, without the extension, as the title.",
    "Quitar publicidad de etiquetas": "Remove ads from tags",
    "Quita textos tipo «[www.web.com]» del título, el artista y el álbum.":
        "Removes text like “[www.web.com]” from the title, artist and album.",
    "Reducir carátulas a 1000 px": "Shrink cover art to 1000 px",
    "Las carátulas más grandes se reducen sin deformarse; ahorran espacio y los reproductores las muestran igual.":
        "Larger covers are scaled down without distortion; they take less space and players show them the same.",
    "Elige una carpeta o unos audios": "Choose a folder or some audio files",
    "Audios": "Audio files",
    "Audios ({exts})": "Audio files ({exts})",
    "Ya tiene pérdida (sin cambios)": "Already lossy (no changes)",
    "Ya está en ese formato (sin cambios)": "Already in that format (no changes)",
    "{name} es un enlace a otro archivo; no se sobrescribe.": "{name} is a link to another file; it is not overwritten.",
    "Demasiado grande para abrirla: {mp} megapíxeles (máximo {max}).": "Too large to open: {mp} megapixels (maximum {max}).",
    "No ahorra espacio (sin cambios)": "Saves no space (no changes)",
    "sin carátula (Opus no la guarda)": "no cover art (Opus doesn't keep it)",
    "Audio terminado: {size} ahorrados": "Audio done: {size} saved",
    "Audio terminado: {n} archivos creados": "Audio done: {n} files created",
    "convertir": "convert",
    "{n} de {total} marcados para {verb} · {size}": "{n} of {total} checked to {verb} · {size}",
    "Convertir marcados": "Convert checked",
    "Comprimir marcados": "Compress checked",
    "{label} (recomendado)": "{label} (recommended)",
    "Procesando…": "Processing…",
    "Procesando… {pct} %": "Processing… {pct}%",
    "Detenido (original intacto)": "Stopped (original untouched)",
    "Creado {name} · {size}": "Created {name} · {size}",
    # core/animations.py, ui/animations_page.py
    "No se puede leer la animación.": "Can't read the animation.",
    "Convirtiendo a {w}x{h}, {fps} fps…": "Converting to {w}x{h}, {fps} fps…",
    "No cabe en {size} ni a {side} px y {fps} fps.": "Doesn't fit in {size} even at {side} px and {fps} fps.",
    "WebP animado": "Animated WebP",
    "Original": "Original",
    "{seconds} s · {frames} fotogramas": "{seconds} s · {frames} frames",
    "Detenida": "Stopped",
    "Animaciones": "Animations",
    "Carpeta de GIF, stickers o clips, o elige archivos sueltos":
        "Folder of GIFs, stickers or clips, or pick individual files",
    "Carpeta de animaciones": "Animation folder",
    "Animaciones…": "Animations…",
    "Convertir a:": "Convert to:",
    "Se crea un archivo nuevo junto al original, que no se toca. GIF: el que se ve en todas partes. WebP animado: "
    "stickers de WhatsApp y Telegram. MP4: el más ligero, sin transparencia. WebM: ligero y con transparencia.":
        "A new file is created next to the original, which is left untouched. GIF: plays everywhere. Animated WebP: "
        "WhatsApp and Telegram stickers. MP4: the smallest, without transparency. WebM: small, with transparency.",
    "Quitar transparencia": "Remove transparency",
    "Pone la animación sobre un color de fondo. MP4 no admite transparencia: siempre usa este color.":
        "Puts the animation on a background color. MP4 has no transparency: it always uses this color.",
    "Color de fondo": "Background color",
    "Tamaño máximo:": "Maximum size:",
    "Lado más largo. Las más grandes se reducen sin deformarse; las más pequeñas no se agrandan.":
        "Longest side. Larger ones are scaled down without distortion; smaller ones are not enlarged.",
    "FPS máximo:": "Maximum FPS:",
    "Menos fotogramas por segundo: archivo más pequeño y movimiento menos fluido. Nunca se suben.":
        "Fewer frames per second: smaller file and less fluid motion. They are never raised.",
    "Si no cabe, baja los fps y el tamaño hasta que quepa. Si ni a 128 px y 10 fps cabe, la fila queda con error y "
    "no se crea nada.":
        "If it doesn't fit, it lowers the fps and size until it does. If it doesn't fit even at 128 px and 10 fps, "
        "the row shows an error and nothing is created.",
    "Elige una carpeta o unas animaciones": "Choose a folder or some animations",
    "Convertir marcadas": "Convert checked",
    "Animaciones ({exts})": "Animations ({exts})",
    "{n} de {total} marcadas · {size}": "{n} of {total} checked · {size}",
    "Convirtiendo…": "Converting…",
    "Animaciones terminadas: {n} creadas": "Animations done: {n} created",
}
