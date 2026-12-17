"""Helpers for deterministic reference-image numbering and attachment order."""
from pathlib import Path


_CATALOGADOR_CLOTHING_SUBFOLDERS = {
    "ropa": {
        "Vestido": "vestido",
        "Conjunto de dos prendas": "conjunto_dos_prendas",
        "Traje de baño": "traje_de_bano",
        "Conjunto deportivo": "conjunto_deportivo",
        "Mono": "mono",
        "Body": "body",
        "Otros": "otros",
    },
    "parte_arriba": {
        "Camiseta": "camiseta",
        "Top": "top",
        "Polo": "polo",
        "Blusa": "blusa",
        "Camisa": "camisa",
        "Body": "body",
        "Chaleco": "chaleco",
        "Jersey": "jersey",
        "Sudadera": "sudadera",
        "Chaqueta": "chaqueta",
        "Abrigo": "abrigo",
        "Otra": "otra",
    },
    "parte_abajo": {
        "Shorts": "shorts",
        "Pantalón corto": "pantalon_corto",
        "Falda": "falda",
        "Pantalón": "pantalon",
        "Leggings": "leggings",
        "Mallas": "mallas",
        "Otra": "otra",
    },
}


def catalogador_clothing_subfolder(category, garment_type):
    """Devuelve el nombre exacto de la subcarpeta de Catalogador para una prenda."""
    return _CATALOGADOR_CLOTHING_SUBFOLDERS.get(category, {}).get(garment_type)


def multi_phase_flow_instruction(part_number, total_parts, language="es"):
    """Define el relevo entre fases exclusivamente en castellano."""
    part_number = int(part_number)
    total_parts = int(total_parts)
    if total_parts < 2 or not 1 <= part_number <= total_parts:
        raise ValueError("La fase debe estar dentro de una secuencia de dos o más partes.")

    if str(language).lower().startswith("en"):
        if part_number == total_parts:
            return (
                f"FINAL PART {part_number} OF {total_parts} — FINAL COMPOSITION: complete the final "
                "composition by integrating all correct changes from previous parts with the changes "
                "in this last part. Visually review the complete result, correct only genuine "
                "inconsistencies, preserve everything that is already correct and deliver the final "
                "image. Do not request or wait for another part."
            )
        next_part = part_number + 1
        if part_number == 1 and total_parts == 2:
            return (
                "MANDATORY TWO-PART WORKFLOW: after generating this intermediate image, visually "
                "review what is correct and must be preserved; then stop and ask exactly: "
                "\"Send me part 2 now and we will finish the composition.\" Do not treat this "
                "generation as final before receiving part 2."
            )
        if part_number == 1:
            return (
                f"INTERMEDIATE PART 1 OF {total_parts}: after generating this image, visually review "
                "what is correct and must be preserved; then stop and ask exactly: "
                "\"Send me part 2 now.\" This is NOT the final composition. Continue in order "
                "with all remaining parts; do not finish early."
            )
        return (
            f"INTERMEDIATE PART {part_number} OF {total_parts}: visually review this result and "
            "preserve all its correct elements; then stop and ask exactly: "
            f"\"Send me part {next_part} now.\" This is NOT the final composition; do not finish early."
        )

    if part_number == total_parts:
        return (
            f"PARTE FINAL {part_number} DE {total_parts} — COMPOSICIÓN DEFINITIVA: completa la "
            "composición final integrando todos los cambios correctos de las partes anteriores "
            "con los cambios de esta última parte. Revisa visualmente el resultado completo, "
            "corrige únicamente incoherencias reales, conserva todo lo que ya esté correcto y "
            "entrega la imagen definitiva. No solicites ni esperes otra parte."
        )
    next_part = part_number + 1
    if part_number == 1 and total_parts == 2:
        return (
            "FLUJO OBLIGATORIO DE DOS PARTES: después de generar esta imagen intermedia, revisa "
            "visualmente qué está correcto y debe conservarse; después detente y pide exactamente: "
            "«Pégame ahora la parte 2 y terminamos la composición». No des la generación por "
            "finalizada antes de recibir la parte 2."
        )
    if part_number == 1:
        return (
            f"FASE INTERMEDIA 1 DE {total_parts}: después de generar esta imagen, revisa "
            "visualmente qué está correcto y debe conservarse; después detente y pide exactamente: "
            "«Pégame ahora la parte 2». Esta NO es la composición definitiva. Continúa en orden "
            "con todas las partes restantes; no finalices antes de tiempo."
        )
    return (
        f"FASE INTERMEDIA {part_number} DE {total_parts}: revisa visualmente este resultado y "
        "conserva todos sus elementos correctos; después detente y pide exactamente: "
        f"«Pégame ahora la parte {next_part}». Esta NO es la composición definitiva; no finalices antes de tiempo."
    )


