"""Generación directa de imágenes mediante la API de Gemini."""
from io import BytesIO

from google import genai
from google.genai import types
from PIL import Image


MODEL_ID = "gemini-3.1-flash-image"


def generate_image(api_key, prompt, reference_images):
    """Genera una imagen usando el prompt y las referencias en su orden."""
    if not str(api_key or "").strip():
        raise ValueError("No hay una clave API de Google configurada.")

    client = genai.Client(api_key=api_key)
    contents = [str(prompt)]
    for image in reference_images:
        buffer = BytesIO()
        image.convert("RGB").save(buffer, format="JPEG", quality=95)
        contents.append(
            types.Part.from_bytes(data=buffer.getvalue(), mime_type="image/jpeg")
        )

    response = client.models.generate_content(
        model=MODEL_ID,
        contents=contents,
        config=types.GenerateContentConfig(
            response_modalities=["TEXT", "IMAGE"],
            candidate_count=1,
        ),
    )
    candidates = getattr(response, "candidates", None) or []
    for candidate in candidates:
        content = getattr(candidate, "content", None)
        for part in getattr(content, "parts", []) or []:
            inline_data = getattr(part, "inline_data", None)
            data = getattr(inline_data, "data", None) if inline_data else None
            if data:
                return bytes(data)

    response_text = getattr(response, "text", "") or ""
    detail = f"\n\nRespuesta de Google: {response_text[:900]}" if response_text else ""
    raise RuntimeError(
        "Google ha respondido, pero no ha devuelto ninguna imagen." + detail
    )
