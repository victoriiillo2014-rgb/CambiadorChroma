"""Regresión de la distribución y opciones de escena de Cambiador 1.10."""
from pathlib import Path
import os

source = Path("app.py").read_text(encoding="utf-8")
constants = Path("cambiador/constantes.py").read_text(encoding="utf-8")

assert 'APP_VERSION se importa desde cambiador.constantes' in source
assert 'from .version import APP_VERSION as _DEFAULT_APP_VERSION' in constants
assert 'APP_VERSION = os.environ.get("CAMBIADOR_APP_VERSION", _DEFAULT_APP_VERSION)' in constants
assert 'scene_frame.grid(row=5' in source
assert 'details.grid(row=6' in source
assert 'extra_f.grid(row=7' in source
assert 'Referencia POSE: automática al subir una fotografía' in source
assert 'text="Usar referencia de pose"' not in source
assert 'text="Conservar personas de la escena"' in source
assert 'text="Conservar detalles estéticos de la escena"' in source
assert 'def save_scene_settings(self):' in source
assert 'def update_scene_controls(self):' in source
assert 'def open_bitacora(self):' in source
assert 'command=self.open_bitacora' in source
assert 'def update_hair_compatibility_notice(self):' in source
assert 'self.bangs_var, self.hairstyle_var, self.hair_length_var' in source
assert 'self.hair_compatibility_notice.grid_remove()' in source
assert 'SLOTS = [' in constants
print("OK: orden de bloques, integración de escena, Bitácora y aviso de pelo")