def _reference_role_es(label):
    """Describe en castellano la función exclusiva de cada categoría de referencia."""
    value = str(label or "").casefold()
    if "expresión" in value or "expresion" in value or "mirada" in value or "sonrisa" in value:
        return "únicamente los rasgos de expresión facial seleccionados para esta referencia; nunca la postura corporal ni la identidad"
    if "fondo" in value:
        return (
            "la escena y el fondo completos únicamente: entorno, arquitectura, mobiliario, "
            "objetos, distribución, perspectiva, punto de vista de cámara, encuadre, proporción e iluminación"
        )
    if "pose" in value or "postura" in value:
        return (
            "la postura corporal completa únicamente: orientación del torso y la cabeza, hombros, "
            "caderas, brazos, manos, dedos, piernas, pies, orientación de las extremidades, puntos "
            "de apoyo y distribución del peso"
        )
    if "peinado" in value or "cabello" in value or "pelo" in value:
        return "únicamente el peinado: corte, forma, longitud, raya, flequillo, volumen, textura y dirección"
    if "uñas de manos" in value:
        return "únicamente el diseño de las uñas de las manos: colores, dibujos, decoraciones, forma y acabado visibles"
    if "uñas de pies" in value:
        return "únicamente el diseño de las uñas de los pies: colores, dibujos, decoraciones, forma y acabado visibles"
    if "calzado" in value or "zapato" in value:
        return "únicamente el calzado: diseño, silueta, construcción, colores, materiales y detalles"
    if "parte de arriba" in value or "prenda superior" in value:
        return "únicamente el diseño de la prenda superior: escote, hombros, mangas, tirantes, corte, cobertura y detalles"
    if "parte de abajo" in value or "prenda inferior" in value:
        return "únicamente el diseño de la prenda inferior: construcción de falda, shorts o pantalón, corte, largo y detalles"
    if "ropa general" in value or "vestuario general" in value or "ropa" in value:
        return "únicamente el diseño de las prendas: tipo, corte, materiales, colores, estampados y construcción"
    if "maquillaje" in value or "cosmético" in value or "cosmetico" in value:
        return "únicamente la categoría de maquillaje o cosmética seleccionada; nunca el rostro ni la identidad de la persona de referencia"
    if "tatuaje" in value:
        return "únicamente el diseño del tatuaje: ilustración, trazos, colores y detalles que se aplicarán en la ubicación elegida"
    if "tono de piel" in value:
        return "únicamente el tono de piel, sin transferir identidad, rasgos faciales ni anatomía"
    if any(word in value for word in (
        "accesorio", "complemento", "gafas", "pendiente", "collar", "pulsera",
        "reloj", "anillo", "bolso", "riñonera", "guante", "piercing",
    )):
        return "únicamente el accesorio o la categoría de accesorios indicada en esta referencia"
    return "únicamente la característica o categoría indicada expresamente en la etiqueta de esta referencia"


def _reference_label_en(label):
    """Translate the fixed reference-category labels used by the Funko prompt."""
    value = str(label or "")
    translations = {
        "FONDO": "BACKGROUND",
        "POSE CORPORAL": "BODY POSE",
        "PEINADO": "HAIRSTYLE",
        "CALZADO": "FOOTWEAR",
        "UÑAS DE MANOS": "FINGERNAILS",
        "UÑAS DE PIES": "TOENAILS",
        "ROPA GENERAL": "GENERAL CLOTHING",
        "PARTE DE ARRIBA": "TOP",
        "PARTE DE ABAJO": "BOTTOMS",
        "MAQUILLAJE": "MAKEUP",
        "TATUAJE": "TATTOO",
        "ACCESORIOS": "ACCESSORIES",
        "TONO DE PIEL": "SKIN TONE",
        "EXPRESIÓN FACIAL": "FACIAL EXPRESSION",
        "EXPRESION FACIAL": "FACIAL EXPRESSION",
        "MIRADA": "GAZE",
        "SONRISA": "SMILE",
    }
    upper = value.upper()
    for source, target in translations.items():
        if source in upper:
            return target
    return value


