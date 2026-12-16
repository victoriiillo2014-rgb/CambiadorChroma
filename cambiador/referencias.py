"""Helpers for deterministic reference-image numbering and attachment order."""
from pathlib import Path


def multi_phase_flow_instruction(part_number, total_parts, language="es"):
    """Define el relevo entre fases y reserva la composición definitiva para la última."""
    part_number = int(part_number)
    total_parts = int(total_parts)
    if total_parts < 2 or not 1 <= part_number <= total_parts:
        raise ValueError("La fase debe estar dentro de una secuencia de dos o más partes.")

    if language == "en":
        if part_number == total_parts:
            return (
                f"FINAL PART {part_number} OF {total_parts} — DEFINITIVE COMPOSITION: "
                "complete the final composition by integrating all successful previous changes "
                "with the changes in this last part. Visually review the whole result, correct only "
                "genuine inconsistencies, preserve everything already correct, and deliver the "
                "definitive image. Do not request or wait for another part."
            )
        next_part = part_number + 1
        if part_number == 1 and total_parts == 2:
            return (
                "MANDATORY TWO-PART HANDOFF: after generating this intermediate image, visually "
                "check what is correct and must be preserved, then stop and ask exactly: "
                "“Paste Part 2 now; then we will finish the composition.” Do not declare the task "
                "finished before receiving Part 2."
            )
        if part_number == 1:
            return (
                f"INTERMEDIATE PHASE 1 OF {total_parts}: after generating this image, visually "
                "check what is correct and must be preserved, then stop and ask exactly: "
                "“Paste Part 2 now.” This is not the definitive composition. Continue in order "
                "through every remaining part; do not finish early."
            )
        return (
            f"INTERMEDIATE PHASE {part_number} OF {total_parts}: visually check this result, "
            "preserve all correct elements, then stop and ask exactly: "
            f"“Paste Part {next_part} now.” This is not the definitive composition; do not finish early."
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


def _reference_role_en(label):
    """Describe the exclusive role of one reference category for the numbered image map."""
    value = str(label or "").casefold()
    if "expresión" in value or "expresion" in value or "expression" in value or "mirada" in value or "smile" in value:
        return "only the selected facial expression features named by this reference; not body posture or identity"
    if "fondo" in value or "background" in value:
        return (
            "the complete scene and background only: environment, architecture, furniture, "
            "objects, layout, perspective, camera viewpoint, framing, aspect ratio and lighting"
        )
    if "pose" in value or "postura" in value:
        return (
            "the complete body posture only: torso and head direction, shoulders, hips, arms, "
            "hands, fingers, legs, feet, limb orientation, contact points and weight distribution"
        )
    if "peinado" in value or "hairstyle" in value or "hair" in value:
        return "hairstyle only: cut, shape, length, parting, fringe, volume, texture and direction"
    if "uñas de manos" in value or "nails of hands" in value:
        return "fingernail design only: visible nail colors, patterns, decorations, shape and finish"
    if "uñas de pies" in value or "toenails" in value:
        return "toenail design only: visible toenail colors, patterns, decorations, shape and finish"
    if "calzado" in value or "footwear" in value or "shoe" in value:
        return "footwear only: shoe design, silhouette, construction, colors, materials and details"
    if "parte de arriba" in value or "prenda de arriba" in value or "prenda superior" in value or "upper garment" in value or "top garment" in value:
        return "upper-garment design only: neckline, shoulders, sleeves, straps, cut, coverage and details"
    if "parte de abajo" in value or "prenda de abajo" in value or "prenda inferior" in value or "lower garment" in value:
        return "lower-garment design only: skirt, shorts or trousers construction, cut, length and details"
    if "ropa general" in value or "vestuario general" in value or "clothing" in value or "outfit" in value:
        return "clothing design only: garments, cuts, materials, colors, patterns and construction"
    if "maquillaje" in value or "makeup" in value or "cosmetic" in value:
        return "the selected makeup or cosmetic category only; not the reference person's face or identity"
    if "tatuaje" in value or "tattoo" in value:
        return "tattoo artwork only: the design, linework, colors and details to be applied at the user-selected location"
    if "tono de piel" in value or "skin tone" in value:
        return "skin tone only, without transferring identity, facial features or anatomy"
    if "expresión" in value or "expression" in value or "mirada" in value or "smile" in value:
        return "only the specific facial expression or feature named by this reference"
    if any(word in value for word in (
        "accesorio", "complemento", "gafas", "pendiente", "collar", "pulsera",
        "reloj", "anillo", "bolso", "riñonera", "guante", "piercing",
        "accessory", "glasses", "earring", "necklace", "bracelet", "watch",
        "ring", "bag", "glove",
    )):
        return "only the specific accessory or accessory category named by this reference"
    return "only the feature or category explicitly named in this reference label"


def image_index_manifest(base_filename, references, language="es"):
    """Build the exact per-package image numbering and exclusive role map."""
    if language == "en":
        lines = [
            "NUMBERED IMAGE ROLE MAP — THIS IS THE SINGLE AUTHORITATIVE IMAGE-TO-ROLE INDEX.",
            f"IMAGE 1 = BASE ({base_filename}) in the first phase. It is the identity and anatomy source, except for any feature explicitly assigned to a dedicated reference or selected change. In a continuation phase, IMAGE 1 is the previous generated result and is a continuity canvas only; the original category references below retain their authority.",
            "The following numbers are assigned dynamically from the exact attachment order prepared for THIS package. Use the number and filename together. Each reference has one exclusive role; ignore every incidental or unrelated feature visible in that photograph.",
        ]
        for number, item in enumerate(references, start=2):
            filename = str(item.get("filename", "unnamed reference"))
            label = str(item.get("label") or item.get("category") or "reference")
            role = _reference_role_en(label) if language == "en" else ""
            lines.append(
                f"IMAGE {number} = {filename} — {label}. EXCLUSIVE ROLE: {role}. "
                "Do not copy the reference person's identity, face, skin, anatomy, pose, clothing, accessories or background unless that exact item is the assigned role."
            )
        lines.append(
            "Never swap image numbers, infer a role from visual prominence, or transfer details between references. "
            "If a category has no attached reference, follow the corresponding Cambiador control and its existing fallback; do not invent a substitute."
        )
    else:
        lines = [
            "MAPA DE ÍNDICES / ORDEN DE ADJUNTOS — utiliza esta correspondencia exacta entre archivo e imagen.",
            f"IMAGEN 1 = BASE ({base_filename}) en la primera fase; en una continuación, imagen 1 significa el resultado generado anteriormente.",
            "Los archivos de referencia siguientes siguen exactamente el orden de adjuntos que prepara Cambiador. Comprueba tanto el número de imagen como el nombre de archivo; nunca adivines ni intercambies índices.",
        ]
        for number, item in enumerate(references, start=2):
            filename = str(item.get("filename", "referencia sin nombre"))
            label = str(item.get("label") or item.get("category") or "referencia")
            lines.append(f"IMAGEN {number} = {filename} — {label}. Esta imagen controla únicamente esa categoría.")
        lines.append("Si la plataforma receptora muestra una numeración visual diferente, utiliza el nombre exacto del archivo y la descripción de categoría como correspondencia autoritativa; nunca transfieras contenido entre referencias.")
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
