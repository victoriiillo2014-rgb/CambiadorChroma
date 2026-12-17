"""Envío directo a Gemini mediante la API oficial."""
from pathlib import Path
from io import BytesIO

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
    """Indica si el texto principal ya viaja dentro de mensaje.txt."""
    return any(Path(filename).name.casefold() == "mensaje.txt" for filename in files)


def contains_embedded_master_rules(text):
    """Detecta si el mensaje principal ya contiene íntegros los dos documentos maestros."""
    value = str(text or "")
    return all(marker in value for marker in (
        "LECTURA OBLIGATORIA DE LOS DOS DOCUMENTOS — TEXTO 1 Y COMPLEMENTO",
        "===== INICIO ÍNTEGRO DE LOS DOCUMENTOS MAESTROS =====",
        "===== FIN DE LOS DOCUMENTOS MAESTROS =====",
    ))


def select_text_parts_for_gemini(text_files, primary_text):
    """Evita enviar por duplicado los TXT maestros ya incluidos íntegramente en el mensaje."""
    embedded_rules = contains_embedded_master_rules(primary_text)
    rule_filenames = {
        "texto_1_reglas_generales.txt",
        "complemento_integridad_visual.txt",
    }
    return [
        text
        for filename, text in text_files
        if not (embedded_rules and Path(filename).name.casefold() in rule_filenames)
    ]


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

    text_files = []
    image_files = []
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
            text_files.append((path.name, data.decode("utf-8-sig")))
        else:
            image_files.append((path, data, mime))

    # mensaje.txt ya contiene los dos documentos maestros completos. En ese caso,
    # no volvemos a adjuntarlos como bloques de texto independientes a Gemini.
    primary_text = next(
        (value for filename, value in text_files if filename.casefold() == "mensaje.txt"),
        str(prompt),
    )
    text_parts = select_text_parts_for_gemini(text_files, primary_text)

    # Primero viajan los textos que no estén ya incluidos en el mensaje principal.
    parts = [types.Part.from_text(text=value) for value in text_parts]
    if not has_attached_message_file(files):
        parts.append(types.Part.from_text(text=str(prompt)))

    # Después, cada fotografía se identifica con su propia etiqueta justo antes
    # de sus datos binarios. En continuaciones, la imagen 1 es el resultado previo.
    has_base = any(path.name.casefold() in ("mono.jpg", "original.jpg") for path, _data, _mime in image_files)
    image_number = 1 if has_base else 2
    for path, data, mime in image_files:
        parts.append(types.Part.from_text(text=image_attachment_label(path.name, image_number)))
        parts.append(types.Part.from_bytes(data=data, mime_type=mime))
        image_number += 1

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
