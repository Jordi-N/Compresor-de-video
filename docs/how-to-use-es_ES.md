[English](how-to-use.md) · Español

# Cómo usar Gestor multimedia

La app tiene seis páginas en la barra de la izquierda: **Vídeos**, **Imágenes**, **Audio**, **Animaciones**, **Historial** y, abajo, **Ajustes**.

## Comprimir una carpeta de películas o series

1. En **Vídeos**, pulsa *Elegir…* y elige la carpeta (o pega la ruta y pulsa Intro). Con *Subcarpetas* encendido entra también en las subcarpetas.
2. Revisa la barra de acciones (está explicada en el apartado siguiente). Por defecto comprime, convierte a MKV, pone el nombre del archivo como título, quita la publicidad de las pistas y pone el castellano como audio predeterminado.
3. Marca los vídeos que quieras. *Marcar pendientes* marca todos los que no se han comprimido aún; *Desmarcar todo* quita las marcas.
4. Pulsa *Comprimir marcadas*.

Cada fila muestra su progreso y el tiempo que le queda; abajo se ven el total y lo que llevas ahorrado. El equipo no se suspende mientras trabaja. *Detener* borra el archivo a medias y deja el original intacto.

Un vídeo comprimido pasa al **Historial** y no se vuelve a comprimir aunque escanees de nuevo. Si una película da error, pasa el ratón por *Error* para ver el motivo.

Los filtros *Todas*, *Pendientes*, *Comprimidas* y *Con error* muestran solo esas filas. *Orden: más grandes primero* sirve para empezar por las que más ahorran.

## Arrastrar archivos a la ventana

Para tratar un archivo suelto o unos pocos, arrástralos a la ventana desde el explorador. Cada uno se abre en la página que lo trata: una película en **Vídeos**, una foto en **Imágenes**, un `.ogg` en **Audio**, un GIF o un sticker en **Animaciones**. Si la página abierta acepta alguno, se quedan en ella; los de otro tipo se dejan fuera y un aviso dice cuántos. Una carpeta arrastrada se abre en la página en la que estás.

## Elegir qué se hace: la barra de acciones

| Acción | Qué hace |
|---|---|
| *Comprimir vídeo* | Recodifica a H.265. Apágala para hacer solo lo demás copiando el vídeo tal cual, en segundos. |
| *Convertir a MKV* | AVI, MP4, MOV… se guardan como MKV. |
| *Título = nombre del archivo* | El reproductor muestra el nombre del archivo en vez de títulos como «www.…». |
| *Quitar publicidad de pistas* | Borra «[www.newpct1.com][toni32]» y similares de los nombres de audio y subtítulos. |
| *Castellano predeterminado* | Marca el audio en castellano (no el latino) como predeterminado. |
| *Audio* | *Todos*, *Solo español* (castellano y latino) o *Solo castellano*. Las pistas que no entran se borran del archivo. |
| *Subtítulos* | *Todos*, *Solo español* o *Ninguno*. |

Las elecciones se recuerdan para la próxima vez.

Un vídeo nunca se queda sin audio: si el filtro no deja ninguno (por ejemplo, *Solo castellano* en una película solo en inglés), se conservan todos los audios.

Algunos archivos marcan como «Español» una pista que en realidad es latina. Esas pistas se muestran como *Español (¿castellano o latino?)* y *Solo castellano* las conserva para no perder el castellano por error.

## Limpiar o convertir sin comprimir

Para convertir a MKV, limpiar títulos o quitar pistas sin tocar la imagen:

1. Apaga *Comprimir vídeo*. El botón pasa a ser *Aplicar a marcadas*.
2. Marca los vídeos. Esta vez también puedes marcar los ya comprimidos.
3. Pulsa *Aplicar a marcadas*.

Para unos pocos vídeos sin cambiar la barra, selecciónalos, haz clic derecho y elige *Aplicar título y pistas sin comprimir*.

## Elegir las pistas de un vídeo o de una serie

1. Haz clic derecho en el vídeo y elige *Elegir pistas…*. Si seleccionas varios capítulos antes, la elección se aplica a todos los que tienen las mismas pistas.
2. Marca las pistas que se quedan; las desmarcadas se borrarán.
3. Ordénalas arrastrando o con los botones ↑ ↓ (o Alt+↑ / Alt+↓). El primer audio marcado será el predeterminado y lo indica la lista con *Predeterminada —*.
4. Atajos: *Solo español* deja solo las pistas en español; *Castellano primero* sube el castellano al primer puesto; *Restablecer* vuelve a dejarlas todas.
5. Pulsa *Aplicar*. La fila muestra *Pistas elegidas a mano*.
6. Pulsa *Comprimir marcadas* o *Aplicar a marcadas*.

Para descartar la elección, haz clic derecho y elige *Quitar la elección de pistas*.

## Crear una copia pequeña de un vídeo para una web

1. Haz clic derecho en el vídeo y elige *Copia para web…*.
2. Escribe el tamaño máximo en MB (por ejemplo 25 para un correo) y pulsa *Crear copia*.

Se crea `nombre_web.mp4` junto al original, en H.264, sin metadatos. Si el tamaño no da para la resolución original, se baja a 720p, 480p… Un vídeo demasiado largo para ese tamaño da error en vez de quedar irreconocible.

## Unir varios vídeos

