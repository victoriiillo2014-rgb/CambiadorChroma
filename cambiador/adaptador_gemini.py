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
        " Esta es una continuación: la imagen 1 es el último resultado generado "
        "anteriormente en esta conversación y sirve como lienzo de continuidad; "
        "las fotografías adjuntas a partir de IMAGEN 2 son las referencias originales."
    )
    header = (
        "INSTRUCCIONES PARA GEMINI\n"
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


_PHASE_TRANSLATION_DIRECTIVE = """Adapta el encargo completo de Cambiador para Gemini y DIVÍDELO EN DOS BLOQUES CONSECUTIVOS DE EJECUCIÓN.

La secuencia original de Cambiador es la única autoridad. Conserva exactamente el orden dinámico de generación que ya contiene el encargo. Divide esa secuencia en dos tramos naturales y consecutivos, sin crear categorías nuevas, sin cambiar el orden y sin adelantar tareas del segundo tramo al primero.

REGLAS OBLIGATORIAS:
- Conserva todas las instrucciones, decisiones del usuario, prioridades, prohibiciones, exclusiones y funciones de cada referencia. No resumas, omitas, suavices ni inventes nada.
- El BLOQUE 1 ejecuta únicamente el primer tramo del orden original y produce una imagen intermedia completa.
- El BLOQUE 2 ejecuta únicamente el tramo restante, en el mismo orden en que aparece en el encargo original, editando la imagen intermedia generada por Gemini en el BLOQUE 1. No debe empezar desde la fotografía original ni reconstruir la escena desde cero.
- Las reglas globales de identidad, anatomía, proporciones, perspectiva, conservación y límites de edición siguen vigentes durante ambos bloques. Repite en el BLOQUE 2 las salvaguardas imprescindibles para que no se pierdan.
- La identidad y el rostro de BASE nunca se sustituyen por rasgos de una referencia secundaria. Una referencia de pelo solo aporta pelo; una de uñas, solo uñas; y así con cada categoría.
- La imagen generada en el BLOQUE 1 es la única BASE del BLOQUE 2. La imagen se adjuntará expresamente en la segunda petición. Conserva todos sus aciertos y corrige solo lo que corresponda al segundo tramo.
- No pidas más fotografías ni nuevos paquetes. No añadas pasos intermedios. Son exactamente dos pasadas de Gemini.
- Mantén todos los nombres de archivos, categorías, etiquetas y valores relevantes. Todo el texto debe permanecer en castellano.

Devuelve ÚNICAMENTE estos dos bloques, completos y en este orden, usando exactamente los marcadores indicados:
=== CAMBIADOR_GEMINI_PARTE_1 ===
[instrucciones completas del primer tramo]
=== CAMBIADOR_GEMINI_PARTE_2 ===
[instrucciones completas del segundo tramo]

No escribas nada antes del primer marcador ni después del contenido del segundo bloque."""


def rewrite_for_gemini_phases(master_prompt):
    """Traduce el encargo completo y lo divide en dos pasadas ordenadas para Gemini."""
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
            types.Part.from_text(text=_PHASE_TRANSLATION_DIRECTIVE),
            types.Part.from_text(text="ENCARGO ORIGINAL COMPLETO Y ORDEN AUTORITATIVO:\\n\\n" + source),
        ],
        config=types.GenerateContentConfig(
            response_modalities=["TEXT"],
            temperature=0.1,
            max_output_tokens=32768,
        ),
    )
    rewritten = str(getattr(response, "text", "") or "").strip()
    if not rewritten:
        raise RuntimeError("Google AI no devolvió los dos bloques completos. No se enviará nada a Gemini.")

    candidates = getattr(response, "candidates", None) or []
    for candidate in candidates:
        reason = getattr(candidate, "finish_reason", None)
        reason_text = str(getattr(reason, "name", reason) or "").upper()
        if "MAX_TOKENS" in reason_text:
            raise RuntimeError(
                "Google AI ha truncado los dos bloques por alcanzar el límite de respuesta. "
                "No se enviará un encargo incompleto a Gemini."
            )

    marker1 = "=== CAMBIADOR_GEMINI_PARTE_1 ==="
    marker2 = "=== CAMBIADOR_GEMINI_PARTE_2 ==="
    if rewritten.count(marker1) != 1 or rewritten.count(marker2) != 1:
        raise RuntimeError(
            "Google AI no ha separado correctamente las instrucciones en dos bloques. "
            "No se enviará un encargo ambiguo a Gemini."
        )
    before, remainder = rewritten.split(marker1, 1)
    if before.strip():
        raise RuntimeError("Google AI añadió texto fuera de los dos bloques. No se enviará el encargo.")
    first, second = remainder.split(marker2, 1)
    first, second = first.strip(), second.strip()
    if not first or not second:
        raise RuntimeError("Google AI devolvió uno de los bloques vacío. No se enviará el encargo.")
    return first, second
