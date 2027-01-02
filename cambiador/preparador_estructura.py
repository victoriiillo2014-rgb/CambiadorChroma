"""Mapas estructurales auxiliares: esqueleto de pose y proporciones observables de BASE.

No reconstruye partes ocultas. Cada medida exige landmarks visibles con confianza suficiente.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

POSE_MODEL = "pose_landmarker_lite.task"
POSE_CONNECTIONS = (
    (11, 12), (11, 13), (13, 15), (15, 17), (15, 19), (15, 21),
    (12, 14), (14, 16), (16, 18), (16, 20), (16, 22),
    (11, 23), (12, 24), (23, 24), (23, 25), (25, 27), (27, 29),
    (29, 31), (27, 31), (24, 26), (26, 28), (28, 30), (30, 32),
    (28, 32), (0, 11), (0, 12),
)


def _model_path() -> Path:
    roots = []
    if getattr(sys, "frozen", False):
        roots.append(Path(sys._MEIPASS))
    roots.extend((Path(__file__).resolve().parent.parent, Path.cwd()))
    for root in roots:
        candidate = root / "assets" / "models" / POSE_MODEL
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        f"No se encuentra assets/models/{POSE_MODEL}; no se puede generar el mapa de pose."
    )


@lru_cache(maxsize=1)
def _pose_landmarker():
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    options = vision.PoseLandmarkerOptions(
        base_options=python.BaseOptions(model_asset_path=str(_model_path())),
        running_mode=vision.RunningMode.IMAGE,
        num_poses=1,
        min_pose_detection_confidence=0.5,
        min_pose_presence_confidence=0.5,
        min_tracking_confidence=0.5,
        output_segmentation_masks=False,
    )
    return vision.PoseLandmarker.create_from_options(options)


def _detect(image: Image.Image):
    import mediapipe as mp
    rgb = np.ascontiguousarray(np.asarray(image.convert("RGB"), dtype=np.uint8))
    result = _pose_landmarker().detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if not result.pose_landmarks:
        return None
    points = [
        (float(p.x), float(p.y), float(getattr(p, "visibility", 1.0)))
        for p in result.pose_landmarks[0]
    ]
    return points if sum(1 for point in points if point[2] >= 0.35) >= 6 else None


def _distance(points, a, b):
    if points[a][2] < 0.55 or points[b][2] < 0.55:
        return None
    return float(np.hypot(points[a][0] - points[b][0], points[a][1] - points[b][1]))


def _mean(values):
    valid = [v for v in values if v is not None]
    return float(np.mean(valid)) if valid else None


def _measure_base(points, image_size=None):
    if image_size:
        width, height = image_size
        points = [(x * width, y * height, visibility) for x, y, visibility in points]
    shoulder = _distance(points, 11, 12)
    hip = _distance(points, 23, 24)
    mid_shoulder = ((points[11][0] + points[12][0]) / 2, (points[11][1] + points[12][1]) / 2, min(points[11][2], points[12][2]))
    mid_hip = ((points[23][0] + points[24][0]) / 2, (points[23][1] + points[24][1]) / 2, min(points[23][2], points[24][2]))
    torso = _distance((mid_shoulder, mid_hip), 0, 1)
    pairs = {
        "anchura de hombros / longitud de torso": (shoulder, torso),
        "anchura de caderas / anchura de hombros": (hip, shoulder),
        "brazo superior izq. / anchura de hombros": (_distance(points, 11, 13), shoulder),
        "antebrazo izq. / anchura de hombros": (_distance(points, 13, 15), shoulder),
        "brazo superior der. / anchura de hombros": (_distance(points, 12, 14), shoulder),
        "antebrazo der. / anchura de hombros": (_distance(points, 14, 16), shoulder),
        "muslo izq. / longitud de torso": (_distance(points, 23, 25), torso),
        "pantorrilla izq. / longitud de torso": (_distance(points, 25, 27), torso),
        "muslo der. / longitud de torso": (_distance(points, 24, 26), torso),
        "pantorrilla der. / longitud de torso": (_distance(points, 26, 28), torso),
    }
    output = {}
    for label, (numerator, denominator) in pairs.items():
        output[label] = round(numerator / denominator, 3) if numerator is not None and denominator and denominator > 1e-5 else None
    return output


def _draw_map(pose_points, source_label, measurements, source_size=None):
    width, height = 1440, 900
    image = Image.new("RGB", (width, height), (245, 246, 248))
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype("arial.ttf", 22)
        small = ImageFont.truetype("arial.ttf", 17)
        heading = ImageFont.truetype("arial.ttf", 30)
    except OSError:
        font = small = heading = ImageFont.load_default()
    draw.text((40, 28), "MAPA ESTRUCTURAL · SOLO INFORMACIÓN OBSERVABLE", fill=(20, 28, 38), font=heading)
    draw.text((42, 78), f"Esqueleto extraído de: {source_label}", fill=(35, 45, 58), font=font)
    # Panel de esqueleto: landmarks normalizados de la fuente de pose.
    left, top, panel_w, panel_h = 40, 135, 620, 710
    draw.rounded_rectangle((left, top, left + panel_w, top + panel_h), radius=18, fill=(255, 255, 255), outline=(190, 198, 208), width=2)
    draw.text((left + 20, top + 18), "POSTURA", fill=(25, 35, 48), font=font)
    if pose_points:
        visible = [p for p in pose_points if p[2] >= 0.35]
        if visible:
            source_width, source_height = source_size or (1, 1)
            pixel_points = [(p[0] * source_width, p[1] * source_height, p[2]) for p in pose_points]
            visible_pixels = [p for p in pixel_points if p[2] >= 0.35]
            min_x = min(p[0] for p in visible_pixels); max_x = max(p[0] for p in visible_pixels)
            min_y = min(p[1] for p in visible_pixels); max_y = max(p[1] for p in visible_pixels)
            span_x = max(max_x - min_x, 1.0); span_y = max(max_y - min_y, 1.0)
            scale = min((panel_w - 110) / span_x, (panel_h - 125) / span_y)
            offset_x = left + 55 + ((panel_w - 110) - span_x * scale) / 2
            offset_y = top + 75 + ((panel_h - 125) - span_y * scale) / 2
            def xy(index):
                x, y, _ = pixel_points[index]
                return (offset_x + (x - min_x) * scale, offset_y + (y - min_y) * scale)
            for a, b in POSE_CONNECTIONS:
                if pose_points[a][2] >= 0.35 and pose_points[b][2] >= 0.35:
                    draw.line((xy(a), xy(b)), fill=(35, 105, 165), width=7)
            for i, p in enumerate(pose_points):
                if p[2] >= 0.35:
                    x, y = xy(i)
                    draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=(220, 92, 70))
    else:
        draw.text((left + 25, top + 120), "No hay esqueleto fiable.", fill=(150, 45, 45), font=font)
    # Panel anatómico: ratios medidos solo si todos los puntos necesarios son visibles.
    right, right_w = 700, 700
    draw.rounded_rectangle((right, top, right + right_w, top + panel_h), radius=18, fill=(255, 255, 255), outline=(190, 198, 208), width=2)
    draw.text((right + 24, top + 18), "PROPORCIONES OBSERVADAS EN BASE", fill=(25, 35, 48), font=font)
    draw.text((right + 24, top + 62), "Relaciones normalizadas; no son medidas físicas.", fill=(80, 90, 102), font=small)
    y = top + 108
    for label, value in measurements.items():
        draw.rounded_rectangle((right + 18, y, right + right_w - 18, y + 49), radius=7, fill=(242, 245, 248), outline=(218, 224, 231), width=1)
        draw.text((right + 30, y + 5), label, fill=(35, 45, 58), font=small)
        shown = f"{value:.3f}" if value is not None else "NO MEDIBLE"
        draw.text((right + 525, y + 5), shown, fill=(20, 105, 75) if value is not None else (145, 75, 55), font=small)
        if value is not None:
            bar_width = int(min(value, 1.5) / 1.5 * 125)
            draw.rounded_rectangle((right + 30, y + 31, right + 155, y + 40), radius=4, fill=(220, 226, 232))
            if bar_width:
                draw.rounded_rectangle((right + 30, y + 31, right + 30 + bar_width, y + 40), radius=4, fill=(55, 125, 160))
        else:
            draw.text((right + 30, y + 29), "oculto o fuera de encuadre; no se estima", fill=(145, 75, 55), font=small)
        y += 55
    draw.text((right + 24, top + panel_h - 48), "No se estiman ni completan zonas que BASE no muestra.", fill=(120, 55, 45), font=small)
    return image



def prepare_pose_visual_reference(pose_image: Image.Image) -> Image.Image:
    """Prepara una guía visual de POSE desaturada y anonimizada sin borrar su silueta."""
    if pose_image is None:
        raise ValueError("Se necesita la fotografía original de POSE.")

    source = pose_image.convert("RGB")
    width, height = source.size
    longest = max(width, height, 1)

    # La desaturación evita que el color de piel, ropa o iluminación de POSE
    # actúe como referencia cromática. El desenfoque global conserva volumen,
    # profundidad y contornos generales; el esqueleto adjunto aporta las
    # coordenadas precisas de las articulaciones.
    visual = ImageOps.grayscale(source)
    global_radius = max(2, min(10, round(longest * 0.008)))
    visual = visual.filter(ImageFilter.GaussianBlur(radius=global_radius))

    # Anonimiza con más intensidad la zona de la cabeza cuando Pose Landmarker
    # puede localizarla. No se altera ni recorta el encuadre completo.
    try:
        points = _detect(source)
    except Exception:
        points = None
    if points is not None and len(points) > 12:
        nose = points[0]
        left_ear = points[7]
        right_ear = points[8]
        left_shoulder = points[11]
        right_shoulder = points[12]
        if nose[2] >= 0.25 and left_shoulder[2] >= 0.25 and right_shoulder[2] >= 0.25:
            shoulder_width = abs(right_shoulder[0] - left_shoulder[0]) * width
            ear_width = (
                abs(right_ear[0] - left_ear[0]) * width
                if left_ear[2] >= 0.2 and right_ear[2] >= 0.2
                else 0
            )
            head_width = max(ear_width, shoulder_width * 0.42, longest * 0.055)
            center_x = nose[0] * width
            center_y = nose[1] * height
            box = (
                max(0, round(center_x - head_width * 0.85)),
                max(0, round(center_y - head_width * 1.0)),
                min(width, round(center_x + head_width * 0.85)),
                min(height, round(center_y + head_width * 0.8)),
            )
            if box[2] > box[0] and box[3] > box[1]:
                head = source.crop(box).convert("L")
                head_radius = max(global_radius, min(36, round(longest * 0.028)))
                head = head.filter(ImageFilter.GaussianBlur(radius=head_radius))
                visual.paste(head, box)

    return visual.convert("RGB")

def prepare_structure_map(base_image: Image.Image, pose_image=None, background_image=None, progress=None):
    """Pose: POSE explícita > persona de FONDO > BASE. Anatomía: solo landmarks visibles de BASE."""
    if progress:
        progress("Analizando articulaciones y visibilidad corporal de la fotografía BASE…")
    base_points = _detect(base_image)
    source_points = None
    source_image = base_image
    source_label = "fotografía BASE"
    if pose_image is not None:
        if progress:
            progress("Extrayendo el esqueleto de la referencia POSE…")
        source_points = _detect(pose_image)
        source_image = pose_image
        source_label = "referencia POSE"
        if source_points is None:
            raise RuntimeError("La referencia POSE está cargada, pero no se ha detectado un esqueleto fiable.")
    elif background_image is not None:
        if progress:
            progress("Buscando una persona y su esqueleto en la fotografía FONDO…")
        source_points = _detect(background_image)
        if source_points is not None:
            source_image = background_image
            source_label = "persona detectada en FONDO"
    if source_points is None and background_image is not None and pose_image is None:
        raise RuntimeError(
            "Hay una fotografía FONDO, pero no se ha podido extraer de ella una postura fiable. "
            "No se sustituirá por la postura de BASE porque FONDO es la fuente obligatoria "
            "cuando no existe una referencia POSE."
        )
    if source_points is None:
        if progress:
            progress("No hay referencia POSE ni FONDO; usando la postura observable de BASE…")
        source_points = base_points
        source_image = base_image
        source_label = "fotografía BASE"
    if progress:
        progress("Midiendo proporciones anatómicas visibles de BASE; sin completar zonas ocultas…")
    measurements = _measure_base(base_points, base_image.size) if base_points is not None else {
        "anchura de hombros / longitud de torso": None,
        "anchura de caderas / anchura de hombros": None,
        "brazos y antebrazos": None,
        "muslos y pantorrillas": None,
    }
    if progress:
        progress("Dibujando el mapa de esqueleto y la rejilla proporcional…")
        if pose_image is not None:
            progress("Preparando pose.jpg solo con el esqueleto, sin cara, piel ni cuerpo de la referencia…")
        else:
            progress("Preparando mapa_estructura.jpg con postura y proporciones observables…")
    return _draw_map(source_points, source_label, measurements, source_image.size), {
        "pose_source": source_label,
        "base_proportions": measurements,
        "base_pose_detected": base_points is not None,
    }
