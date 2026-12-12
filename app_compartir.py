"""Punto de entrada para el paquete destinado a compartir en 1.10g2C.

Conserva el asistente de primer arranque y una configuración separada.
"""
import os
import sys
from pathlib import Path

os.environ["CAMBIADOR_APP_VERSION"] = "1.10g2C compartir"
os.environ["CAMBIADOR_START_HIDDEN"] = "0"
os.environ.setdefault(
    "CAMBIADOR_CONFIG_FILE",
    str(Path.home() / ".cambiador_chroma_110g2C_compartir.json"),
)

import app
from cambiador.bienvenida import show_first_run


if __name__ == "__main__":
    try:
        application = app.App()
        application.report_callback_exception = app._report_startup_error
        show_first_run(application)
        application.mainloop()
    except Exception:
        app._report_startup_error(*sys.exc_info())
