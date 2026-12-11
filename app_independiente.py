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
# En el paquete PyInstaller --onedir, los módulos propios se distribuyen
# externamente junto al EXE; añadir la raíz antes de importar «cambiador»
# permite leer la versión centralizada y mantener la actualización modular.
_installation_dir_text = str(_installation_dir)
if _installation_dir_text not in sys.path:
    sys.path.insert(0, _installation_dir_text)

from cambiador.version import APP_VERSION, VERSION_TAG
# La versión y su etiqueta proceden del módulo común; el nombre del archivo
# de preferencias cambia automáticamente al cambiar la versión de la app.
_config_path = (_installation_dir / "Configuración" / f"Cambiador_{VERSION_TAG}_configuracion.json").resolve()
os.environ["CAMBIADOR_CONFIG_FILE"] = str(_config_path)
os.environ["CAMBIADOR_APP_VERSION"] = APP_VERSION
os.environ["CAMBIADOR_INDEPENDIENTE_LIMPIO"] = "1"

# Modo auxiliar: este segundo proceso solo mantiene viva la animación.
if len(sys.argv) > 1 and sys.argv[1] == "--cambiador-splash":
    from cambiador.pantalla_carga import run_splash
    run_splash(sys.argv[2] if len(sys.argv) > 2 else "")
    raise SystemExit(0)

os.environ["CAMBIADOR_START_HIDDEN"] = "1"
import app


def _launch_splash():
    marker = None
    try:
        fd, marker = tempfile.mkstemp(prefix="cambiador_splash_", suffix=".ready")
        os.close(fd)
        os.unlink(marker)
        if getattr(sys, "frozen", False):
            command = [sys.executable, "--cambiador-splash", marker]
        else:
            command = [sys.executable, str(Path(__file__).resolve()),
                       "--cambiador-splash", marker]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        subprocess.Popen(command, close_fds=True, creationflags=flags)
        return marker
    except Exception:
        if marker:
            try:
                Path(marker).unlink(missing_ok=True)
            except OSError:
                pass
        return None


_splash_close_requested = False


def _signal_splash_ready(marker):
    """Avisa a VickIA de que la interfaz está construida y lista para salir."""
    global _splash_close_requested
    if marker and not _splash_close_requested:
        try:
            Path(marker).write_text("ready", encoding="utf-8")
            _splash_close_requested = True
        except OSError:
            pass


def _show_after_splash(application, marker, attempts=0):
    """Espera a que la precarga se retire antes de mostrar la ventana principal."""
    if not marker or not Path(marker).exists() or attempts >= 150:
        # Si el proceso auxiliar de la animación no arrancara, nunca dejar
        # la aplicación invisible: mostrarla tras un tiempo de seguridad.
        application.show_main_window()
        return
    application.after(80, lambda: _show_after_splash(application, marker, attempts + 1))


if __name__ == "__main__":
    marker = _launch_splash()
    try:
        application = app.App()
        application.report_callback_exception = app._report_startup_error
        # La pantalla principal no se muestra todavía: primero VickIA anuncia que
        # ya está lista y se retira la pantalla de precarga.
        _signal_splash_ready(marker)
        application.after(80, lambda: _show_after_splash(application, marker))
        application.mainloop()
    except Exception:
        _signal_splash_ready(marker)
        app._report_startup_error(*sys.exc_info())
    finally:
        _signal_splash_ready(marker)
