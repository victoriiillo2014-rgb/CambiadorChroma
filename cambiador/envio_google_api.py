"""Envío directo a Gemini Nano Banana 3 mediante Google Cloud ADC."""
from pathlib import Path
from io import BytesIO
import hashlib
import os
import shutil
import subprocess

GOOGLE_CLOUD_PROJECT_ID = ""
MODEL_NAME = "gemini-nano-banana-3"
GOOGLE_CLOUD_SCOPE = "https://www.googleapis.com/auth/cloud-platform"


SERVICE_NAME = "Cambiador"
KEY_NAME = "gemini_api_key"


def save_api_key(value):
    """Compatibilidad con el adaptador antiguo; el envío Nano Banana 3 no usa esta clave."""
    import keyring
    value = str(value or "").strip()
    if not value:
        raise ValueError("La clave de API está vacía.")
    keyring.set_password(SERVICE_NAME, KEY_NAME, value)


def get_api_key():
    """Compatibilidad con el adaptador antiguo; no se utiliza en el flujo directo."""
    import keyring
    return keyring.get_password(SERVICE_NAME, KEY_NAME)


def delete_api_key():
    """Compatibilidad con instalaciones anteriores."""
    import keyring
    try:
        keyring.delete_password(SERVICE_NAME, KEY_NAME)
    except keyring.errors.PasswordDeleteError:
        pass


def get_google_cloud_credentials():
    """Devuelve las credenciales ADC configuradas para el usuario, si existen."""
    try:
        import google.auth
        credentials, _project = google.auth.default(scopes=[GOOGLE_CLOUD_SCOPE])
        return credentials
    except Exception:
        return None


def has_google_cloud_credentials():
    return get_google_cloud_credentials() is not None


def start_google_cloud_login():
    """Abre el inicio de sesión oficial de ADC usando Google Cloud CLI."""
    executable = shutil.which("gcloud")
    if not executable:
        raise RuntimeError(
            "No se encuentra Google Cloud CLI. Instálalo desde "
            "https://cloud.google.com/sdk/docs/install y vuelve a pulsar "
            "«Conectar cuenta de Google Cloud»."
        )

    arguments = [executable, "auth", "application-default", "login"]
    if os.name == "nt":
        command = subprocess.list2cmdline(arguments)
        subprocess.Popen(
            ["cmd.exe", "/k", command],
            creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
        )
    else:
        subprocess.Popen(arguments)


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
        Path(filename).name.casefold() in ("mensaje.txt", "mensaje_gemini.txt")
        for filename in files
    )


def send_package(chat, files, prompt, output_dir, phase_label="", project_id=None):
    """Envía el texto original y las referencias a Nano Banana 3, conservando el chat."""
    from google import genai
    from google.genai import types
    from PIL import Image
    from .referencias import image_attachment_label

    project_id = str(project_id or "").strip()
    if not project_id:
        raise RuntimeError("Introduce el ID del proyecto de Google Cloud en Ajustes.")

    if not has_google_cloud_credentials():
        raise RuntimeError(
            "No hay una autorización de Google Cloud (ADC) disponible. "
            "En Ajustes, pulsa «Conectar cuenta de Google Cloud» y completa "
            "el inicio de sesión en la ventana de Google."
        )

    client_chat = chat
    if client_chat is None:
        client = genai.Client(
            enterprise=True,
            project=project_id,
            location="global",
        )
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

    # El mensaje original de Cambiador viaja íntegro; no se llama a AI ni se reescribe.
    parts = [types.Part.from_text(text=value) for value in text_parts]
    if not has_attached_message_file(files):
        parts.append(types.Part.from_text(text=str(prompt)))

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

    has_base = any(
        path.name.casefold() in ("mono.jpg", "original.jpg")
        for path, _data, _mime, _number in image_files
    )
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
        raise RuntimeError(
            "Google respondió, pero no devolvió ninguna imagen. "
            "El paquete se conserva para reintentar."
        )

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    saved = []
    for index, image_data in enumerate(image_parts, 1):
        image = Image.open(BytesIO(image_data))
        image.load()
        target = output_dir / f"Resultado_NanoBanana3_{phase_label or 'final'}_{index}.webp"
        saved.append(save_generated_image_webp(image, target))
    return client_chat, saved
