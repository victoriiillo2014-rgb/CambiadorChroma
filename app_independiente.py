"""Punto de entrada exclusivo de la instalación independiente 1.09c independiente.

Usa un archivo de configuración exclusivo de 1.09c independiente. En el primer inicio conserva únicamente
la carpeta local «Modelos» y establece la carpeta Imágenes estándar de Windows como punto de partida.
Las elecciones realizadas posteriormente se guardan solo para esta instalación.
"""
import os
from pathlib import Path
import sys

os.environ.setdefault(
    "CAMBIADOR_CONFIG_FILE",
    str(Path.home() / ".cambiador_109b_independiente.json"),
)
os.environ["CAMBIADOR_INDEPENDIENTE_LIMPIO"] = "1"

import app


if __name__ == "__main__":
    try:
        application = app.App()
        application.report_callback_exception = app._report_startup_error
        application.mainloop()
    except Exception:
        app._report_startup_error(*sys.exc_info())
