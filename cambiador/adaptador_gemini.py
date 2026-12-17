"""Adaptación del prompt maestro de Cambiador para el envío certificado a Gemini.

El prompt maestro se conserva íntegro: este módulo solo añade una guía de lectura
específica para Gemini y un mapa calculado desde los adjuntos reales de cada envío.
"""
from pathlib import Path

from .referencias import image_attachment_label


_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


_CAMBIADOR_TRANSLATION_LAYER = """CAPA DE TRADUCCIÓN VISUAL DE CAMBIADOR PARA GEMINI

FUNCIÓN
Traduce las instrucciones dinámicas que Cambiador ya ha compilado a una orden visual inequívoca para Gemini. No crees un sistema nuevo ni sustituyas las instrucciones de Cambiador. El prompt maestro y los dos documentos de integridad siguen siendo la autoridad completa. Esta capa aclara cómo leerlos y organizar su ejecución.

1. RESOLVER QUÉ ESTÁ AUTORIZADO
Interpreta conjuntamente la imagen BASE o el resultado de continuidad, las categorías de referencia realmente adjuntas, los modificadores seleccionados, las zonas señaladas y el texto libre del usuario. Resuelve las excepciones expresas del usuario para el elemento concreto al que se refieren. No menciones casillas, controles, procedencias ni mecanismos internos. No conviertas una selección en permiso para modificar otras categorías.

2. CADA IMAGEN TIENE UNA FUNCIÓN CONCRETA
Obedece el mapa numerado de adjuntos de este envío y las etiquetas que preceden a cada fotografía. Número, nombre y función deben coincidir. Cada referencia aporta solo la categoría que Cambiador le asigna: identidad, cabello, ropa general, prenda superior, prenda inferior, calzado, pose, fondo, uñas, maquillaje, tono de piel, accesorio, tatuaje u otra categoría activa. No deduzcas funciones adicionales por detalles incidentales. Si una categoría no tiene referencia, utiliza la alternativa que indiquen las instrucciones dinámicas; no inventes otra.

3. INVENTARIO CERRADO PARA CADA PERSONA
Cuando haya varias personas, identifica cada figura por su ubicación en la escena y mantén una ficha independiente. Reúne únicamente los rasgos, cabello, vestuario, accesorios, maquillaje, tatuajes y detalles de manos, uñas o guantes que correspondan a cada una. Una excepción del usuario modifica solo el elemento expresamente señalado. Evita que un atributo de una persona aparezca en otra: uñas, guantes, joyas, gafas, tatuajes, maquillaje, peinado o prendas. No mezcles identidades ni detalles de referencias distintas.

4. DESCRIBIR EL RESULTADO VISIBLE
Formula los cambios como estados visuales concretos y afirmativos: qué lleva puesto cada persona, cómo aparece su cabello, qué elementos se ven y dónde están situados. Cuando una instrucción pida retirar u ocultar algo, describe el resultado que debe verse. No conviertas una ausencia solicitada en un elemento nuevo ni inventes accesorios, prendas o decoración.

5. CABELLO Y ELEMENTOS QUE LO OCULTAN
Si se sustituye una identidad y la cabeza de la persona de BASE está cubierta, muestra el cabello de la identidad correspondiente con la cabeza descubierta, salvo que el usuario haya pedido expresamente conservar esa cobertura. La referencia de peinado determina únicamente los rasgos capilares que Cambiador le asigne; respeta por separado la regla de color del prompt maestro. Una referencia de fondo, pose o ropa no decide el peinado.

6. ESCENA, ENCUADRE Y CONTINUIDAD
Conserva de BASE o del resultado de continuidad la escena, perspectiva, iluminación, sombras, miradas y encuadre, salvo los cambios autorizados por Cambiador. EXCEPCIÓN OBLIGATORIA DE POSTURA: si existe una fotografía identificada como POSE, utiliza esa fotografía como autoridad exclusiva de la postura corporal y sustituye la postura de BASE por la postura de POSE. No recuperes la postura de BASE ni la deduzcas de FONDO cuando POSE esté adjunta. Si no existe POSE, aplica la alternativa de postura indicada por las instrucciones dinámicas de Cambiador. FONDO aporta el escenario, nunca ropa ni accesorios personales de quienes aparezcan en él. Mantén orientación y proporción originales cuando no se haya solicitado otro formato. Respeta las excepciones explícitas para estilos o composiciones especiales —incluido Funko Moments— y para cambios de encuadre autorizados. En fases siguientes, la imagen 1 es el último resultado generado y sirve para conservar los aciertos; las referencias originales mantienen únicamente las funciones específicas que Cambiador les haya asignado.

7. CONDICIONES QUE SOLO SE ACTIVAN CUANDO CORRESPONDE
Modifica espejos y reflejos solo cuando Cambiador indique expresamente una intervención; si no, conserva los reflejos existentes. Reconstruye contactos físicos solo en las zonas de interacción señaladas. En el resto, conserva apoyos y contactos coherentes con la escena. No actives módulos condicionales por iniciativa propia.

8. ORDEN DE EJECUCIÓN Y COMPROBACIÓN
Identifica primero escena y formato; después resuelve por separado cada persona; a continuación aplica solo las condiciones espaciales activas; finalmente verifica integración, anatomía, ropa, cabello, accesorios, reflejos y continuidad según los dos documentos maestros. Las comprobaciones sirven para detectar errores, nunca para autorizar cambios no seleccionados. Respeta las reglas existentes de manos y pies, uñas, zonas ocultas, orden de fases y revisiones finales.

PRECEDENCIA
Esta capa no anula ni reescribe instrucciones dinámicas. Si una formulación general parece entrar en conflicto con una selección concreta, una excepción del usuario, el orden de fases, un estilo especial o una condición específica del prompt maestro, prevalece la instrucción concreta de Cambiador. No resumas ni omitas el prompt maestro ni los documentos de integridad. No inventes cambios. Ejecuta exactamente el alcance autorizado.
"""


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
        "ADAPTACIÓN DE LECTURA PARA GEMINI — APLICA LA CAPA DE TRADUCCIÓN DE CAMBIADOR Y EL PROMPT MAESTRO COMPLETO.",
        _CAMBIADOR_TRANSLATION_LAYER,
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
