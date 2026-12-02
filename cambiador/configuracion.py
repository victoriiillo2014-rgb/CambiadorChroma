"""Rutas locales, paquetes de modelos y preferencias de interfaz."""
import json
from datetime import datetime
from pathlib import Path

from .constantes import CONFIG_FILE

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
    """Recupera solo los ajustes visuales; ignora cualquier antigua clave/API."""
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        clean = {"ajustes": data.get("ajustes", {})}
        # Migra el archivo antiguo y elimina del disco claves y modelos guardados.
        CONFIG_FILE.write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
        return clean
    except Exception:
        return {"ajustes": {}}


def save_config(cfg):
    """Guarda exclusivamente preferencias de la interfaz, nunca credenciales."""
    try:
        CONFIG_FILE.write_text(
            json.dumps({"ajustes": cfg.get("ajustes", {})}, ensure_ascii=False),
            encoding="utf-8",
        )
    except Exception:
        pass