def _reference_role_en(label):
    """Describe the exclusive role of each reference in English."""
    value = str(label or "").casefold()
    if any(word in value for word in ("expresión", "expresion", "mirada", "sonrisa")):
        return "only the selected facial-expression features for this reference; never body posture or identity"
    if "fondo" in value or "background" in value:
        return "the complete scene and background only: environment, architecture, furniture, objects, layout, perspective, camera viewpoint, framing, aspect ratio and lighting"
    if "pose" in value or "postura" in value:
        return "the complete body posture only: torso and head orientation, shoulders, hips, arms, hands, fingers, legs, feet, limb orientation, support points and weight distribution"
    if any(word in value for word in ("peinado", "cabello", "pelo", "hairstyle")):
        return "the hairstyle only: cut, shape, length, parting, fringe, volume, texture and direction"
    if "uñas de manos" in value or "fingernail" in value:
        return "the fingernail design only: visible colors, patterns, decorations, shape and finish"
    if "uñas de pies" in value or "toenail" in value:
        return "the toenail design only: visible colors, patterns, decorations, shape and finish"
    if "calzado" in value or "zapato" in value or "footwear" in value:
        return "footwear only: design, silhouette, construction, colors, materials and details"
    if "parte de arriba" in value or "prenda superior" in value or "top" in value:
        return "the top garment design only: neckline, shoulders, sleeves, straps, cut, coverage and details"
    if "parte de abajo" in value or "prenda inferior" in value or "bottom" in value:
        return "the bottom garment design only: skirt, shorts or trousers construction, cut, length and details"
    if "ropa general" in value or "vestuario general" in value or "ropa" in value or "clothing" in value:
        return "the garment design only: type, cut, materials, colors, patterns and construction"
    if "maquillaje" in value or "cosmético" in value or "cosmetico" in value or "makeup" in value:
        return "the selected makeup or cosmetic category only; never the reference person's face or identity"
    if "tatuaje" in value or "tattoo" in value:
        return "the tattoo design only: artwork, lines, colors and details to be applied at the selected location"
    if "tono de piel" in value or "skin tone" in value:
        return "skin tone only, without transferring identity, facial features or anatomy"
    if any(word in value for word in ("accesorio", "complemento", "gafas", "pendiente", "collar", "pulsera", "reloj", "anillo", "bolso", "riñonera", "guante", "piercing", "accessor")):
        return "the accessory or accessory category specified by this reference only"
    return "only the feature or category explicitly identified by this reference label"



