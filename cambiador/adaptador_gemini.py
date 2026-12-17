"""Adaptación del prompt maestro de Cambiador para el envío certificado a Gemini.

El prompt maestro se conserva íntegro: este módulo solo añade una guía de lectura
específica para Gemini y un mapa calculado desde los adjuntos reales de cada envío.
"""
from pathlib import Path

from .referencias import image_attachment_label


_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def build_gemini_prompt(master_prompt, files):
    """Adapta la presentación del prompt maestro sin resumirlo ni modificarlo."""
    prompt = str(master_prompt or "")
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
        "MAPA DE ADJUNTOS DE ESTE ENVÍO — CORRESPONDENCIA EXACTA Y PRIORITARIA:"
    ]
    for path in image_paths:
        image_map.append(image_attachment_label(path.name, number))
        number += 1

    priorities = [
        "ADAPTACIÓN DE LECTURA PARA GEMINI — APLICA EL PROMPT MAESTRO COMPLETO QUE APARECE A CONTINUACIÓN.",
        "PRIORIDAD 1 — IDENTIDAD Y CONTINUIDAD: en el envío inicial, la fotografía BASE identificada en el mapa es la autoridad de identidad, rostro y rasgos físicos. En una continuación, la imagen 1 es el último resultado generado en esta misma conversación y conserva la identidad y los aciertos ya establecidos. No mezcles identidades ni sustituyas a la protagonista por una persona que aparezca en otra referencia.",
        "PRIORIDAD 2 — FUNCIÓN EXCLUSIVA DE CADA REFERENCIA: utiliza cada fotografía únicamente para la categoría indicada en su etiqueta. No transfieras rostro, cuerpo, piel, ropa, pose, accesorios ni fondo desde una referencia cuando no sean su función asignada. Una categoría sin referencia activa se rige por el prompt maestro y por la fotografía de continuidad; no inventes una fuente alternativa.",
        "PRIORIDAD 3 — ESCENA Y POSTURA: cuando exista FONDO, úsalo para la escena, entorno, objetos, encuadre, perspectiva e iluminación, no para la identidad ni el cabello de la protagonista. Cuando exista POSE, úsala para la postura corporal. Si no hay POSE, respeta la alternativa de postura definida en el prompt maestro.",
        "PRIORIDAD 4 — CABELLO: cuando esté adjunta peinado.jpg, esa fotografía determina la forma, corte, longitud, volumen, raya, flequillo y textura del cabello. Aplica la regla de color que indique el prompt maestro; conservar el color de BASE no significa conservar su forma o textura. Ninguna fotografía de FONDO puede imponer el cabello.",
        "PRIORIDAD 5 — CAMBIOS AUTORIZADOS: ejecuta todos los modificadores, selecciones, exclusiones y condiciones del prompt maestro. Cambia únicamente lo solicitado y conserva todo lo demás. No añadas decisiones creativas, elementos incidentales ni modificaciones no autorizadas.",
        "MÉTODO DE EJECUCIÓN: interpreta primero las prioridades y el mapa de adjuntos; después aplica todas las instrucciones específicas del prompt maestro y sus comprobaciones finales. Las prioridades de esta adaptación aclaran la lectura, pero no eliminan, resumen, sustituyen ni rebajan ninguna regla, selección, condición o revisión del prompt maestro.",
        "El mapa siguiente corresponde al orden real de las fotografías adjuntas en ESTE envío y prevalece para numerar esta parte si el prompt maestro contiene un mapa global de la generación completa. Cada etiqueta identifica la fotografía que aparece inmediatamente después. Respeta conjuntamente número, nombre de archivo y función; no intercambies referencias ni cambies la categoría asignada.",
    ]
    return (
        "\n\n".join(priorities)
        + "\n\n"
        + "\n".join(image_map)
        + "\n\n===== INICIO DEL PROMPT MAESTRO ÍNTEGRO DE CAMBIADOR — NO OMITIR NI RESUMIR =====\n"
        + prompt
        + "\n===== FIN DEL PROMPT MAESTRO ÍNTEGRO ====="
    )
