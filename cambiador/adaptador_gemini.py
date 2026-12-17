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

5.1. COPIA FIEL DE LA DISPOSICIÓN DEL PEINADO
Cuando exista PEINADO, no te limites a copiar el corte o el nombre del estilo: reproduce cómo está colocado el cabello en esa fotografía concreta. Copia la ubicación de la raya y de las raíces, la dirección en la que se peina desde el cuero cabelludo, hacia dónde se orienta cada sección, la caída de los mechones frontales y laterales, qué mechones pasan por delante o detrás de las orejas y de cada hombro, la distribución del volumen a ambos lados, la silueta exterior y la posición de las puntas. Conserva la lateralidad de la persona de la referencia, no la del observador. No recentres, endereces, espejes, inviertas, gires, ordenes ni rediseñes el cabello por criterio estético. No inventes un peinado alternativo ni cambies hacia dónde cae. Adapta únicamente la raíz y la unión del cabello a la cabeza de BASE; la dirección, disposición, caída y forma visible deben copiarse fielmente de PEINADO. Verifica cada lado y los mechones principales comparándolos con la referencia.

6. ESCENA, ENCUADRE Y CONTINUIDAD
POSE TIENE PRIORIDAD CORPORAL ABSOLUTA: si el mapa de adjuntos incluye POSE, esa fotografía es la autoridad obligatoria de toda la configuración corporal y su silueta. Reproduce exactamente su orientación e inclinación del torso y pelvis, línea de hombros y caderas, posición, flexión y cruce de cada brazo y pierna, codos, muñecas, manos, dedos, rodillas, tobillos, pies, dirección de la cabeza, articulaciones y distribución del peso. La postura de POSE sustituye por completo a la de BASE y a cualquier configuración corporal de la persona principal de FONDO. Antes de colocar a la nueva persona, trata a la persona original de FONDO como completamente retirada: elimina conceptualmente su cuerpo y libera todo el espacio que ocupaba. Antes de colocar a BASE, reconstruye las partes del escenario que quedaban ocultas —pared, suelo, superficies y elementos arquitectónicos— para dejar un entorno continuo y vacío, respetando la perspectiva, iluminación, texturas y objetos ambientales originales. No dejes restos, contornos, sombras residuales ni fragmentos de la persona retirada. Solo después reconstruye e integra desde cero a BASE siguiendo exactamente POSE, sin conservar su silueta, contorno, volumen, posición corporal ni huella postural. Después reconstruye e integra desde cero a BASE siguiendo exactamente POSE. No mezcles posturas ni inventes una intermedia. Mantén la identidad y anatomía de BASE. NO adaptes, comprimas, gires, abras, cierres ni deformes la postura de POSE para encajarla en la silueta, contorno, inclinación, separación de extremidades, proporciones, posición corporal o escala de la persona de FONDO. Esa persona solo sirve para localizar la zona que se sustituye; no es un molde corporal ni determina el tamaño de la nueva figura. Calcula la escala de integración a partir de la perspectiva de cámara y de referencias ambientales como suelo, mobiliario y objetos. Ajusta únicamente los contactos físicos imprescindibles con el escenario, sin modificar la configuración de POSE. FONDO NO PUEDE DECIDIR NI CORREGIR LA POSTURA NI LA SILUETA cuando existe POSE.
FONDO TIENE FUNCIÓN AMBIENTAL EXCLUSIVA: utiliza fondo.jpg solo para escenario, arquitectura, suelo, mobiliario, objetos que formen parte del entorno, distribución espacial, perspectiva, encuadre e iluminación. Está PROHIBIDO copiar de cualquier persona que aparezca en FONDO su postura, silueta, contorno corporal, proporciones, escala corporal, ropa, prendas, calzado, bolsos, mochilas, carteras, cinturones, joyas, gafas, sombreros, peinados, maquillaje, accesorios o cualquier objeto que lleve, vista o sostenga. Esta prohibición es absoluta incluso si el usuario ha activado la conservación de detalles estéticos de la escena: esa opción nunca incluye elementos personales de las personas. No conviertas objetos personales de la persona del fondo en objetos del escenario. La persona de FONDO no es una referencia de cuerpo, vestuario ni accesorios.
Si no existe POSE, aplica únicamente la alternativa de postura indicada por las instrucciones dinámicas de Cambiador. Mantén orientación y proporción originales cuando no se haya solicitado otro formato. Respeta las excepciones explícitas para estilos o composiciones especiales —incluido Funko Moments— y para cambios de encuadre autorizados. En fases siguientes, la imagen 1 es el último resultado generado y sirve para conservar los aciertos; las referencias originales mantienen únicamente las funciones específicas que Cambiador les haya asignado.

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
        "PRIORIDAD 1 — IDENTIDAD Y CONTINUIDAD: en el envío inicial, la fotografía BASE identificada en el mapa es la autoridad de identidad, rostro y rasgos físicos. Reconstruye fielmente su cara real: conserva proporciones, geometría, separación y forma de ojos, nariz, labios, pómulos, mandíbula, mentón, frente, asimetrías, edad aparente, textura, marcas e imperfecciones visibles. No la conviertas en una cara genérica, no la embellezcas, rejuvenezcas, simetrices ni remodeles sus facciones. Ninguna referencia de PEINADO, POSE, ropa o fondo puede aportar rasgos faciales. En una continuación, la imagen 1 es el último resultado generado en esta misma conversación y conserva la identidad y los aciertos ya establecidos. No mezcles identidades ni sustituyas a la protagonista por una persona que aparezca en otra referencia.",
        "PRIORIDAD 2 — FUNCIÓN EXCLUSIVA DE CADA REFERENCIA: utiliza cada fotografía únicamente para la categoría indicada en su etiqueta. No transfieras rostro, cuerpo, piel, ropa, pose, accesorios ni fondo desde una referencia cuando no sean su función asignada. Una categoría sin referencia activa se rige por el prompt maestro y por la fotografía de continuidad; no inventes una fuente alternativa.",
        "PRIORIDAD 3 — POSE Y FONDO, SIN MEZCLAR FUNCIONES: POSE es la autoridad exclusiva de toda la configuración corporal y su silueta; sustituye la postura de BASE y de la persona principal de FONDO. Primero considera completamente retirada a la persona original de FONDO y libera todo el espacio que ocupaba. Antes de colocar a BASE, reconstruye la pared, el suelo y las superficies o elementos arquitectónicos que quedaban ocultos, dejando un escenario continuo y vacío que conserve la perspectiva, iluminación, texturas y objetos ambientales originales. Elimina cualquier resto visual de la persona retirada. Solo después reconstruye desde cero a BASE siguiendo la configuración exacta de POSE, sin conservar su silueta, volumen, contorno ni posición corporal. Después reconstruye desde cero a BASE siguiendo la configuración exacta de POSE. Reproduce la postura de POSE sin adaptarla al contorno, silueta, inclinación, separación de extremidades, proporciones, posición corporal ni escala de la persona de FONDO. No comprimas ni deformes la pose para encajarla en el cuerpo que se retira. Mantén la identidad y anatomía de BASE. La persona de FONDO solo localiza la zona de sustitución; el tamaño de la nueva figura se calcula mediante la perspectiva ambiental y referencias como suelo, mobiliario y objetos. Ajusta únicamente los contactos físicos imprescindibles sin cambiar la postura. FONDO solo aporta escenario, arquitectura, mobiliario, objetos ambientales, perspectiva, encuadre e iluminación. PROHIBIDO extraer de las personas de FONDO postura, silueta, proporciones, escala corporal, ropa, calzado, bolsos, mochilas, carteras, joyas, gafas, sombreros, accesorios, peinados, maquillaje u objetos que lleven, vistan o sostengan. La opción de conservar detalles estéticos no anula esta prohibición. Si no hay POSE, utiliza la alternativa de postura del prompt maestro.",
        "PRIORIDAD 4 — CABELLO: cuando esté adjunta peinado.jpg, esa fotografía determina el cabello y debe copiarse su disposición real, no una interpretación del tipo de peinado. Reproduce exactamente la raya, el punto de nacimiento, la dirección desde la raíz, el sentido hacia el que se peina, la colocación de cada sección, la caída de los mechones, qué zonas pasan delante o detrás de orejas y hombros, la distribución del volumen a ambos lados, la silueta y la posición de las puntas. Respeta la lateralidad de quien lleva el cabello en la referencia. No recentres, espejes, inviertas, gires, endereces ni rediseñes el peinado. Adapta solo la raíz a la cabeza de BASE; la cara y la identidad facial permanecen siempre fieles a BASE. Aplica la regla de color que indique el prompt maestro; conservar el color de BASE no significa conservar su forma o textura. Ninguna fotografía de FONDO puede imponer el cabello.",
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
