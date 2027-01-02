"""Preparación local de referencias PEINADO sin transferir la identidad facial.

def prepare_hairstyle_face_grid_reference(image: Image.Image) -> Image.Image:
    """Pixeliza la cara visible de PEINADO con una cuadrícula regular y deja el pelo intacto.

    Conserva la posición aproximada de ojos, nariz, boca y contorno, pero elimina
    detalle identificativo. Si la referencia no muestra rostro detectable, devuelve
    una copia intacta: por ejemplo, una vista posterior del cabello.
    """
    if image is None:
        raise ValueError("No hay fotografía PEINADO para preparar.")

    original = image.convert("RGB")
    width, height = original.size
    mp, hair_segmenter, multi_segmenter = _segmenters()
    rgb = np.ascontiguousarray(np.asarray(original, dtype=np.uint8))
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    hair_result = hair_segmenter.segment(mp_image)
    multi_result = multi_segmenter.segment(mp_image)

    face_values = _confidence_array(multi_result, 3)
    hair_values = _confidence_array(hair_result, 1)

    def resized(values):
        mask = Image.fromarray(
            np.clip(values * 255.0, 0, 255).astype(np.uint8), mode="L"
        ).resize((width, height), Image.Resampling.BILINEAR)
        return np.asarray(mask, dtype=np.float32) / 255.0

    face_score = resized(face_values)
    hair_score = resized(hair_values)
    # La segmentación facial determina qué píxeles se anonimizan; el pelo
    # siempre queda fuera de esta máscara, incluida la línea de nacimiento.
    face_mask = (face_score >= 0.30) & (hair_score < 0.42)
    coverage = float(face_mask.mean())
    if coverage < 0.001:
        return original.copy()

    ys, xs = np.where(face_mask)
    left, right = int(xs.min()), int(xs.max()) + 1
    top, bottom = int(ys.min()), int(ys.max()) + 1
    if right - left < 12 or bottom - top < 12:
        return original.copy()

    crop = original.crop((left, top, right, bottom))
    cell = max(12, round(max(width, height) / 70.0))
    small_size = (max(1, (crop.width + cell - 1) // cell),
                  max(1, (crop.height + cell - 1) // cell))
    pixelated = crop.resize(small_size, Image.Resampling.BOX).resize(
        crop.size, Image.Resampling.NEAREST
    )

    # Rejilla regular visible sobre la cara pixelizada: permite leer la
    # geometría general y la ubicación de rasgos, no sus detalles individuales.
    from PIL import ImageDraw
    grid = pixelated.copy()
    draw = ImageDraw.Draw(grid)
    grid_color = (205, 205, 205)
    for x in range(cell, crop.width, cell):
        draw.line((x, 0, x, crop.height), fill=grid_color, width=1)
    for y in range(cell, crop.height, cell):
        draw.line((0, y, crop.width, y), fill=grid_color, width=1)

    prepared = original.copy()
    face_alpha = Image.fromarray((face_mask.astype(np.uint8) * 255), mode="L")
    prepared.paste(grid, (left, top), face_alpha.crop((left, top, right, bottom)))
    return prepared


La imagen original nunca se modifica. Se crea una copia RGB a resolución original
con el cabello aislado sobre un fondo gris neutro. Los modelos oficiales MediaPipe
se distribuyen dentro de assets/models en el paquete portable.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageFilter

HAIR_MODEL = "hair_segmenter.tflite"
MULTICLASS_MODEL = "selfie_multiclass_256x256.tflite"


def _model_directory() -> Path:
    roots = []
    if getattr(sys, "frozen", False):
        roots.append(Path(sys._MEIPASS))
    roots.extend((Path(__file__).resolve().parent.parent, Path.cwd()))
    for root in roots:
        candidate = root / "assets" / "models"
        if (candidate / HAIR_MODEL).is_file() and (candidate / MULTICLASS_MODEL).is_file():
            return candidate
    raise FileNotFoundError(
        "Faltan los modelos de segmentación de cabello en assets/models. "
        "No se enviará la fotografía PEINADO original para evitar contaminación facial."
    )


@lru_cache(maxsize=1)
def _segmenters():
    try:
        import mediapipe as mp
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision
    except Exception as exc:
        raise RuntimeError(
            "No está disponible el motor local de segmentación MediaPipe "
            f"({type(exc).__name__}: {exc}). "
            "No se enviará PEINADO sin preparar. "
            "La compilación debe incluir mediapipe.tasks.python.vision y sus "
            "dependencias nativas."
        ) from exc

    directory = _model_directory()
    options = dict(
        running_mode=vision.RunningMode.IMAGE,
        output_category_mask=True,
        output_confidence_masks=True,
    )
    hair = vision.ImageSegmenter.create_from_options(
        vision.ImageSegmenterOptions(
            base_options=python.BaseOptions(model_asset_path=str(directory / HAIR_MODEL)),
            **options,
        )
    )
    multiclass = vision.ImageSegmenter.create_from_options(
        vision.ImageSegmenterOptions(
            base_options=python.BaseOptions(model_asset_path=str(directory / MULTICLASS_MODEL)),
            **options,
        )
    )
    return mp, hair, multiclass


def _confidence_array(result, index: int) -> np.ndarray:
    masks = result.confidence_masks or []
    if index >= len(masks):
        raise RuntimeError(f"El segmentador no devolvió la máscara de clase {index}.")
    return np.asarray(masks[index].numpy_view(), dtype=np.float32)


def prepare_hairstyle_reference(image: Image.Image) -> Image.Image:
    """Devuelve el cabello frontal/lateral aislado; falla cerrado si la máscara no es fiable."""
    if image is None:
        raise ValueError("No hay fotografía PEINADO para preparar.")

    original = image.convert("RGB")
    width, height = original.size
    if width < 96 or height < 96:
        raise ValueError("La fotografía PEINADO es demasiado pequeña para segmentarla con seguridad.")

    mp, hair_segmenter, multi_segmenter = _segmenters()
    rgb = np.ascontiguousarray(np.asarray(original, dtype=np.uint8))
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

    hair_result = hair_segmenter.segment(mp_image)
    multi_result = multi_segmenter.segment(mp_image)

    # Hair Segmenter: [background, hair], 512x512.
    hair_only = _confidence_array(hair_result, 1)
    # Selfie Multiclass: [background, hair, body-skin, face-skin, clothes, others].
    multi_hair = _confidence_array(multi_result, 1)
    face_skin = _confidence_array(multi_result, 3)

    def resize_mask(mask: np.ndarray) -> Image.Image:
        mask_image = Image.fromarray(
            np.clip(mask * 255.0, 0, 255).astype(np.uint8), mode="L"
        )
        return mask_image.resize((width, height), Image.Resampling.BICUBIC)

    hair_a = np.asarray(resize_mask(hair_only), dtype=np.float32) / 255.0
    hair_b = np.asarray(resize_mask(multi_hair), dtype=np.float32) / 255.0
    face = np.asarray(resize_mask(face_skin), dtype=np.float32) / 255.0

    # El detector especializado conserva la prioridad en flequillo y mechones
    # pegados a la cara; la multicategoría ayuda a retirar piel/cara mal clasificada.
    hair_score = np.maximum(hair_a * 0.94, hair_b)
    face_conflict = (face > 0.48) & (hair_a < 0.62)
    hair_score[face_conflict] *= np.clip(1.0 - face[face_conflict], 0.0, 1.0)

    # Transición suave de alfa, sin recortar el lienzo ni reducir resolución.
    low, high = 0.16, 0.68
    alpha = np.clip((hair_score - low) / (high - low), 0.0, 1.0)
    alpha = alpha * alpha * (3.0 - 2.0 * alpha)
    alpha_image = Image.fromarray(
        np.clip(alpha * 255.0, 0, 255).astype(np.uint8), mode="L"
    )
    # Suavizado mínimo a resolución original para evitar bordes dentados;
    # no se aplica erosión que pueda comerse el flequillo.
    alpha_image = alpha_image.filter(ImageFilter.GaussianBlur(radius=max(0.55, min(width, height) / 1800.0)))
    alpha_final = np.asarray(alpha_image, dtype=np.uint8)

    coverage = float(np.count_nonzero(alpha_final > 32)) / float(width * height)
    if coverage < 0.012:
        raise RuntimeError(
            "La máscara no ha detectado suficiente cabello. Revisa la fotografía; "
            "se ha cancelado el envío para no mandar una referencia defectuosa."
        )
    if coverage > 0.82:
        raise RuntimeError(
            "La máscara ha incluido demasiada superficie y no permite separar el cabello del resto "
            "con seguridad. Se ha cancelado el envío."
        )

    # Fondo gris neutro: mantiene el formato JPEG actual del paquete y evita
    # que la transparencia se convierta en negro al copiar los adjuntos.
    background = Image.new("RGB", (width, height), (128, 128, 128))
    background.paste(original, (0, 0), alpha_image)
    return background