1. Selecciona los vídeos con Ctrl o Mayús.
2. Haz clic derecho y elige *Unir N vídeos en uno…*.
3. Elige dónde guardar el MP4.

Se unen por orden de nombre, con los números como números (2- va antes que 10-). Todos se ajustan a la resolución del primero, con bandas negras si no encajan, y al fps más alto. Los clips sin sonido llevan silencio.

## Comprimir fotos

1. En **Imágenes**, pulsa *Carpeta…* o *Imágenes…* para elegir fotos sueltas.
2. Elige la *Resolución máxima*. Las fotos más grandes se reducen sin deformarse; las verticales se comparan girando el tamaño.
3. Pulsa *Comprimir marcadas*.

La foto se reemplaza conservando EXIF, perfil de color y fecha. Si no ahorra al menos el 10 % (se cambia en **Ajustes**), se deja como estaba: así comprimirla dos veces no la degrada.

## Reducir una foto para una web (por ejemplo, un avatar de 2 MB)

1. En **Imágenes**, elige la foto con *Imágenes…*.
2. Marca *Para web, como máximo* y escribe el tamaño, por ejemplo 2 MB.
3. Pulsa *Crear copias web*.

Se crea `nombre_web.jpg` junto a la original, que no se toca. Primero baja la calidad y, si no basta, la resolución. La copia no lleva datos EXIF, que pueden incluir la ubicación de la foto. Las imágenes con transparencia salen en PNG.

## Convertir audios (por ejemplo, notas de voz de WhatsApp)

1. En **Audio**, pulsa *Carpeta…*, o *Audios…* para elegir archivos sueltos.
2. Deja el *Modo* en *Convertir (crea un archivo nuevo)* y elige el *Formato*: MP3 se oye en todas partes; Opus ocupa menos pero no guarda la carátula.
3. Pulsa *Convertir marcados*.

Se crea `nombre.mp3` (o el formato elegido) junto al original, que no se toca. Si ese nombre ya existe, añade «(1)». Un archivo que ya está en el formato elegido (un MP3 a MP3) se salta, porque saldría igual. Se conservan las etiquetas y la carátula. Con *Título = nombre del archivo*, *Quitar publicidad de etiquetas* y *Reducir carátulas a 1000 px* también limpias el archivo nuevo.

## Comprimir música sin pérdida

1. En **Audio**, pon el *Modo* en *Comprimir sin pérdida (reemplaza)*.
2. Elige *Formato* y *Calidad*, por ejemplo MP3 VBR V2.
3. Pulsa *Comprimir marcados*.

Solo se comprimen FLAC, WAV, AIFF y ALAC. Cada uno se reemplaza tras comprobar que el nuevo se lee, dura lo mismo y pesa menos; la fecha del archivo se conserva. Los MP3, AAC y demás formatos con pérdida se saltan con *Ya tiene pérdida (sin cambios)*, porque recomprimirlos empeora el sonido.

## Convertir animaciones y stickers

1. En **Animaciones**, pulsa *Carpeta…*, o *Animaciones…* para elegir archivos sueltos. Se listan GIF, WebP y PNG animados y clips cortos MP4 o WebM; las imágenes fijas no.
2. Elige *Convertir a*: GIF se ve en todas partes, WebP animado es el formato de los stickers de WhatsApp y Telegram, MP4 es el que menos ocupa y WebM ocupa poco y conserva la transparencia.
3. Opcional: *Quitar transparencia* la pone sobre el color que elijas (MP4 usa siempre ese color). *Tamaño máximo* y *FPS máximo* la hacen más pequeña.
4. Opcional: marca *Para web, como máximo* y escribe el tamaño; baja los fps y el tamaño hasta que quepa, o da error si no lo consigue.
5. Pulsa *Convertir marcadas*.

Se crea el archivo nuevo junto al original, que no se toca. Si ese nombre ya existe, añade «(1)».

## Ajustes

- **Vídeo**: encoder, formato (H.265 10 bits, H.265 8 bits o H.264), calidad (26 recomendado; más bajo, más calidad y más peso) y si se descarta la versión comprimida cuando no pesa menos.
- **Imágenes**: calidad de JPEG (85 recomendado) y ahorro mínimo para reemplazar (10 %).
- **General**: tema, idioma (se aplica al reiniciar; *Reiniciar ahora* lo hace) y actualizaciones.

## Actualizar

La app busca una versión nueva al abrirse y con *Buscar ahora* en **Ajustes › Actualizaciones**. Si la hay, aparece un aviso arriba a la derecha:

- Versión instalada: pulsa *Actualizar*. Descarga el instalador, comprueba su SHA-256, se cierra, se instala y vuelve a abrirse.
- Versión portable: pulsa *Ver descarga* y baja el nuevo zip o tar.gz.

## Línea de comandos

```sh
gestor-multimedia videos "D:\Series\Loki" -r --no-compress --audio spanish --subs none
gestor-multimedia images "C:\Fotos" -r --max-res 1080p
gestor-multimedia images "C:\Fotos\avatar.png" --web 2
gestor-multimedia videos "C:\Vídeos\clip.mp4" --web 25
gestor-multimedia join "C:\Vídeos\viaje"
```

Usa los ajustes guardados por la app; las opciones los sustituyen solo en esa ejecución. Los vídeos comprimidos se apuntan en el mismo historial. En Windows es `gestor-multimedia-cli.exe`, en la carpeta donde se instaló. `gestor-multimedia videos --help` muestra todas las opciones.
