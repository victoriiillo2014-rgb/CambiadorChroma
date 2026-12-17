"""Helpers for deterministic reference-image numbering and attachment order."""
from pathlib import Path



def multi_phase_flow_instruction(part_number, total_parts, language="es"):
    """Define exclusivamente en castellano el relevo entre fases."""
    part_number = int(part_number)
    total_parts = int(total_parts)
    if total_parts < 2 or not 1 <= part_number <= total_parts:
        raise ValueError("La fase debe estar dentro de una secuencia de dos o más partes.")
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
    if any(word in value for word in ("parte de abajo", "prenda inferior", "pantalón corto", "mallas")):
        return "únicamente el diseño de la prenda inferior: construcción de falda, pantalón corto o pantalón, corte, largo y detalles"
    if "ropa general" in value or "vestuario general" in value or "ropa" in value or "maillot" in value:
        return "únicamente el diseño de las prendas: tipo, corte, materiales, colores, estampados y construcción"
    if "maquillaje" in value or "cosmético" in value or "cosmetico" in value:
        return "únicamente la categoría de maquillaje o cosmética seleccionada; nunca el rostro ni la identidad de la persona de referencia"
    if "tatuaje" in value:
        return "únicamente el diseño del tatuaje: ilustración, trazos, colores y detalles que se aplicarán en la ubicación elegida"
    if "tono de piel" in value:
        return "únicamente el tono de piel, sin transferir identidad, rasgos faciales ni anatomía"
    if any(word in value for word in (
        "accesorio", "complemento", "gafas", "pendiente", "collar", "pulsera",
        "reloj", "anillo", "bolso", "riñonera", "guante", "piercing", "perforación",
    )):
        return "únicamente el accesorio o la categoría de accesorios indicada en esta referencia"
    return "únicamente la característica o categoría indicada expresamente en la etiqueta de esta referencia"



def image_index_manifest(base_filename, references, language="es"):
    """Construye en castellano el mapa numerado y exclusivo de imágenes."""
    lines = [
        "MAPA DE IMÁGENES NUMERADAS — ESTA ES LA ÚNICA CORRESPONDENCIA AUTORITATIVA ENTRE CADA IMAGEN Y SU FUNCIÓN.",
        f"IMAGEN 1 = BASE ({base_filename}) en la primera fase. Es la fuente de identidad y anatomía, salvo las características asignadas expresamente a una referencia específica o a un cambio seleccionado. En una fase de continuación, IMAGEN 1 es el resultado generado anteriormente y sirve únicamente como lienzo de continuidad; las referencias originales de cada categoría conservan su autoridad.",
        "Los números siguientes se asignan dinámicamente según el orden exacto de adjuntos preparado para ESTE paquete. Utiliza conjuntamente el número y el nombre del archivo. Cada referencia tiene una función exclusiva; ignora cualquier característica incidental o ajena que aparezca en esa fotografía.",
    ]
    for number, item in enumerate(references, start=2):
        filename = str(item.get("filename", "referencia sin nombre"))
        label = str(item.get("label") or item.get("category") or "referencia")
        normalized_label = label.strip().lower()
        for english_label, spanish_label in (
            ("piercing", "Perforación corporal"),
            ("shorts", "Pantalón corto"),
            ("leggings", "Mallas"),
            ("top", "Prenda superior"),
            ("body", "Maillot"),
        ):
            if normalized_label == english_label:
                label = spanish_label
                break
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
    return "\\n".join(lines)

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


