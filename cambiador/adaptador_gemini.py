"""Doble envío de instrucciones de Cambiador: primero AI textual, después Gemini imagen.

La primera etapa recibe exclusivamente el prompt y los textos ya consolidados.
No abre, adjunta ni analiza fotografías. Su única tarea es reformular el mismo
encargo para que Gemini lo ejecute con claridad, sin cambiar su significado.
"""
from pathlib import Path

from .envio_google_api import get_api_key
from .referencias import image_attachment_label

TEXT_MODEL_NAME = "gemini-3.8-flash"
_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

_TRANSLATION_DIRECTIVE = """Reescribe el encargo de Cambiador para que el modelo Gemini que realizará la edición de imagen pueda ejecutarlo con la máxima claridad.

Tu tarea es únicamente mejorar la formulación y organización de las instrucciones existentes. No vas a generar imágenes y no recibirás fotografías.

CONDICIONES OBLIGATORIAS:
- Conserva todas las decisiones del usuario y el significado completo del encargo.
- No añadas reglas, cambios, objetos, detalles ni interpretaciones que no estén en el texto original.
- No elimines, resumas ni debilites ningún detalle, condición, negación, exclusión, prioridad o paso.
- Mantén el orden de construcción, la jerarquía y la función exclusiva asignada a cada categoría y referencia.
- No conviertas una condición en una regla general ni mezcles fuentes de referencia.
- No deduzcas el contenido visual de ninguna fotografía: solo conserva lo que el encargo original dice sobre la función de cada archivo.
- Mantén todos los nombres de archivos, categorías, etiquetas y valores que sean relevantes.
- Todo el texto de instrucciones debe permanecer en castellano.
- Puedes cambiar la estructura y las palabras para que Gemini lo entienda mejor, pero no puedes cambiar ni ampliar lo que se le está pidiendo.

Devuelve únicamente el encargo reescrito, completo y listo para entregárselo a Gemini. No incluyas comentarios, explicaciones ni un resumen."""


def rewrite_for_gemini(master_prompt):
    """Envía solo texto a Google AI y devuelve su reformulación completa."""
    source = str(master_prompt or "").strip()
    if not source:
        raise ValueError("El prompt maestro de Cambiador está vacío.")

    api_key = get_api_key()
    if not api_key:
        raise RuntimeError("No hay una clave de API de Google guardada. Configúrala en Ajustes.")

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=TEXT_MODEL_NAME,
        contents=[
            types.Part.from_text(text=_TRANSLATION_DIRECTIVE),
            types.Part.from_text(text="ENCARGO ORIGINAL COMPLETO:\n\n" + source),
        ],
        config=types.GenerateContentConfig(
            response_modalities=["TEXT"],
            temperature=0.2,
            max_output_tokens=32768,
        ),
    )
    rewritten = str(getattr(response, "text", "") or "").strip()
    if not rewritten:
        raise RuntimeError("Google AI no devolvió las instrucciones reescritas. No se enviará nada a Gemini.")

    candidates = getattr(response, "candidates", None) or []
    for candidate in candidates:
        reason = getattr(candidate, "finish_reason", None)
        reason_text = str(getattr(reason, "name", reason) or "").upper()
        if "MAX_TOKENS" in reason_text:
            raise RuntimeError(
                "Google AI ha truncado las instrucciones por alcanzar el límite de respuesta. "
                "No se enviará un encargo incompleto a Gemini."
            )

    return rewritten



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
    continuation_note = "" if has_attached_base else (
        " Esta es una continuación: la IMAGEN 1 es el último resultado generado "
        "anteriormente en esta conversación y sirve como lienzo de continuidad; "
        "las fotografías adjuntas a partir de IMAGEN 2 son las referencias originales."
    )
    header = (
        "INSTRUCCIONES PARA GEMINI\\n"
        "A continuación se proporciona el prompt maestro completo generado por "
        "Cambiador. Es la única fuente de instrucciones visuales y de prioridades. "
        "Ejecútalo íntegramente, en el orden indicado, sin resumirlo, traducirlo, "
        "reinterpretarlo, completar sus instrucciones por iniciativa propia ni "
        "sustituir unas reglas por otras. El mapa identifica los archivos adjuntos "
        "de este envío; úsalo únicamente para reconocer cada fotografía y su número. "
        "No deduzcas funciones adicionales a las que indique el prompt maestro."
        + continuation_note
    )
    return (
        header
        + "\n\n"
        + "\n".join(image_map)
        + "\n\n===== PROMPT MAESTRO ÍNTEGRO DE CAMBIADOR — FUENTE ÚNICA =====\n"
        + prompt
        + "\n===== FIN DEL PROMPT MAESTRO ====="
    )
