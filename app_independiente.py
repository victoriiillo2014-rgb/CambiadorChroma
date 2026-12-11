"""Punto de entrada de la instalación independiente Cambiador."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

# Cada instalación guarda sus ajustes en su propia carpeta. No usa archivos
# ocultos del perfil de Windows, así borrar la carpeta de la app elimina
# también su configuración y evita recuperar preferencias antiguas.
if getattr(sys, "frozen", False):
    _installation_dir = Path(sys.executable).resolve().parent
else:
    _installation_dir = Path(__file__).resolve().parent
_installation_dir_text = str(_installation_dir)
if _installation_dir_text not in sys.path:
    sys.path.insert(0, _installation_dir_text)

from cambiador.version import APP_VERSION, VERSION_TAG
_config_path = (_installation_dir / "Configuración" / f"Cambiador_{VERSION_TAG}_configuracion.json").resolve()
os.environ["CAMBIADOR_CONFIG_FILE"] = str(_config_path)
os.environ["CAMBIADOR_APP_VERSION"] = APP_VERSION
os.environ["CAMBIADOR_INDEPENDIENTE_LIMPIO"] = "1"

# El proceso auxiliar muestra el GIF en su propio bucle Tkinter. Así sigue
# animándose aunque App() tarde en construir la interfaz principal.
if len(sys.argv) > 1 and sys.argv[1] == "--cambiador-splash":
    from cambiador.pantalla_carga import run_splash
    run_splash(sys.argv[2] if len(sys.argv) > 2 else "")
    raise SystemExit(0)

os.environ["CAMBIADOR_START_HIDDEN"] = "1"
_splash_marker = None
_splash_process = None
try:
    _fd, _splash_marker = tempfile.mkstemp(prefix="cambiador_splash_", suffix=".ready")
    os.close(_fd)
    os.unlink(_splash_marker)
    if getattr(sys, "frozen", False):
        _command = [sys.executable, "--cambiador-splash", _splash_marker]
    else:
        _command = [sys.executable, str(Path(__file__).resolve()),
                    "--cambiador-splash", _splash_marker]
    _creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    _splash_process = subprocess.Popen(
        _command, close_fds=True, creationflags=_creationflags
    )
except Exception:
    # Si el proceso visual no pudiera arrancar, Cambiador debe seguir abriendo.
    _splash_process = None

import app


def _close_splash():
    global _splash_marker
    if _splash_marker:
        try:
            Path(_splash_marker).touch(exist_ok=True)
        except OSError:
            pass
        _splash_marker = None


if __name__ == "__main__":
    try:
        application = app.App()
        application.report_callback_exception = app._report_startup_error
        _close_splash()
        application.mainloop()
    except Exception:
        _close_splash()
        app._report_startup_error(*sys.exc_info())
    finally:
        _close_splash()