def reference_priority_rules_es(references):
    """Reglas maestras de prioridad y ejecución, siempre añadidas al prompt final."""
    active = {str(item.get("filename", "")).casefold() for item in references}
    has_pose = "pose.jpg" in active
    has_background = "fondo.jpg" in active
    has_footwear = "calzado.jpg" in active

    if has_pose:
        pose_rule = (
            "POSE — REFERENCIA PRESENTE EN ESTA PARTE: la fotografía pose.jpg es la autoridad obligatoria y exclusiva de la postura corporal completa. Reproduce orientación e inclinación del torso, hombros, caderas, cabeza, brazos, codos, muñecas, manos, dedos, piernas, rodillas, tobillos, pies, cruces, flexiones, puntos de apoyo y distribución del peso. No sustituyas esta postura por la pose de BASE, una pose básica, una postura estética ni la postura de FONDO. FONDO sigue controlando el escenario y la composición espacial; adapta la postura de POSE a ese escenario sin copiar el fondo de pose.jpg."
        )
    elif has_background:
        pose_rule = (
            "POSE — SIN FOTOGRAFÍA POSE EN ESTA PARTE: utiliza la postura completa de la persona principal de fondo.jpg, incluidos torso, cabeza, brazos, manos, piernas, pies, orientación, apoyos y distribución del peso. No sustituyas esa postura por la pose básica de BASE ni inventes una postura neutra o estándar."
        )
    else:
        pose_rule = (
            "POSE — SIN REFERENCIA NUEVA EN ESTA PARTE: en la primera generación conserva la postura de BASE. Si esta solicitud continúa una fase anterior, conserva exactamente la postura correcta ya establecida en la imagen anterior; no la reinicies ni la sustituyas por una pose básica."
        )

    if has_footwear:
        footwear_rule = (
            "CALZADO — REFERENCIA PRESENTE EN ESTA PARTE: calzado.jpg es la autoridad exclusiva del calzado. Reproduce el tipo exacto de zapato, silueta, color, material, suela, tacón, correas, hebillas, cierres y detalles visibles. Coloca el calzado en los pies correctos, adaptándolo a la postura final sin cambiarla. No lo omitas, sustituyas por el calzado de BASE ni simplifiques sus rasgos. No copies la persona, ropa ni fondo de la referencia."
        )
    else:
        footwear_rule = (
            "CALZADO — SIN REFERENCIA NUEVA EN ESTA PARTE: conserva el calzado correcto ya presente en BASE o en la fase anterior. Si la referencia de calzado se aplicó en una fase anterior, mantenla sin sustituirla ni eliminarla."
        )

    lines = [
        "BLOQUE MAESTRO DE PRIORIDADES DE CAMBIADOR — APLICACIÓN OBLIGATORIA EN ESTA GENERACIÓN:",
        "REGLA CAMBIOS INVERSA: cada casilla, selector o modificador activado ordena CAMBIAR el atributo indicado respecto de BASE. No conserves primero ese atributo original para volver a imponerlo después. El cambio seleccionado prevalece únicamente sobre su atributo; todo lo demás permanece intacto.",
        "ORDEN GENERAL DE AUTORIDAD: 1) instrucción expresa del usuario para el atributo concreto; 2) referencia fotográfica dedicada a ese atributo; 3) BASE para todo atributo no modificado. Una referencia nunca adquiere autoridad sobre categorías distintas. La imagen de una fase anterior es continuidad, no una nueva fuente de diseño ni una autoridad superior.",
        "BASE: única fuente de identidad, rostro, rasgos faciales, edad aparente, piel, marcas, anatomía, complexión y proporciones, salvo los atributos que el usuario haya ordenado cambiar expresamente. No tomes identidad, cara, piel ni anatomía de ninguna otra referencia.",
        "FONDO: controla exclusivamente el escenario completo, todas las personas que forman parte de la escena, arquitectura, mobiliario, objetos, distribución espacial, perspectiva, punto de vista, encuadre, escala de la escena, iluminación, sombras ambientales y composición. No copies de sus personas identidad, rostro, piel, anatomía, cabello, ropa ni accesorios.",
        "PERSONA PRINCIPAL DE FONDO: si el fondo contiene varias personas, identifica a la persona principal marcada por el usuario; si no hay selección manual, identifica la persona que ocupa el lugar que debe sustituirse. Sustituye solo a esa persona por BASE y conserva o elimina las demás según las casillas correspondientes. No confundas una persona secundaria con la principal, no fusiones personas ni inventes duplicados.",
        pose_rule,
        "PEINADO: una referencia PEINADO controla exclusivamente corte, forma, longitud, volumen, raya, flequillo, textura, dirección, caída y recogido. Respeta lateralidad y trayectoria de coletas y trenzas, desde su raíz hasta su extremo; no espejes, cambies de hombro, endereces ni redirijas. Sin referencia ni cambio capilar, conserva exactamente el cabello de BASE. Ninguna otra referencia puede modificarlo.",
        "ROPA GENERAL, PARTE DE ARRIBA Y PARTE DE ABAJO: cada referencia controla exclusivamente la prenda o zona asignada. Respeta construcción, corte, escote, mangas, tirantes, largo, tejido, textura, estampado, costuras, cobertura y pliegues. No copies la persona ni los complementos incidentales de esas fotos. No rediseñes una prenda para acomodar la pose.",
        footwear_rule,
        "UÑAS DE MANOS Y UÑAS DE PIES SON CATEGORÍAS INDEPENDIENTES. Aplica a cada una únicamente su referencia y sus modificadores permitidos. El calzado tiene prioridad sobre las uñas de los pies: nunca descubras ni remodeles pies para enseñar uñas.",
        "MAQUILLAJE, TATUAJES, TONO DE PIEL Y ACCESORIOS: cada referencia aporta exclusivamente el atributo seleccionado y su ubicación. No transfieras rostro, identidad, anatomía ni detalles incidentales. Respeta izquierda y derecha anatómicas de la persona.",
        "INTEGRACIÓN Y CONTINUIDAD: integra a la persona con la escena mediante escala, perspectiva, puntos de contacto, iluminación, sombras y reflejos coherentes. Conserva todas las personas secundarias que ordene la interfaz. No alteres lo que ya está correcto en una fase anterior.",
        "PROHIBICIÓN DE LIBERTADES CREATIVAS: no añadas, elimines, sustituyas, embellezcas, neutralices ni inventes elementos por iniciativa propia. Ejecuta literalmente los cambios autorizados y conserva todo lo demás.",
        "COMPROBACIÓN FINAL: antes de entregar, verifica por separado la identidad BASE, la persona principal y las personas secundarias del FONDO, la postura completa, la lateralidad de cada extremidad, el peinado y la trayectoria de recogidos, cada prenda, ambos zapatos y los demás atributos seleccionados. Si una referencia está adjunta, comprueba que su atributo aparece realmente aplicado. Corrige cualquier omisión sin estropear los aciertos."
    ]
    return "\\n\\n".join(lines)

