"""Formato portable de diseños completos de CambiadorChroma."""
from __future__ import annotations

import io
import json
import os
import tempfile
import zipfile
from pathlib import Path

from PIL import Image


def image_to_png_bytes(image: Image.Image) -> bytes:
    """Codifica una copia sin pérdida de una referencia ya recortada."""
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def png_bytes_to_image(data: bytes) -> Image.Image:
    """Abre una imagen embebida y devuelve una imagen independiente en memoria."""
    with Image.open(io.BytesIO(data)) as source:
        source.load()
        return source.convert("RGB").copy()


def write_design_archive(path, state: dict, images: dict[str, bytes]) -> Path:
    """Escribe un archivo único ZIP con estado JSON e imágenes originales/cortadas."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        # Cada escritura usa su propio temporal en el mismo volumen: evita
        # colisiones entre guardados y permite sustituir el destino atómicamente.
        handle = tempfile.NamedTemporaryFile(
            prefix=f".{target.name}.", suffix=".tmp", dir=target.parent, delete=False
        )
        temporary = Path(handle.name)
        handle.close()
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            archive.writestr("design.json", json.dumps(state, ensure_ascii=False, indent=2))
            for key, data in images.items():
                safe_name = key.replace(":", "/")
                archive.writestr(f"images/{safe_name}.png", data)
        os.replace(temporary, target)
        return target
    except Exception:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
        raise


def read_design_archive(path) -> tuple[dict, dict[str, bytes]]:
    """Lee y valida un archivo .cdesign sin extraer rutas del ZIP al disco."""
    target = Path(path)
    with zipfile.ZipFile(target, "r") as archive:
        names = archive.namelist()
        if "design.json" not in names:
            raise ValueError("El archivo no contiene design.json.")
        state = json.loads(archive.read("design.json").decode("utf-8"))
        image_keys = state.get("images", []) if isinstance(state, dict) else None
        if (
            not isinstance(state, dict)
            or not isinstance(image_keys, list)
            or any(not isinstance(key, str) or not key for key in image_keys)
        ):
            raise ValueError("La estructura del diseño no es válida.")
        if len(names) != len(set(names)):
            raise ValueError("El archivo contiene entradas duplicadas.")
        images = {}
        for name in names:
            if not name.startswith("images/") or not name.endswith(".png"):
                continue
            key = name[len("images/"):-len(".png")].replace("/", ":", 1)
            if ".." in key or key.startswith("/") or "\\" in key:
                raise ValueError("El archivo contiene una ruta de imagen no válida.")
            images[key] = archive.read(name)
        missing = set(state.get("images", [])) - set(images)
        if missing:
            raise ValueError("Faltan imágenes dentro del diseño: " + ", ".join(sorted(missing)))
        return state, images


def attach_final_photo(path, image: Image.Image) -> Path:
    """Adjunta la imagen final a un diseño existente sin alterar sus referencias."""
    state, images = read_design_archive(path)
    images["final_photo"] = image_to_png_bytes(image.convert("RGB"))
    state["images"] = sorted(images)
    state["final_photo_key"] = "final_photo"
    return write_design_archive(path, state, images)
