"""Adaptación del prompt maestro de Cambiador para Gemini.

La fuente de instrucciones sigue siendo exclusivamente el texto generado por AI.
El análisis semántico solo elimina repeticiones claras; no inventa ni añade reglas.
"""
from pathlib import Path

from .referencias import image_attachment_label
from .deduplicador_semantico import deduplicate_semantic_sentences


_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def build_gemini_prompt(master_prompt, files):
    """Prepara el texto para Gemini y conserva el mapa real de fotografías."""
    prompt = str(master_prompt or "")
    if not prompt.strip():
        raise ValueError("El prompt maestro de Cambiador está vacío.")

    image_paths = [
        Path(filename)
        for filename in files
        if Path(filename).suffix.casefold() in _IMAGE_SUFFIXES
    ]
    if not image_paths:
        raise ValueError("No hay fotografías adjuntas para preparar las instrucciones de Gemini.")

    has_attached_base = any(
        path.name.casefold() in ("mono.jpg", "original.jpg")
        for path in image_paths
    )
    number = 1 if has_attached_base else 2
    image_map = [
        "MAPA DE ADJUNTOS DE ESTE ENVÍO — CORRESPONDENCIA DE ARCHIVOS:"
    ]
    for path in image_paths:
        image_map.append(image_attachment_label(path.name, number))
        number += 1

    # Se analiza el contenido original de AI. No se crean reglas ni se cambia
    # la jerarquía: únicamente se retiran repeticiones semánticas muy claras.
    adapted_prompt = deduplicate_semantic_sentences(prompt)

    header = (
        "INSTRUCCIONES PARA GEMINI\n"
        "El texto siguiente procede de Cambiador. Conserva su orden, sus prioridades "
        "y la función exclusiva de cada fotografía. No añadas instrucciones ni "
        "interpretes las referencias fuera de lo indicado. El mapa identifica los "
        "archivos adjuntos y su numeración."
    )
    return (
        header
        + "\n\n"
        + "\n".join(image_map)
        + "\n\n===== INSTRUCCIONES DE CAMBIADOR ADAPTADAS PARA GEMINI =====\n"
        + adapted_prompt
        + "\n===== FIN DE LAS INSTRUCCIONES ====="
    )
