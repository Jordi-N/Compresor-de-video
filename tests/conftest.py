import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# las pruebas nunca tocan la carpeta de datos real (store migra carpetas antiguas al importarse)
_DATA = tempfile.mkdtemp(prefix="gm-tests-")
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"] = _DATA

# las pruebas no dependen del idioma del equipo ni de los ajustes del usuario: siempre en español
import app.i18n
app.i18n.LANG = "es"
