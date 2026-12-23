"""Envío directo a Gemini Nano Banana 3 con OAuth de escritorio integrado."""
from pathlib import Path
from io import BytesIO
import hashlib
import json
import shutil

GOOGLE_CLOUD_PROJECT_ID = ""
MODEL_NAME = "gemini-nano-banana-3"
GOOGLE_CLOUD_SCOPE = "https://www.googleapis.com/auth/cloud-platform"
SERVICE_NAME = "Cambiador"
KEY_NAME = "gemini_api_key"


def _configuration_directory():
    from .configuracion import app_folder
    path = app_folder() / "Configuracion"
    path.mkdir(parents=True, exist_ok=True)
    return path


def google_oauth_client_path():
    return _configuration_directory() / "google_oauth_client.json"


def _google_oauth_token_path():
    return _configuration_directory() / "google_oauth_token.json"


def install_google_oauth_client(source_path):
    """Copia a Configuracion el JSON OAuth de tipo Aplicación de escritorio."""
    source = Path(source_path)
    if not source.is_file():
        raise FileNotFoundError("No se encuentra el archivo de credenciales OAuth.")
    try:
        data = json.loads(source.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise ValueError("El archivo OAuth no es un JSON válido.") from exc
    installed = data.get("installed")
    if not isinstance(installed, dict) or not installed.get("client_id") or not installed.get("client_secret"):
        raise ValueError(
            "El JSON debe ser un cliente OAuth de tipo «Aplicación de escritorio», "
            "descargado desde Google Cloud."
        )
    target = google_oauth_client_path()
    shutil.copy2(source, target)
    # Un token anterior no debe reutilizarse con otro cliente OAuth.
    _google_oauth_token_path().unlink(missing_ok=True)
    return target


def save_api_key(value):
    """Compatibilidad con la clave API solicitada en Ajustes; no sustituye OAuth."""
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


def get_google_cloud_credentials():
    """Carga/refresca el token OAuth local de esta instalación, sin gcloud ni ADC externo."""
    token_path = _google_oauth_token_path()
    if not token_path.is_file():
        return None
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        credentials = Credentials.from_authorized_user_file(
            str(token_path), scopes=[GOOGLE_CLOUD_SCOPE]
        )
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
            token_path.write_text(credentials.to_json(), encoding="utf-8")
        return credentials if credentials.valid else None
    except Exception:
        return None


def has_google_cloud_credentials():
    return get_google_cloud_credentials() is not None


def start_google_cloud_login():
    """Autoriza al usuario en su navegador mediante OAuth para aplicaciones de escritorio."""
    client_path = google_oauth_client_path()
    if not client_path.is_file():
        raise RuntimeError(
            "Falta el cliente OAuth de escritorio. En Ajustes, pulsa «Elegir JSON OAuth» "
            "y selecciona el archivo JSON descargado de Google Cloud."
        )
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        flow = InstalledAppFlow.from_client_secrets_file(
            str(client_path), scopes=[GOOGLE_CLOUD_SCOPE]
        )
        credentials = flow.run_local_server(
            host="127.0.0.1",
            port=0,
            open_browser=True,
            access_type="offline",
            prompt="select_account consent",
            success_message="Cuenta conectada. Ya puedes cerrar esta pestaña y volver a Cambiador.",
        )
        _google_oauth_token_path().write_text(credentials.to_json(), encoding="utf-8")
        return credentials
    except Exception as exc:
        raise RuntimeError(f"No se pudo completar la autorización OAuth de Google: {exc}") from exc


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


def send_package(chat, files, prompt, output_dir, phase_label="", project_id=None, client=None):
    """Envía el texto original y las referencias a Nano Banana 3, conservando el chat."""
    from google import genai
    from google.genai import types
    from PIL import Image
    from .referencias import image_attachment_label

    project_id = str(project_id or "").strip()
    if not project_id:
        raise RuntimeError("Introduce el ID del proyecto de Google Cloud en Ajustes.")

    credentials = get_google_cloud_credentials()
    if credentials is None:
        raise RuntimeError(
            "No hay una cuenta de Google Cloud conectada. En Ajustes, configura el JSON OAuth "
            "y pulsa «Conectar cuenta de Google Cloud»."
        )

    # Mantener vivo el cliente HTTP entre las distintas partes de una generación.
    # El objeto Chat no garantiza por sí solo la vida útil del cliente que lo creó.
    if client is None:
        client = genai.Client(
            enterprise=True,
            project=project_id,
            location="global",
            credentials=credentials,
        )

    client_chat = chat
    if client_chat is None:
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
            ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".jfif": "image/jpeg",
            ".png": "image/png", ".webp": "image/webp", ".txt": "text/plain",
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
        or path.name.casefold().startswith("resultado_nanobanana3_")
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
    return client_chat, saved, client
