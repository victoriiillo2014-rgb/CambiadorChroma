"""Adaptador de solo lectura entre el constructor histórico y el Revisor 2.0."""
from __future__ import annotations


from .models import MasterLogicSnapshot


_CATEGORY_MARKERS: dict[str, tuple[str, ...]] = {
    "cuerpo": (
        "- PECHO:", "- FIGURA:", "- ALTURA:", "- COMPLEXIÓN:",
        "- TONO DE PIEL:", "- AFEITADO FACIAL COMPLETO:",
        "- SILUETA:", "- ELIMINACIÓN INTEGRAL DEL VELLO CORPORAL VISIBLE:",
        "- PIEL: después de eliminar el vello corporal",
    ),
    "cabello": ("PEINADO:", "FIDELIDAD DEL CABELLO:", "AJUSTES DE CABELLO:"),
    "unas": ("UÑAS DE MANOS:", "UÑAS DE PIES:"),
    "ropa": (
        "ROPA GENERAL:", "PARTE DE ARRIBA:", "PARTE DE ABAJO:",
        "- MODO CROP:", "- REDUCCIÓN DE FALDA / SHORTS:",
        "FIDELIDAD EXACTA DE PRENDAS:",
    ),
    "calzado": ("CALZADO:",),
    "maquillaje": ("MAQUILLAJE —", "MAQUILLAJE NATURAL FEMENINO:"),
    "expresion": (
        "- IMPORTAR SONRISA:", "- IMPORTAR MIRADA:", "- IMPORTAR EXPRESIÓN DE CEJAS:",
        "- IMPORTAR APERTURA DE OJOS:", "- IMPORTAR EXPRESIÓN DE MEJILLAS:",
        "- REFUERZO DE POSE — INCLINACIÓN Y ACTITUD:",
    ),
    "escena": ("FONDO:", "FONDO MOMENTS:"),
    "pose": ("POSE CORPORAL:", "POSE MOMENTS —"),
    "accesorios": ("VISIBILIDAD NATURAL DE ACCESORIOS:",),
    "tatuajes": ("TATUAJE:", "TATUAJES — APLICACIÓN LOCALIZADA:"),
    "estilo": (
        "ESTILO DE ILUSTRACIÓN ANIME:",
        "ESTILO DE ANIMACIÓN 3D DE LARGOMETRAJE:",
        "ESTILO PIXEL ART:",
        "ESTILO DE MINIFIGURA LEGO:",
        "ESTILO DE ILUSTRACIÓN PROMOCIONAL INSPIRADA EN GTA:",
        "FUNKO POP! MOMENTS STYLE ONLY:",
    ),
    "instrucciones_usuario": ("INSTRUCCIONES ADICIONALES DEL USUARIO",),
}


def capture_master_logic(legacy_prompt: str) -> MasterLogicSnapshot:
    """Deriva las categorías presentes en el prompt histórico sin modificarlo.

    Los identificadores son categorías estables (category.<nombre>), no
    fragmentos inventados. El texto original solo se consulta para auditar.
    """
    if not isinstance(legacy_prompt, str):
        raise TypeError("El prompt histórico debe ser texto.")
    lines = legacy_prompt.splitlines()
    found: list[str] = []
    for line in lines:
        normalized = line.lstrip()
        for category, markers in _CATEGORY_MARKERS.items():
            fragment_id = f"category.{category}"
            if fragment_id not in found and normalized.startswith(markers):
                found.append(fragment_id)
    # El orden del mapa es el orden maestro de categorías; la huella permite
    # identificar exactamente la versión del prompt observada sin almacenarla.
    return MasterLogicSnapshot(
        required_fragment_ids=frozenset(found),
        expected_order=tuple(found),
        source_fingerprint="sha256:" + __import__("hashlib").sha256(
            legacy_prompt.encode("utf-8")
        ).hexdigest(),
    )


def capture_master_logic_from_app(app: object) -> MasterLogicSnapshot:
    """Consulta el constructor histórico activo de la app en modo solo lectura."""
    build = getattr(app, "build_prompt_detailed", None)
    if not callable(build):
        raise TypeError("La aplicación no expone build_prompt_detailed().")
    result = build()
    if not isinstance(result, tuple) or len(result) != 2:
        raise TypeError("El constructor histórico no devolvió (prompt, referencias).")
    prompt, _references = result
    return capture_master_logic(prompt)