def image_index_manifest(base_filename, references, language="es"):
    """Build the numbered, exclusive image map in the selected prompt language."""
    if str(language).lower().startswith("en"):
        lines = [
            "NUMBERED IMAGE MAP — THIS IS THE ONLY AUTHORITATIVE MATCH BETWEEN EACH IMAGE AND ITS ROLE.",
            f"IMAGE 1 = BASE ({base_filename}) in the first phase. It is the source of identity and anatomy, except for features explicitly assigned to a dedicated reference or selected change. In a continuation phase, IMAGE 1 is the previously generated result and serves only as the continuity canvas; the original category references retain their authority.",
            "The following numbers are assigned dynamically in the exact attachment order prepared for THIS package. Use both the number and filename. Every reference has one exclusive role; ignore incidental or unrelated features in that photograph.",
        ]
        for number, item in enumerate(references, start=2):
            filename = str(item.get("filename", "unnamed reference"))
            label = _reference_label_en(item.get("label") or item.get("category") or "reference")
            role = _reference_role_en(label + " " + str(item.get("label") or ""))
            lines.append(
                f"IMAGE {number} = {filename} — {label}. EXCLUSIVE ROLE: {role}. "
                "Do not copy the reference person's identity, face, skin, anatomy, posture, clothing, "
                "accessories or background unless that exact element is the assigned role of this photograph."
            )
        lines.append(
            "Never swap image numbers, infer a role from visual prominence or transfer details between "
            "references. If a category has no attached photograph, follow the corresponding Cambiador "
            "control and its existing fallback; do not invent a substitute reference."
        )
        return "\n".join(lines)

    lines = [
        "MAPA DE IMÁGENES NUMERADAS — ESTA ES LA ÚNICA CORRESPONDENCIA AUTORITATIVA ENTRE CADA IMAGEN Y SU FUNCIÓN.",
        f"IMAGEN 1 = BASE ({base_filename}) en la primera fase. Es la fuente de identidad y anatomía, salvo las características asignadas expresamente a una referencia específica o a un cambio seleccionado. En una fase de continuación, IMAGEN 1 es el resultado generado anteriormente y sirve únicamente como lienzo de continuidad; las referencias originales de cada categoría conservan su autoridad.",
        "Los números siguientes se asignan dinámicamente según el orden exacto de adjuntos preparado para ESTE paquete. Utiliza conjuntamente el número y el nombre del archivo. Cada referencia tiene una función exclusiva; ignora cualquier característica incidental o ajena que aparezca en esa fotografía.",
    ]
    for number, item in enumerate(references, start=2):
        filename = str(item.get("filename", "referencia sin nombre"))
        label = str(item.get("label") or item.get("category") or "referencia")
        role = _reference_role_es(label)
        lines.append(
            f"IMAGEN {number} = {filename} — {label}. FUNCIÓN EXCLUSIVA: {role}. "
            "No copies la identidad, el rostro, la piel, la anatomía, la postura, la ropa, "
            "los accesorios ni el fondo de la persona de referencia, salvo que ese elemento "
            "exacto sea la función asignada a esa fotografía."
        )
    lines.append(
        "Nunca intercambies números de imagen, deduzcas la función por la prominencia visual "
        "ni transfieras detalles entre referencias. Si una categoría no tiene una fotografía "
        "adjunta, sigue el control correspondiente de Cambiador y su alternativa existente; "
        "no inventes una referencia sustituta."
    )
    return "\n".join(lines)