def image_attachment_label(filename, number):
    """Etiqueta en castellano que se envía inmediatamente antes de cada fotografía."""
    name = Path(filename).name
    key = name.casefold()
    known = {
        "mono.jpg": "FOTOGRAFÍA BASE: fuente principal de identidad, rostro y anatomía.",
        "original.jpg": "FOTOGRAFÍA BASE o resultado de preparación, según las instrucciones de esta fase.",
        "fondo.jpg": "REFERENCIA DE FONDO: aporta exclusivamente escenario, encuadre, perspectiva e iluminación.",
        "pose.jpg": "REFERENCIA DE POSE: aporta exclusivamente postura, orientación y apoyos corporales.",
        "peinado.jpg": "REFERENCIA DE PEINADO: aporta exclusivamente el cabello; no copies identidad ni rostro.",
        "uñas_manos.jpg": "REFERENCIA DE UÑAS DE MANOS: aporta exclusivamente el diseño de las uñas de las manos.",
        "uñas_pies.jpg": "REFERENCIA DE UÑAS DE PIES: aporta exclusivamente el diseño de las uñas de los pies.",
        "ropa.jpg": "REFERENCIA DE ROPA GENERAL: aporta exclusivamente las prendas y su diseño.",
        "parte_arriba.jpg": "REFERENCIA DE PARTE DE ARRIBA: aporta exclusivamente la prenda superior.",
        "parte_abajo.jpg": "REFERENCIA DE PARTE DE ABAJO: aporta exclusivamente la prenda inferior.",
        "calzado.jpg": "REFERENCIA DE CALZADO: aporta exclusivamente el calzado.",
        "maquillaje.jpg": "REFERENCIA DE MAQUILLAJE: aporta exclusivamente el maquillaje seleccionado.",
        "escenario_preparacion.jpg": "ESCENARIO DE PREPARACIÓN: aporta únicamente la escena temporal descrita para esta fase.",
        "base_original_fondo.jpg": "BASE ORIGINAL COMPLEMENTARIA: consulta solo los elementos de fondo indicados; no sustituye la identidad de continuidad.",
        "fondo_base_original.jpg": "BASE ORIGINAL COMPLEMENTARIA: consulta identidad, pose y escenario solo en los aspectos autorizados por las instrucciones.",
        "base_anatomica_original.jpg": "BASE ANATÓMICA COMPLEMENTARIA: consulta únicamente los rasgos anatómicos que las instrucciones indican conservar.",
        "tono_piel_referencia.jpg": "REFERENCIA DE TONO DE PIEL: aporta exclusivamente tono y subtono de piel.",
    }
    description = known.get(key)
    if description is None:
        if key.startswith("maquillaje_ref_"):
            description = "REFERENCIA DE MAQUILLAJE: aporta exclusivamente la categoría cosmética identificada en las instrucciones."
        elif key.startswith("accesorio_"):
            description = "REFERENCIA DE ACCESORIO: aporta exclusivamente el accesorio y la ubicación indicados en las instrucciones."
        elif key.startswith("tatuaje_"):
            description = "REFERENCIA DE TATUAJE: aporta exclusivamente el diseño del tatuaje y su ubicación indicada."
        else:
            description = "REFERENCIA ESPECÍFICA: utiliza exclusivamente la categoría asignada a este archivo en las instrucciones."
    return (
        f"IMAGEN {int(number)} — ARCHIVO {name}. {description} "
        "Ignora cualquier rasgo incidental de esta fotografía que no pertenezca a esa función."
    )


def attachment_sequence_manifest(files):
    """Describe las fotografías en el mismo orden en que se adjuntan al envío tradicional."""
    image_suffixes = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
    image_files = [Path(filename) for filename in files if Path(filename).suffix.casefold() in image_suffixes]
    if not image_files:
        return ""
    has_base = any(path.name.casefold() in ("mono.jpg", "original.jpg") for path in image_files)
    number = 1 if has_base else 2
    lines = [
        "CORRESPONDENCIA EXACTA DE FOTOGRAFÍAS ADJUNTAS — respeta el orden real de los archivos adjuntos. "
        "En continuaciones, la imagen 1 es el último resultado generado en esta conversación."
    ]
    for path in image_files:
        lines.append(image_attachment_label(path.name, number))
        number += 1
    return "\\n".join(lines)
