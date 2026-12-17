"""Adaptación mínima del prompt maestro de Cambiador para Gemini.

El contenido visual y las prioridades proceden exclusivamente del prompt maestro
generado por Cambiador. Este módulo solo identifica los adjuntos de este envío.
"""
from pathlib import Path

from .referencias import image_attachment_label


_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def build_gemini_prompt(master_prompt, files):
    """Entrega a Gemini el prompt maestro íntegro y el mapa real de adjuntos."""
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

    # No se añaden reglas visuales paralelas: AI/Cambiador sigue siendo la
    # única fuente de identidad, cabello, pose, fondo, cambios y prioridades.
    header = (
        "INSTRUCCIONES PARA GEMINI\n"
        "A continuación se proporciona el prompt maestro completo generado por "
        "Cambiador. Es la única fuente de instrucciones visuales y de prioridades. "
        "Ejecútalo íntegramente, en el orden indicado, sin resumirlo, traducirlo, "
        "reinterpretarlo, completar sus instrucciones por iniciativa propia ni "
        "sustituir unas reglas por otras. El mapa identifica los archivos adjuntos "
        "de este envío; úsalo únicamente para reconocer cada fotografía y su número. "
        "No deduzcas funciones adicionales a las que indique el prompt maestro."
    )
    return (
        header
        + "\n\n"
        + "\n".join(image_map)
        + "\n\n===== PROMPT MAESTRO ÍNTEGRO DE CAMBIADOR — FUENTE ÚNICA =====\n"
        + prompt
        + "\n===== FIN DEL PROMPT MAESTRO ====="
    )