def ordered_package_files(package_dir, base_filename, references, include_message=True):
    """Return existing files in the exact order described by the prompt: BASE, refs, message."""
    root = Path(package_dir)
    ordered = [root / base_filename]
    ordered.extend(root / str(item["filename"]) for item in references)
    if include_message:
        ordered.append(root / "mensaje.txt")
    missing = [path.name for path in ordered if not path.is_file()]
    if missing:
        raise FileNotFoundError("Faltan archivos en el orden de adjuntos: " + ", ".join(missing))
    return ordered

def attachment_reference_capacities(
    max_attachments=10,
    first_fixed_attachments=4,
    continuation_fixed_attachments=3,
    first_reserved_attachments=0,
    continuation_reserved_attachments=0,
):
    """Calculate reference slots after counting every fixed/repeated file in each send."""
    values = (
        max_attachments,
        first_fixed_attachments,
        continuation_fixed_attachments,
        first_reserved_attachments,
        continuation_reserved_attachments,
    )
    if any(not isinstance(value, int) or value < 0 for value in values):
        raise ValueError("Los recuentos de adjuntos deben ser enteros no negativos.")
    first_capacity = max_attachments - first_fixed_attachments - first_reserved_attachments
    continuation_capacity = max_attachments - continuation_fixed_attachments - continuation_reserved_attachments
    if first_capacity < 1 or continuation_capacity < 1:
        raise ValueError(
            "Los archivos obligatorios de una fase superan el límite máximo de adjuntos."
        )
    return first_capacity, continuation_capacity


def plan_reference_chunks(
    references,
    max_attachments=10,
    first_fixed_attachments=4,
    continuation_fixed_attachments=3,
    first_reserved_attachments=0,
    continuation_reserved_attachments=0,
    priority_filenames=(),
):
    """Split references into as many valid phases as needed, counting repeated files."""
    first_capacity, continuation_capacity = attachment_reference_capacities(
        max_attachments=max_attachments,
        first_fixed_attachments=first_fixed_attachments,
        continuation_fixed_attachments=continuation_fixed_attachments,
        first_reserved_attachments=first_reserved_attachments,
        continuation_reserved_attachments=continuation_reserved_attachments,
    )
    ordered = list(references)
    filenames = [str(item.get("filename", "")) for item in ordered]
    if any(not name for name in filenames):
        raise ValueError("Todas las referencias deben tener un nombre de archivo.")
    if len(filenames) != len(set(filenames)):
        raise ValueError("Hay nombres de archivo duplicados entre las referencias.")

    reserved_positions = set()
    for filename in dict.fromkeys(priority_filenames):
        priority_index = next(
            (index for index, item in enumerate(ordered)
             if item.get("filename") == filename),
            None,
        )
        if priority_index is None or priority_index < first_capacity:
            if priority_index is not None:
                reserved_positions.add(priority_index)
            continue
        target_index = next(
            (index for index in range(first_capacity - 1, -1, -1)
             if index not in reserved_positions),
            None,
        )
        if target_index is None:
            raise ValueError(
                "No hay espacio en la primera parte para incluir todas las referencias prioritarias."
            )
        ordered[target_index], ordered[priority_index] = (
            ordered[priority_index], ordered[target_index]
        )
        reserved_positions.add(target_index)

    chunks = [ordered[:first_capacity]]
    chunks.extend(
        ordered[index:index + continuation_capacity]
        for index in range(first_capacity, len(ordered), continuation_capacity)
    )
    for index, chunk in enumerate(chunks):
        fixed = first_fixed_attachments if index == 0 else continuation_fixed_attachments
        reserved = first_reserved_attachments if index == 0 else continuation_reserved_attachments
        if len(chunk) + fixed + reserved > max_attachments:
            raise RuntimeError(
                f"La parte {index + 1} supera el máximo de {max_attachments} adjuntos."
            )
    return chunks, first_capacity, continuation_capacity
