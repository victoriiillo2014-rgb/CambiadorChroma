"""Helpers for deterministic reference-image numbering and attachment order."""
from pathlib import Path


def image_index_manifest(base_filename, references, language="es"):
    """Build a human-readable image-index map matching the ordered files in the package."""
    if language == "en":
        lines = [
            "IMAGE INDEX / ATTACHMENT MAP — use this exact filename-to-image mapping.",
            f"IMAGE 1 = BASE ({base_filename}) in the first step; in a continuation step, image 1 means the previous generated result.",
            "The reference files below follow the exact attachment order used by Cambiador. Match BOTH the image number and filename; never guess or swap indexes.",
        ]
        for number, item in enumerate(references, start=2):
            filename = str(item.get("filename", "unnamed reference"))
            label = str(item.get("label") or item.get("category") or "reference")
            lines.append(f"IMAGE {number} = {filename} — {label}. This image controls only that assigned category.")
        lines.append("If the receiving platform displays a different visual numbering, use the exact filename and category description as the authoritative mapping; never transfer content between references.")
    else:
        lines = [
            "MAPA DE ÍNDICES / ORDEN DE ADJUNTOS — utiliza esta correspondencia exacta entre archivo e imagen.",
            f"IMAGEN 1 = BASE ({base_filename}) en el primer paso; en una continuación, imagen 1 significa el resultado generado anteriormente.",
            "Los archivos de referencia siguientes siguen exactamente el orden de adjuntos que prepara Cambiador. Comprueba tanto el número de imagen como el nombre de archivo; nunca adivines ni intercambies índices.",
        ]
        for number, item in enumerate(references, start=2):
            filename = str(item.get("filename", "referencia sin nombre"))
            label = str(item.get("label") or item.get("category") or "referencia")
            lines.append(f"IMAGEN {number} = {filename} — {label}. Esta imagen controla únicamente esa categoría asignada.")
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
