"""Captura de solo lectura del estado real de la interfaz de Cambiador.

Este adaptador no genera instrucciones ni modifica controles: congela las
selecciones actuales para que Generador 2.0 pueda evaluarlas de forma pura.
"""
from __future__ import annotations

from typing import Any

from .models import SelectionSnapshot


def _value(owner: Any, attribute: str, default: Any = None) -> Any:
    variable = getattr(owner, attribute, None)
    if variable is None:
        return default
    getter = getattr(variable, "get", None)
    return getter() if callable(getter) else variable


def _has_image(slot: Any) -> bool:
    return bool(slot is not None and getattr(slot, "image", None) is not None)


def capture_selection_snapshot(app: Any) -> SelectionSnapshot:
    """Lee controles y referencias activos sin alterar la aplicación."""
    selectors = {
        "pecho": _value(app, "chest_var", "Sin editar"),
        "figura": _value(app, "figure_var", "Sin editar"),
        "altura": _value(app, "height_var", "Sin editar"),
        "complexion": _value(app, "build_var", "Sin editar"),
        "intensidad": _value(app, "intensity_var", ""),
        "color_pelo": _value(app, "hair_color_var", "Automático"),
        "color_pelo_personalizado": _value(app, "hair_custom_var", ""),
        "color_pelo_fantasia": _value(app, "hair_fantasy_var", "Seleccionar tono"),
        "flequillo": _value(app, "bangs_var", "Automático"),
        "peinado_estilo": _value(app, "hairstyle_var", "Automático"),
        "longitud_pelo": _value(app, "hair_length_var", "Automático"),
        "tono_piel": _value(app, "skin_tone_var", "Automático"),
        "tono_piel_personalizado": _value(app, "skin_custom_var", ""),
        "unas_longitud": _value(app, "nail_length_var", "Automático"),
        "unas_forma": _value(app, "nail_shape_var", "Automático"),
        "unas_acabado": _value(app, "nail_finish_var", "Automático"),
        "origen_tono_piel_unas": _value(app, "nail_skin_source_var", "Foto base"),
        "tipo_prenda": _value(app, "clothing_var", "Otros"),
        "tipo_prenda_arriba": _value(app, "upper_clothing_var", ""),
        "tipo_prenda_abajo": _value(app, "lower_clothing_var", ""),
        "piernas_al_descubierto": bool(_value(app, "bare_legs_var", False)),
        "largo_prenda": _value(app, "garment_length_var", "Automático"),
        "mangas": _value(app, "sleeves_var", "Automático"),
        "evitar_escote": bool(_value(app, "avoid_cleavage_var", False)),
        "modo_crop": bool(_value(app, "crop_mode_var", False)),
        "estilo_imagen": _value(app, "image_style_var", "Fotorealista"),
        "base_normal": bool(getattr(app, "base_is_normal", False)),
        "descripcion_base": str(getattr(app, "base_description", "") or ""),
    }
    modifiers = {
        key: bool(_value(app, "check_vars", {}).get(key, False))
        for key in ()
    }
    check_vars = getattr(app, "check_vars", {}) or {}
    modifiers = {
        str(key): bool(_value({"value": variable}, "value", False))
        for key, variable in check_vars.items()
    }
    modifiers.update({
        "conservar_unas_manos": bool(_value(app, "keep_hand_nails_var", False)),
        "conservar_unas_pies": bool(_value(app, "keep_foot_nails_var", False)),
        "importar_personas_base": bool(_value(app, "base_import_people_var", False)),
        "conservar_personas_fondo": bool(_value(app, "scene_keep_people_var", False)),
        "conservar_estetica_fondo": bool(_value(app, "scene_keep_aesthetic_var", False)),
        "usar_pose_escena": bool(_value(app, "scene_use_pose_var", False)),
        "texto_fondo": str(_value(app, "background_text", "") or ""),
        "texto_pose": str(_value(app, "pose_text", "") or ""),
        "instrucciones_usuario": str(
            getattr(app, "extra", None).get("1.0", "end").strip()
            if getattr(app, "extra", None) is not None else ""
        ),
    })
    references = {
        str(key): _has_image(slot)
        for key, slot in (getattr(app, "slots", {}) or {}).items()
        if key != "base"
    }
    references["base"] = _has_image(
        (getattr(app, "slots", {}) or {}).get("base")
    )
    for index, item in enumerate(getattr(app, "makeup_references", []) or []):
        references[f"maquillaje:{index}:{item.get('category', '')}"] = True
    for index, item in enumerate(getattr(app, "accessories", []) or []):
        references[f"accesorio:{index}:{item.get('kind', '')}"] = True
    for index, item in enumerate(getattr(app, "tattoos", []) or []):
        references[f"tatuaje:{index}"] = True
    references["referencia_tono_piel"] = bool(
        getattr(app, "skin_reference_image", None)
    )
    mode = (
        "solo_unas"
        if selectors["base_normal"]
        and selectors["descripcion_base"].strip().lower() == "solo uñas"
        else "standard"
    )
    return SelectionSnapshot(
        selectors=selectors,
        modifiers=modifiers,
        references=references,
        mode=mode,
    )
