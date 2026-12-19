"""Rutas locales, paquetes de modelos/prompts y preferencias de interfaz.

La distribución independiente gestiona una única carpeta fija Modelos_Prompts.
"""
import json
import os
from datetime import datetime
from pathlib import Path

from .constantes import CONFIG_FILE, CHECK_DEFAULTS, BODY_ADJUSTMENT_DEFAULTS


def app_folder():
    """Carpeta del EXE o, si se ejecuta desde Python, carpeta de app.py."""
    import sys
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def windows_pictures_directory():
    """Devuelve Imágenes local del perfil, sin usar carpetas redirigidas a OneDrive."""
    home = Path.home()
    candidates = (home / "Pictures", home / "Imágenes", home / "Images")
    return next((path for path in candidates if path.is_dir()), candidates[0])

def windows_documents_directory():
    """Devuelve Documentos local del perfil, sin redirigir a OneDrive."""
    home = Path.home()
    candidates = (home / "Documents", home / "Documentos")
    return next((path for path in candidates if path.is_dir()), candidates[0])


def default_directories():
    # Modelos y Prompts comparten una única carpeta fija junto al EXE.
    base_dir = app_folder()
    models_prompts_dir = base_dir / "Modelos_Prompts"
    models_prompts_dir.mkdir(parents=True, exist_ok=True)
    designs_dir = base_dir / "Diseños"
    designs_dir.mkdir(parents=True, exist_ok=True)
    images_dir = windows_pictures_directory()
    images_dir.mkdir(parents=True, exist_ok=True)
    return {
        "modelos_prompts": str(models_prompts_dir),
        "imagenes": str(images_dir),
        "disenos": str(designs_dir),
        "google_resultados": str(images_dir),
    }



