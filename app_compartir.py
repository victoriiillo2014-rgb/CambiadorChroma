"""Punto de entrada para el paquete destinado a compartir.

A diferencia de la instalación independiente del propietario, esta copia
muestra el asistente completo en el primer arranque de cada carpeta instalada.
"""
import sys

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
