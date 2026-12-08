"""Punto de entrada exclusivo de la instalación independiente 1.09f independiente.

Usa un archivo de configuración exclusivo de 1.09f independiente. En el primer inicio conserva únicamente
la carpeta local «Modelos» y establece la carpeta Imágenes estándar de Windows como punto de partida.
Las elecciones realizadas posteriormente se guardan solo para esta instalación.
"""
import os
from pathlib import Path
import sys

# Cada instalación guarda sus ajustes en su propia carpeta. No usa archivos
# ocultos del perfil de Windows, así borrar la carpeta de la app elimina
# también su configuración y evita recuperar preferencias antiguas.
if getattr(sys, "frozen", False):
    _installation_dir = Path(sys.executable).resolve().parent
else:
    _installation_dir = Path(__file__).resolve().parent
_config_path = (_installation_dir / "Cambiador_1.09f_configuracion.json").resolve()
os.environ["CAMBIADOR_CONFIG_FILE"] = str(_config_path)
os.environ["CAMBIADOR_INDEPENDIENTE_LIMPIO"] = "1"

# En el paquete PyInstaller --onedir, las dependencias de terceros viven en
# _internal, pero los módulos propios se distribuyen externamente junto al EXE.
# Añadir explícitamente la raíz de instalación permite importar «cambiador»
# sin incrustarlo en el ejecutable y mantiene su actualización modular.
_installation_dir_text = str(_installation_dir)
if _installation_dir_text not in sys.path:
    sys.path.insert(0, _installation_dir_text)

import app


if __name__ == "__main__":
    try:
        application = app.App()
        application.report_callback_exception = app._report_startup_error
        application.mainloop()
    except Exception:
        app._report_startup_error(*sys.exc_info())