def _previous_google_results_directory():
    """Recupera solo la carpeta Google de la configuración de una versión anterior."""
    current = CONFIG_FILE.resolve()
    candidates = []
    try:
        candidates = sorted(
            (
                path for path in app_folder().glob("Cambiador_*_configuracion.json")
                if path.resolve() != current
            ),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
    except OSError:
        return None
    for path in candidates:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            directories = data.get("directorios", {})
            value = (
                directories.get("google_resultados")
                or directories.get("google_resultados_dir")
                or data.get("google_resultados_dir")
            )
            if value:
                return str(value)
        except (OSError, ValueError, TypeError):
            continue
    return None


def _same_path(first, second):
    try:
        return Path(first).expanduser().resolve() == Path(second).expanduser().resolve()
    except (OSError, TypeError, ValueError):
        return False


def create_model_package(cfg=None):
    """Crea un paquete con fotos y prompt en el directorio de salida elegido."""
    directories = (cfg or {}).get("directorios", {})
    output_root = Path(directories.get("modelos_prompts") or default_directories()["modelos_prompts"]).expanduser()
    output_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    package_dir = output_root / stamp
    counter = 2
    while package_dir.exists():
        package_dir = output_root / f"{stamp}_{counter}"
        counter += 1
    package_dir.mkdir(parents=True, exist_ok=False)
    return package_dir
def load_config():
    """Carga preferencias conocidas; la Independiente puede iniciar con memoria vacía."""
    clean_independent = os.environ.get("CAMBIADOR_INDEPENDIENTE_LIMPIO") == "1"
    defaults = (
        {key: False for key in CHECK_DEFAULTS}
        if clean_independent else dict(CHECK_DEFAULTS)
    )
    dirs = default_directories()
    # La configuración usa nombre versionado: conserva la carpeta de resultados Google
    # elegida en la versión anterior sin importar el resto de sus preferencias.
    dirs["google_resultados"] = _previous_google_results_directory() or dirs["google_resultados"]
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        # La primera ejecución independiente de esta versión comienza limpia:
        # conserva la carpeta fija Modelos_Prompts; no hereda rutas anteriores.
        if clean_independent and not data.get("independiente_memoria_limpia_v2", False):
            previous_dirs = data.get("directorios", {})
            previous_google_results = (
                previous_dirs.get("google_resultados")
                or previous_dirs.get("google_resultados_dir")
                or data.get("google_resultados_dir")
                or dirs["google_resultados"]
            )
            dirs["google_resultados"] = str(previous_google_results)
            clean = {
                "ajustes": {},
                "ajustes_iniciales": defaults,
                "directorios": dirs,
                "ajustes_cuerpo_neutros_v1": True,
                "independiente_memoria_limpia_v2": True,
            }
            CONFIG_FILE.write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
            return clean

        stored_defaults = data.get("ajustes_iniciales", {})
        stored_adjustments = data.get("ajustes", {})
        if not data.get("ajustes_cuerpo_neutros_v1", False):
            stored_adjustments.update(BODY_ADJUSTMENT_DEFAULTS)
        defaults.update({key: bool(stored_defaults.get(key, value)) for key, value in defaults.items()})
        stored_dirs = data.get("directorios", {})

        # Modelos y Prompts tiene una ubicación fija junto al ejecutable.
        # Las antiguas claves separadas se ignoran, sin borrar sus carpetas originales.
        stored_dirs = dict(stored_dirs)
        legacy_default_images = (Path.home() / "Pictures", Path.home())
        saved_images = stored_dirs.get("imagenes")
        if saved_images and any(_same_path(saved_images, old_path) for old_path in legacy_default_images):
            stored_dirs["imagenes"] = dirs["imagenes"]
        dirs.update({
            "modelos_prompts": dirs["modelos_prompts"],
            "imagenes": str(stored_dirs.get("imagenes") or dirs["imagenes"]),
            "disenos": str(stored_dirs.get("disenos") or dirs["disenos"]),
            "google_resultados": str(
                stored_dirs.get("google_resultados")
                or stored_dirs.get("google_resultados_dir")
                or data.get("google_resultados_dir")
                or dirs["google_resultados"]
            ),
        })
        clean = {
            "ajustes": stored_adjustments,
            "ajustes_iniciales": defaults,
            "directorios": dirs,
            "ajustes_cuerpo_neutros_v1": True,
            "estilo_imagen": data.get("estilo_imagen", "Fotorealista"),
            "funko_name": data.get("funko_name", ""),
            "funko_type": data.get("funko_type", ""),
            "funko_series": data.get("funko_series", "Cambiador de Vic"),
            "funko_number": data.get("funko_number", ""),
            "funko_chase": bool(data.get("funko_chase", False)),
            "funko_edition": data.get("funko_edition", "Normal"),
            "funko_units": int(data.get("funko_units", 1000)),
            "funko_moments_respect_background_pose": bool(data.get("funko_moments_respect_background_pose", True)),
            "catalogador_instalado": bool(data.get("catalogador_instalado", False)),
            "catalogador_exe": data.get("catalogador_exe", ""),
            "vestido_tipo_mono": data.get("vestido_tipo_mono", "Largo"),
            "vestido_color_chroma": data.get("vestido_color_chroma", "Verde chroma"),
            "vestido_escenario": data.get("vestido_escenario", "Vestidor"),
            "modo_envio": data.get("modo_envio", "tradicional"),
            "google_cloud_project_id": data.get("google_cloud_project_id", ""),
        }
        if clean_independent:
            clean["independiente_memoria_limpia_v2"] = True
        CONFIG_FILE.write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
        return clean
    except Exception as exc:
        # En la independiente, si el JSON local existe pero no puede leerse o procesarse,
        # no se sustituye por valores nuevos ni se busca otra configuración.
        if clean_independent and CONFIG_FILE.exists():
            raise RuntimeError(f"No se pudo leer la configuración local de Cambiador: {CONFIG_FILE}") from exc
        clean = {
            "ajustes": {},
            "ajustes_iniciales": defaults,
            "directorios": dirs,
            "ajustes_cuerpo_neutros_v1": True,
            "estilo_imagen": "Fotorealista",
            "funko_name": "",
            "funko_type": "",
            "funko_series": "Cambiador de Vic",
            "funko_number": "",
            "funko_chase": False,
            "funko_edition": "Normal",
            "funko_units": 1000,
            "funko_moments_respect_background_pose": True,
        }
        if clean_independent:
            clean["independiente_memoria_limpia_v2"] = True
        # El primer arranque independiente guarda una marca para no vaciar
        # de nuevo las preferencias que el usuario configure posteriormente.
        if clean_independent:
            try:
                CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
                CONFIG_FILE.write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
            except OSError:
                pass
        return clean


def save_config(cfg):
    """Guarda la configuración de forma atómica y comunica si se pudo completar."""
    # El booleano permite al asistente impedir el avance si el disco rechaza el guardado.
    temporary_file = CONFIG_FILE.with_name(CONFIG_FILE.name + ".tmp")
    try:
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        directories = cfg.get("directorios")
        if directories is None:
            directories = default_directories()
        directories = dict(directories)
        # La carpeta unificada es fija y no personalizable.
        directories.pop("modelos", None)
        directories.pop("prompts", None)
        directories.pop("props", None)
        directories["modelos_prompts"] = default_directories()["modelos_prompts"]
        directories["google_resultados"] = str(
            directories.get("google_resultados")
            or directories.get("google_resultados_dir")
            or default_directories()["google_resultados"]
        )
        clean = {
            "ajustes": cfg.get("ajustes", {}),
            "ajustes_iniciales": cfg.get("ajustes_iniciales", {}),
            "directorios": directories,
            "ajustes_cuerpo_neutros_v1": bool(cfg.get("ajustes_cuerpo_neutros_v1", True)),
            "estilo_imagen": cfg.get("estilo_imagen", "Fotorealista"),
            "funko_name": cfg.get("funko_name", ""),
            "funko_type": cfg.get("funko_type", ""),
            "funko_series": cfg.get("funko_series", "Cambiador de Vic"),
            "funko_number": cfg.get("funko_number", ""),
            "funko_chase": bool(cfg.get("funko_chase", False)),
            "funko_edition": cfg.get("funko_edition", "Normal"),
            "funko_units": int(cfg.get("funko_units", 1000)),
            "funko_moments_respect_background_pose": bool(cfg.get("funko_moments_respect_background_pose", True)),
            "catalogador_instalado": bool(cfg.get("catalogador_instalado", False)),
            "catalogador_exe": cfg.get("catalogador_exe", ""),
            "vestido_tipo_mono": cfg.get("vestido_tipo_mono", "Largo"),
            "vestido_color_chroma": cfg.get("vestido_color_chroma", "Verde chroma"),
            "vestido_escenario": cfg.get("vestido_escenario", "Vestidor"),
            "modo_envio": cfg.get("modo_envio", "tradicional"),
            "google_cloud_project_id": str(cfg.get("google_cloud_project_id", "")).strip(),
        }
        if "independiente_memoria_limpia_v1" in cfg:
            clean["independiente_memoria_limpia_v1"] = bool(cfg["independiente_memoria_limpia_v1"])
        if "independiente_memoria_limpia_v2" in cfg:
            clean["independiente_memoria_limpia_v2"] = bool(cfg["independiente_memoria_limpia_v2"])
        temporary_file.write_text(
            json.dumps(clean, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary_file.replace(CONFIG_FILE)
        return True
    except Exception:
        try:
            temporary_file.unlink(missing_ok=True)
        except OSError:
            pass
        return False
