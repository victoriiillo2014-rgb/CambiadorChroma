"""Rutas locales, paquetes de modelos y preferencias de interfaz."""
import json
from datetime import datetime
from pathlib import Path

from .constantes import CONFIG_FILE, CHECK_OPTIONS

def app_folder():
    """Carpeta del EXE o, si se ejecuta desde Python, carpeta de app.py."""
    import sys
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def create_model_package():
    """Crea Modelos/fecha_hora junto al programa, sin sobrescribir paquetes."""
    models_dir = app_folder() / "Modelos"
    models_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    package_dir = models_dir / stamp
    counter = 2
    while package_dir.exists():
        package_dir = models_dir / f"{stamp}_{counter}"
        counter += 1
    package_dir.mkdir(parents=True, exist_ok=False)
    return package_dir


def load_config():
    """Carga las opciones de trabajo y las casillas iniciales; ignora claves antiguas."""
    defaults = {key: key != "hombros" for key, _label in CHECK_OPTIONS}
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        stored_defaults = data.get("ajustes_iniciales", {})
        defaults.update({key: bool(stored_defaults.get(key, value)) for key, value in defaults.items()})
        clean = {
            "ajustes": data.get("ajustes", {}),
            "ajustes_iniciales": defaults,
        }
        # Conserva solo las preferencias reconocidas por la aplicación.
        CONFIG_FILE.write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
        return clean
    except Exception:
        return {"ajustes": {}, "ajustes_iniciales": defaults}


def save_config(cfg):
    """Guarda preferencias de trabajo y casillas iniciales, nunca credenciales."""
    try:
        CONFIG_FILE.write_text(
            json.dumps({
                "ajustes": cfg.get("ajustes", {}),
                "ajustes_iniciales": cfg.get("ajustes_iniciales", {}),
            }, ensure_ascii=False),
            encoding="utf-8",
        )
    except Exception:
        pass
