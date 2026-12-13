[English](CHANGELOG.md) · Español

# Registro de cambios

# 2.1.0
- Junto al título de cada página se ve el espacio ahorrado desde que usas la app; al pasar el ratón, separado en vídeos, imágenes y audio. Cuenta lo que se reemplaza por un archivo más pequeño (las copias web y las conversiones a un archivo nuevo no ahorran) y no baja si quitas un vídeo del historial. Empieza con lo que ya ahorraron los vídeos del historial

# 2.0.1
- El repositorio pasa a llamarse Gestor-multimedia. La app busca las actualizaciones ahí, y el instalador y el README enlazan a él. Los enlaces con el nombre antiguo siguen redirigiendo

# 2.0.0
- La app pasa a llamarse «Gestor multimedia», porque además de comprimir trata imágenes y pistas. Estrena icono «GM». El historial y los ajustes pasan solos a la nueva carpeta de datos al abrirla, y el instalador de Linux quita la entrada antigua «Compresor de vídeo»
- Nueva página «Imágenes»: comprime fotos JPEG, PNG, WebP y TIFF hasta la resolución máxima que elijas (de 720p a 8K, u original), conservando los datos EXIF, el perfil de color y la fecha del archivo. Una foto solo se reemplaza si ahorra al menos un 10 % (ajustable), así que comprimirla dos veces no la degrada
- «Para web, como máximo N MB» en imágenes: crea `nombre_web.jpg` (o `.png` si tiene transparencia) que cabe en el tamaño que pide una web, como 2 MB para un avatar. La original no se toca y la copia no lleva datos EXIF, que pueden incluir tu ubicación
- «Copia para web…» en el menú del botón derecho de un vídeo: crea `nombre_web.mp4` (H.264, lo admite cualquier web) que cabe en el tamaño que escribas, bajando la resolución si hace falta
- «Unir N vídeos en uno…» en el menú del botón derecho con varios vídeos seleccionados: los une por orden de nombre (1-, 2-, … 10-) en un MP4 con la resolución del primero; los clips sin sonido llevan silencio
- Arrastra archivos o una carpeta a la ventana para tratarlos sin elegir carpeta. Cada archivo va a su página (un GIF a Animaciones, un `.ogg` a Audio); si encaja en la página abierta, se queda en ella
- Nueva barra de acciones en la página Vídeos, que se recuerda entre sesiones: «Comprimir vídeo», «Convertir a MKV», «Título = nombre del archivo», «Quitar publicidad de pistas», «Castellano predeterminado», y qué audios («Todos», «Solo español», «Solo castellano») y subtítulos («Todos», «Solo español», «Ninguno») se quedan
- Con «Comprimir vídeo» apagado solo se convierte a MKV, se limpian títulos y nombres de pista y se quitan o reordenan pistas, copiando el vídeo tal cual (segundos en vez de minutos). También sirve con vídeos ya comprimidos
- «Elegir pistas…» en el menú del botón derecho: marca los audios y subtítulos que se quedan y ordénalos arrastrando o con Alt+↑ / Alt+↓; el primer audio pasa a ser el predeterminado. Los botones «Solo español» y «Castellano primero» lo hacen de un clic. Cada pista indica si es castellano, latino o español sin precisar. Con varios capítulos seleccionados, la elección se aplica a todos los que tienen las mismas pistas
- Un vídeo nunca se queda sin audio, y antes de reemplazar el original se comprueba que el resultado tiene exactamente las pistas elegidas
- Si comprimir no reduce el tamaño, se aplican igualmente el título, las pistas y el paso a MKV sin recomprimir
- «Importar del script antiguo…» en Historial lee también `comprimir.json` y el `multimediaUtils.json` más nuevo; las fotos que aparecen ahí no entran en el historial de vídeos
- La ventana se ve como una app de Windows 11: el fondo toma el color del escritorio (Mica Alt) y las tarjetas y tablas destacan sobre él. En ventanas estrechas, Audio y Subtítulos bajan juntos de línea y la columna del título conserva su ancho
- Nueva página «Audio»: convierte a MP3, M4A (AAC), Opus o FLAC en un archivo nuevo junto al original (por ejemplo, las notas de voz `.ogg` de WhatsApp), saltándose los que ya están en ese formato, o comprime FLAC, WAV, AIFF y ALAC y los reemplaza tras comprobar el resultado. Conserva etiquetas y carátula; puede poner el nombre del archivo como título, quitar publicidad de las etiquetas y reducir las carátulas a 1000 px
- Nueva página «Animaciones»: convierte GIF, stickers WebP y PNG animados y clips cortos a GIF, WebP animado, MP4 o WebM en un archivo nuevo, con opciones para quitar la transparencia, limitar tamaño y fps y caber en N MB
- Cerrar la app mientras se procesan imágenes, audios o animaciones ahora pregunta antes y detiene el trabajo, sin tocar los originales
- Ajustes: calidad de JPEG y ahorro mínimo de las imágenes, tema (Sistema, Claro, Oscuro) e idioma (español o inglés)
- La app busca una versión nueva en GitHub al abrirse (se puede apagar) y con «Buscar ahora» en Ajustes. La versión instalada descarga la actualización, comprueba su SHA-256 y la instala; la portable abre la página de descarga
- Línea de comandos: `gestor-multimedia videos|images|join …` con las mismas opciones que la ventana (`gestor-multimedia-cli.exe` en Windows). Ejecútalo con `--help` para ver ejemplos
- Instalador de Windows `gestor-multimedia-X.Y.Z-windows-x64-setup.exe` (para el usuario actual, sin permisos de administrador). El acceso del menú Inicio se llama «Gestor multimedia» o «Media Manager» según el idioma del instalador. Las descargas zip y tar.gz pasan a llamarse `…-portable`
- README, guía de uso y registro de cambios en inglés y en español

# 1.0.1
- Icono «CV» redibujado para que las letras se lean en tamaños pequeños

# 1.0.0
- Primera versión: comprime películas y series a H.265 10 bits con la gráfica (NVIDIA, Intel, VAAPI) o la CPU, conservando todos los audios, subtítulos, capítulos y adjuntos, el HDR10 y el Dolby Vision perfil 8
- Historial para no comprimir nunca un vídeo dos veces, título con el nombre del archivo, publicidad quitada de los nombres de pista y castellano como audio predeterminado
