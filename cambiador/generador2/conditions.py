"""Evaluación explícita de activadores; nunca infiere selecciones por el texto."""
from __future__ import annotations

from .models import InstructionFragment, SelectionSnapshot


def is_fragment_selected(
    fragment: InstructionFragment, snapshot: SelectionSnapshot
) -> bool:
    if not fragment.enabled:
        return False
    if not fragment.selector_keys:
        return False
    for key in fragment.selector_keys:
        if key in snapshot.selectors and _active(snapshot.selectors[key]):
            return True
        if key in snapshot.modifiers and _active(snapshot.modifiers[key]):
            return True
        if snapshot.references.get(key):
            return True
    return False


def _active(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return bool(value.strip()) and value.strip().casefold() not in {
            "automático", "automatico", "sin editar", "ninguno", "ninguna", "no", "off", "false",
            "otros", "seleccionar", "seleccionar tono", "seleccionar zona", "seleccionar lugar",
            "foto base", "sin foto", "fotorealista",
        }
    return False


CATEGORY_SELECTOR_KEYS: dict[str, tuple[str, ...]] = {
    "cuerpo": (
        "pecho", "figura", "altura", "complexion", "tono_piel",
        "sin_bulto", "sin_vello", "sin_vello_facial", "piel_suave",
        "referencia_tono_piel",
    ),
    "cabello": (
        "color_pelo", "color_pelo_personalizado", "color_pelo_fantasia",
        "flequillo", "peinado_estilo", "longitud_pelo", "peinado",
    ),
    "unas": (
        "unas_manos", "unas_pies", "unas_longitud", "unas_forma",
        "unas_acabado", "origen_tono_piel_unas", "conservar_unas_manos",
        "conservar_unas_pies",
    ),
    "ropa": (
        "ropa", "parte_arriba", "parte_abajo", "tipo_prenda",
        "tipo_prenda_arriba", "tipo_prenda_abajo", "piernas_al_descubierto",
        "largo_prenda", "mangas", "evitar_escote", "modo_crop",
        "reducir_falda_shorts",
    ),
    "calzado": ("calzado",),
    "maquillaje": ("maquillaje", "maquillaje_natural"),
    "expresion": (
        "importar_sonrisa", "importar_mirada",
        "importar_inclinacion_actitud", "importar_cejas",
        "importar_apertura_ojos", "importar_mejillas",
    ),
    "escena": (
        "fondo", "texto_fondo", "conservar_personas_fondo",
        "conservar_estetica_fondo", "persona_fondo_cantidad",
        "persona_fondo_x1", "persona_fondo_y1",
        "persona_fondo_x2", "persona_fondo_y2",
    ),
    "pose": ("pose", "texto_pose", "usar_pose_escena"),
    "accesorios": ("accesorios",),
    "tatuajes": ("tatuajes",),
    "estilo": ("estilo_imagen",),
    "instrucciones_usuario": ("instrucciones_usuario",),
}


def selected_categories(snapshot: SelectionSnapshot) -> tuple[str, ...]:
    """Devuelve categorías con al menos un activador explícito y no predeterminado."""
    selected = []
    for category, keys in CATEGORY_SELECTOR_KEYS.items():
        probe = InstructionFragment(
            id=f"category.{category}",
            category=category,
            template="",
            selector_keys=keys,
        )
        if is_fragment_selected(probe, snapshot):
            selected.append(category)
    return tuple(selected)
