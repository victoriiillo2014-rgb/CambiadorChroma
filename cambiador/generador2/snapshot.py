"""Captura de solo lectura del estado real de la interfaz de Cambiador."""
from __future__ import annotations

from typing import Any

from .models import SelectionSnapshot


def _value(owner: Any, attribute: str, default: Any = None) -> Any:
    if isinstance(owner, dict):
        variable = owner.get(attribute, default)
    else:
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
        "estilo_mensaje": _value(app, "prompt_style_var", "Único"),
        "funko_edicion": getattr(app, "funko_edition", "Normal"),
        "funko_nombre": getattr(app, "funko_name", ""),
        "funko_tipo": getattr(app, "funko_type", ""),
        "funko_chase": bool(getattr(app, "funko_chase", False)),
        "funko_serie": getattr(app, "funko_series", ""),
        "funko_numero": getattr(app, "funko_number", ""),
        "funko_unidades": getattr(app, "funko_units", 1000),
        "funko_respetar_pose_fondo": bool(
            getattr(app, "funko_moments_respect_background_pose", True)
        ),
        "conservar_color_pelo_base": bool(
            _value(app, "hair_ref_preserve_color_var", False)
        ),
        "base_normal": bool(getattr(app, "base_is_normal", False)),
        "descripcion_base": str(getattr(app, "base_description", "") or ""),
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
        "ubicacion_tatuaje": str(_value(app, "tattoo_location_var", "") or ""),
        "detalle_tatuaje": str(_value(app, "tattoo_detail_var", "") or ""),
    })

    slots = getattr(app, "slots", {}) or {}
    clothing_type = str(selectors["tipo_prenda"])
    lower_type = str(selectors["tipo_prenda_abajo"])
    upper_type = str(selectors["tipo_prenda_arriba"])
    modifiers["piernas_al_descubierto"] = bool(
        selectors["piernas_al_descubierto"]
        and clothing_type in ("Body", "Traje de baño")
        and _has_image(slots.get("ropa"))
    )
    modifiers["modo_crop"] = bool(
        selectors["modo_crop"]
        and upper_type in ("Camiseta", "Top", "Sudadera")
        and _has_image(slots.get("parte_arriba"))
    )
    modifiers["reducir_falda_shorts"] = bool(
        modifiers.get("reducir_falda_shorts", False)
        and lower_type in ("Falda", "Shorts", "Pantalón corto")
    )
    references = {
        str(key): _has_image(slot)
        for key, slot in slots.items()
        if key != "base"
    }
    references["base"] = _has_image(slots.get("base"))
    makeup_references = getattr(app, "makeup_references", []) or []
    references["maquillaje"] = any(item.get("image") is not None for item in makeup_references)
    if references["maquillaje"]:
        modifiers["maquillaje_natural"] = False
    for index, item in enumerate(makeup_references):
        category = str(item.get("category", ""))
        references[f"maquillaje:{index}:{category}"] = True
        modifiers[f"maquillaje:{index}:categoria"] = category
        modifiers[f"maquillaje:{index}:archivo"] = str(item.get("filename", ""))
    accessories = getattr(app, "accessories", []) or []
    references["accesorios"] = any(item.get("image") is not None for item in accessories)
    for index, item in enumerate(accessories):
        kind = str(item.get("kind", ""))
        references[f"accesorio:{index}:{kind}"] = True
        modifiers[f"accesorio:{index}:tipo"] = kind
        modifiers[f"accesorio:{index}:etiqueta"] = str(item.get("label", ""))
        modifiers[f"accesorio:{index}:ubicacion"] = str(item.get("location", ""))
        modifiers[f"accesorio:{index}:archivo"] = str(item.get("filename", ""))
    tattoos = getattr(app, "tattoos", []) or []
    references["tatuajes"] = any(item.get("image") is not None for item in tattoos)
    for index, item in enumerate(tattoos):
        references[f"tatuaje:{index}"] = bool(item.get("image"))
        modifiers[f"tatuaje:{index}:archivo"] = str(item.get("filename", ""))
        modifiers[f"tatuaje:{index}:zona"] = str(item.get("zone", ""))
        modifiers[f"tatuaje:{index}:detalle"] = str(item.get("detail", ""))
        modifiers[f"tatuaje:{index}:origen"] = str(item.get("source", ""))
        modifiers[f"tatuaje:{index}:ubicacion"] = str(item.get("location", ""))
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
