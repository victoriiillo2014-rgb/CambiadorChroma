"""Doble envío de instrucciones de Cambiador: primero AI textual, después Gemini imagen.

La primera etapa recibe exclusivamente el prompt y los textos ya consolidados.
No abre, adjunta ni analiza fotografías. Su única tarea es reformular el mismo
encargo para que Gemini lo ejecute con claridad, sin cambiar su significado.
"""
from pathlib import Path

from .envio_google_api import get_api_key

TEXT_MODEL_NAME = "gemini-3.8-flash"
_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

_TRANSLATION_DIRECTIVE = """PREPARA PARA GEMINI EL MISMO ENCARGO QUE GOOGLE AI ENTIENDE Y EJECUTA. Esta fase es solo textual: no recibes fotografías ni debes deducir su contenido.

OBJETIVO: redacta una versión más clara, ordenada y compacta del encargo original. Elimina únicamente repeticiones de redacción que expresen exactamente la misma regla. No hagas un resumen: conserva el 100 % de la información operativa. Una frase más corta es válida solo si mantiene todos los destinatarios, acciones, condiciones, límites, prioridades y consecuencias de la original.

CONSERVACIÓN OBLIGATORIA:
- Mantén la jerarquía, autoridad y orden dinámico definidos por Cambiador; no cambies qué instrucción prevalece.
- Conserva cada persona, archivo, imagen, referencia, categoría y destinatario. BASE, FONDO y POSE mantienen exactamente sus funciones originales.
- Conserva todas las selecciones activas y desactivadas, valores, atributos, prendas, colores, materiales, accesorios, cabello, rostro, expresión, calzado, uñas, maquillaje y tatuajes.
- Conserva todo lo que debe cambiar y todo lo que debe permanecer intacto. Ninguna semejanza visual autoriza a sustituir, conservar o transferir un elemento.
- Conserva cada prohibición, negación, excepción, condición, activador, ejemplo que delimite una regla y límite de zona.
- Conserva íntegramente las reglas de identidad y no contaminación entre referencias; anatomía, extremidades, manos, dedos, guantes, uñas, pies y contactos físicos; espejos, reflejos, recuadros e interacciones.
- Conserva encuadre, perspectiva, orientación, escala, composición, continuidad entre fases y requisito de una única imagen final.
- Conserva todas las instrucciones y límites de los documentos maestros y de las instrucciones dinámicas. No sustituyas documentos por una alusión genérica ni omitas sus reglas particulares.

REGLAS DE FIDELIDAD:
No inventes, completes, supongas ni amplíes el encargo. No cambies una orden por una recomendación, una prohibición por una preferencia ni una condición por una regla permanente. No cambies el idioma: las instrucciones deben seguir en castellano. Si hay una contradicción real, no la resuelvas por intuición; conserva ambas instrucciones y deja que la jerarquía original la resuelva.

Puedes agrupar reglas equivalentes y quitar duplicaciones literales, pero no fusionar reglas si al hacerlo desaparece un matiz, un caso, un activador o un límite. Si dudas, conserva el detalle.

FORMATO DE SALIDA: devuelve solo el encargo completo, compacto y listo para Gemini. Sin introducción, resumen, comentarios ni explicaciones."""


_VERIFICATION_DIRECTIVE = """VERIFICACIÓN OBLIGATORIA ANTES DE ENVIAR A GEMINI. Esta fase es solo textual; no solicites ni adjuntes fotografías.

Compara el ENCARGO ORIGINAL COMPLETO y la ADAPTACIÓN PROPUESTA. Haz una auditoría de cobertura, no una nueva simplificación.

1. Comprueba punto por punto que cada instrucción original tiene una correspondencia inequívoca en la adaptación. Verifica también nombres de archivo, personas, referencias, categorías, valores seleccionados, orden, prioridades, destinatarios y relaciones entre imágenes.
2. Comprueba por separado acciones, conservaciones, prohibiciones, negaciones, condiciones, excepciones, activadores, ejemplos funcionales y límites de autorización.
3. Revisa identidad, rostro, expresión, cabello, cuerpo, ropa, accesorios, calzado, uñas, maquillaje, tatuajes, pose, anatomía, extremidades, manos, guantes, pies, contactos, espejos, reflejos, recuadros e interacciones.
4. Comprueba encuadre, perspectiva, orientación, escala, composición, continuidad entre fases, documentos maestros y resultado único.
5. Asegúrate de que ninguna regla haya cambiado de persona, referencia o categoría; de que ninguna condición se haya convertido en permiso general; y de que ninguna prohibición se haya suavizado.

Si falta un detalle, se ha generalizado en exceso o ha cambiado su alcance, corrige la adaptación y reincorpóralo. No añadas reglas nuevas ni resuelvas contradicciones por intuición. La versión final puede ser compacta, pero debe conservar el significado y todos los detalles funcionales del original.

Devuelve únicamente la adaptación completa corregida y verificada. No incluyas informes, listas de comprobación ni comentarios."""


def _verify_rewrite(client, types, source, rewritten):
    response = client.models.generate_content(
        model=TEXT_MODEL_NAME,
        contents=[
            types.Part.from_text(text=_VERIFICATION_DIRECTIVE),
            types.Part.from_text(text="ENCARGO ORIGINAL COMPLETO:\n\n" + source),
            types.Part.from_text(text="PRIMERA ADAPTACIÓN PROPUESTA:\n\n" + rewritten),
        ],
        config=types.GenerateContentConfig(
            response_modalities=["TEXT"],
            temperature=0.0,
            max_output_tokens=32768,
        ),
    )
    verified = str(getattr(response, "text", "") or "").strip()
    if not verified:
        raise RuntimeError("La segunda verificación de Google AI no devolvió un texto válido. No se enviará nada a Gemini.")
    for candidate in (getattr(response, "candidates", None) or []):
        reason = getattr(candidate, "finish_reason", None)
        reason_text = str(getattr(reason, "name", reason) or "").upper()
        if "MAX_TOKENS" in reason_text:
            raise RuntimeError("La segunda verificación ha truncado las instrucciones. No se enviará un encargo incompleto a Gemini.")
    return verified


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

    return _verify_rewrite(client, types, source, rewritten)



def build_gemini_prompt(master_prompt, files):
    """Prepara la instrucción compactada; las imágenes se etiquetan al adjuntarse."""
    prompt = str(master_prompt or "").strip()
    if not prompt:
        raise ValueError("La instrucción adaptada de Cambiador está vacía.")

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
    continuation_note = "" if has_attached_base else (
        " Continuación: IMAGEN 1 es el último resultado generado y sirve como lienzo; "
        "las fotografías adjuntas después son las referencias originales."
    )
    return (
        "INSTRUCCIONES PARA GEMINI\n"
        "Ejecuta la instrucción adaptada siguiente. Cada fotografía se identifica "
        "con su etiqueta al adjuntarse. Respeta las prioridades, el orden y las "
        "funciones de referencia indicadas; no añadas cambios por iniciativa propia."
        + continuation_note
        + "\n\n===== INSTRUCCIÓN ADAPTADA POR TRI-GENERATIONPROTOCOL =====\n"
        + prompt
        + "\n===== FIN DE LA INSTRUCCIÓN ADAPTADA ====="
    )
