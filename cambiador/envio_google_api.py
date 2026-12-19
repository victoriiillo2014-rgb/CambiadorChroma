"""Envío directo a Gemini mediante la API oficial."""
from pathlib import Path
from io import BytesIO
import hashlib

SERVICE_NAME = "Cambiador"
KEY_NAME = "gemini_api_key"
MODEL_NAME = "gemini-3.1-flash-image"


def save_api_key(value):
    import keyring
    value = str(value or "").strip()
    if not value:
        raise ValueError("La clave de API está vacía.")
    keyring.set_password(SERVICE_NAME, KEY_NAME, value)


def get_api_key():
    import keyring
    return keyring.get_password(SERVICE_NAME, KEY_NAME)


def delete_api_key():
    import keyring
    try:
        keyring.delete_password(SERVICE_NAME, KEY_NAME)
    except keyring.errors.PasswordDeleteError:
        pass



def save_generated_image_webp(image, target):
    """Guarda una imagen generada como WebP real, con calidad alta."""
    target = Path(target)
    try:
        image.save(target, format="WEBP", quality=95, method=6)
    except Exception as exc:
        raise RuntimeError(
            "No se pudo guardar la imagen en WebP. Comprueba que Pillow tenga soporte WebP."
        ) from exc
    return str(target)


def has_attached_message_file(files):
    """Indica si el prompt principal ya viaja como archivo de texto adjunto."""
    return any(
        (
            Path(filename).name.casefold() in ("mensaje.txt", "mensaje_gemini.txt")
            or (
                Path(filename).name.casefold().startswith("mensaje_gemini_")
                and Path(filename).suffix.casefold() == ".txt"
            )
        )
        for filename in files
    )


def send_package(chat, files, prompt, output_dir, phase_label=""):
    """Envía reglas e instrucciones y, después, cada etiqueta inmediatamente antes de su fotografía."""
    from google import genai
    from google.genai import types
    from PIL import Image
    from .referencias import image_attachment_label

    key = get_api_key()
    if not key:
        raise RuntimeError("No hay una clave de API de Google guardada. Configúrala en Ajustes.")
    client_chat = chat
    if client_chat is None:
        client = genai.Client(api_key=key)
        client_chat = client.chats.create(
            model=MODEL_NAME,
            config=types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"]),
        )

    text_parts = []
    image_files = []
    image_fingerprints = {}
    duplicate_images = []
    image_sequence_number = 0
    total_bytes = 0
    for filename in files:
        path = Path(filename)
        if not path.is_file():
            raise FileNotFoundError(f"No se encuentra el archivo adjunto: {path.name}")
        data = path.read_bytes()
        total_bytes += len(data)
        if total_bytes > 18 * 1024 * 1024:
            raise RuntimeError("El paquete supera el límite local de 18 MB para este envío.")
        suffix = path.suffix.lower()
        mime = {
            ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
            ".webp": "image/webp", ".txt": "text/plain",
        }.get(suffix)
        if mime is None:
            raise RuntimeError(f"Tipo de archivo no admitido en el paquete: {path.name}")
        if mime == "text/plain":
            text_parts.append(data.decode("utf-8-sig"))
        else:
            image_sequence_number += 1
            fingerprint = hashlib.sha256(data).hexdigest()
            if fingerprint in image_fingerprints:
                first_path, first_number = image_fingerprints[fingerprint]
                duplicate_images.append((path.name, first_path.name, first_number))
            else:
                image_fingerprints[fingerprint] = (path, image_sequence_number)
                image_files.append((path, data, mime, image_sequence_number))

    # Gemini recibe un único texto consolidado: el traductor ya integra los
    # documentos maestros una sola vez junto con las instrucciones dinámicas.
    parts = [types.Part.from_text(text=value) for value in text_parts]
    if not has_attached_message_file(files):
        parts.append(types.Part.from_text(text=str(prompt)))

    # Si hay fotografías idénticas, Gemini recibe una sola copia. Se conserva
    # el índice original de las restantes para que coincida con el mapa del mensaje.
    if duplicate_images:
        omitted = "; ".join(
            f"{duplicate_name} (idéntica a {first_name}, imagen {first_number})"
            for duplicate_name, first_name, first_number in duplicate_images
        )
        parts.append(types.Part.from_text(
            text="CONTROL DE ADJUNTOS: se han omitido únicamente estas fotografías duplicadas "
                 "de contenido idéntico; no falta ninguna referencia visual distinta: " + omitted + ". "
                 "Las etiquetas siguientes conservan la numeración del mapa original."
        ))

    # Cada fotografía única se identifica inmediatamente antes de sus datos binarios.
    has_base = any(path.name.casefold() in ("mono.jpg", "original.jpg") for path, _data, _mime, _number in image_files)
    for path, data, mime, original_number in image_files:
        image_number = original_number if has_base else original_number + 1
        parts.append(types.Part.from_text(text=image_attachment_label(path.name, image_number)))
        parts.append(types.Part.from_bytes(data=data, mime_type=mime))

    response = client_chat.send_message(parts)
    image_parts = []
    for candidate in (getattr(response, "candidates", None) or []):
        content = getattr(candidate, "content", None)
        for part in (getattr(content, "parts", None) or []):
            inline = getattr(part, "inline_data", None)
            if inline is not None and getattr(inline, "data", None):
                image_parts.append(inline.data)
    if not image_parts:
        raise RuntimeError("Google respondió, pero no devolvió ninguna imagen. El paquete se conserva para reintentar.")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    saved = []
    for index, image_data in enumerate(image_parts, 1):
        image = Image.open(BytesIO(image_data))
        image.load()
        target = output_dir / f"Resultado_Gemini_{phase_label or 'final'}_{index}.webp"
        saved.append(save_generated_image_webp(image, target))
    return client_chat, saved
