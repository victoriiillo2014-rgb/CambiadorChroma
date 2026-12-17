"""Adaptación controlada del texto maestro de Cambiador para Gemini.

La fuente de instrucciones es exclusivamente AI. Las herramientas auxiliares
analizan y validan; no añaden reglas al contenido enviado.
"""
from pathlib import Path

from .referencias import image_attachment_label
from .deduplicador_semantico import deduplicate_semantic_sentences
from .analizador_reglas import analyze_rule_priorities
from .verificador_cobertura import verify_instruction_coverage


_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def build_gemini_prompt(master_prompt, files):
    """Prepara Gemini y valida redundancias, prioridades, conflictos y cobertura."""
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

    analysis = analyze_rule_priorities(prompt)
    if analysis.contradictions:
        details = "\n".join(analysis.contradictions)
        raise ValueError(
            "Se han detectado instrucciones potencialmente contradictorias. "
            "No se enviará un texto alterado; hay que revisar el origen:\n" + details
        )

    adapted_prompt = deduplicate_semantic_sentences(prompt)
    covered, missing = verify_instruction_coverage(prompt, adapted_prompt)
    if not covered:
        details = "\n".join(missing)
        raise ValueError(
            "El verificador detectó posible pérdida de instrucciones. "
            "Se cancela el envío a Gemini para no omitir reglas:\n" + details
        )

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
