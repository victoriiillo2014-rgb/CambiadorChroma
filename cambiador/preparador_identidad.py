"""Análisis local de identidad, piel y cabello para Cambiador 1.86e2.

Los modelos solo extraen medidas auxiliares de la fotografía. La autoridad visual
sigue siendo la fotografía BASE; las estimaciones nunca autorizan embellecer,
recolorear ni reconstruir rasgos.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import sys

import numpy as np
from PIL import Image

FACE_MODEL = "face_landmarker.task"


class PreparationError(RuntimeError):
    """Fallo de una fase de análisis, conservando el error original."""

    def __init__(self, phase: str, message: str, cause: Exception | None = None):
        self.phase = phase
        self.original_type = type(cause).__name__ if cause is not None else "Error"
        self.original_message = str(cause) if cause is not None else message
        super().__init__(f"{phase}: {message}" + (
            f" ({self.original_type}: {self.original_message})" if cause is not None else ""
        ))


def _model_path() -> Path:
    roots = []
    if getattr(sys, "frozen", False):
        roots.append(Path(sys._MEIPASS))
    roots.extend((Path(__file__).resolve().parent.parent, Path.cwd()))
    for root in roots:
        candidate = root / "assets" / "models" / FACE_MODEL
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        f"No se encuentra assets/models/{FACE_MODEL}. "
        "La compilación portable debe incluir el modelo Face Landmarker."
    )


@lru_cache(maxsize=1)
def _face_landmarker():
    try:
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision
    except Exception as exc:
        raise PreparationError(
            "ANÁLISIS DEL ROSTRO",
            "No se ha podido cargar MediaPipe Face Landmarker.",
            exc,
        ) from exc
    try:
        model = _model_path()
        options = vision.FaceLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(model)),
            running_mode=vision.RunningMode.IMAGE,
            num_faces=1,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        return vision.FaceLandmarker.create_from_options(options)
    except Exception as exc:
        raise PreparationError(
            "ANÁLISIS DEL ROSTRO",
            "No se ha podido inicializar Face Landmarker o abrir su modelo.",
            exc,
        ) from exc


def _segmenters():
    try:
        from cambiador.preparador_peinado import _segmenters as get_segmenters
        return get_segmenters()
    except Exception as exc:
        raise PreparationError(
            "ANÁLISIS DE PIEL Y CABELLO",
            "No se han podido cargar los segmentadores MediaPipe.",
            exc,
        ) from exc


def _confidence(result, index: int) -> np.ndarray:
    masks = result.confidence_masks or []
    if index >= len(masks):
        raise RuntimeError(f"MediaPipe no ha devuelto la máscara de clase {index}.")
    return np.asarray(masks[index].numpy_view(), dtype=np.float32)


def _resized_mask(mask: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    from PIL import Image
    image = Image.fromarray(
        np.clip(mask * 255.0, 0, 255).astype(np.uint8), mode="L"
    )
    return np.asarray(image.resize(size, Image.Resampling.BILINEAR), dtype=np.float32) / 255.0


def _rgb_lab(rgb: np.ndarray) -> tuple[float, float, float]:
    pixel = Image.new("RGB", (1, 1), tuple(int(v) for v in rgb))
    lab = pixel.convert("LAB").getpixel((0, 0))
    return (
        round(lab[0] * 100.0 / 255.0, 1),
        round(float(lab[1]) - 128.0, 1),
        round(float(lab[2]) - 128.0, 1),
    )


def _sample_color(image: Image.Image, mask: np.ndarray, threshold: float = 0.42):
    rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    selected = rgb[mask >= threshold]
    if len(selected) < 80:
        raise ValueError("La máscara contiene muy pocos píxeles fiables para estimar el color.")
    luminance = (
        selected[:, 0].astype(np.float32) * 0.2126
        + selected[:, 1].astype(np.float32) * 0.7152
        + selected[:, 2].astype(np.float32) * 0.0722
    )
    low, high = np.percentile(luminance, (10, 90))
    robust = selected[(luminance >= low) & (luminance <= high)]
    if len(robust) < 40:
        robust = selected
    median = np.median(robust, axis=0).astype(int)
    return tuple(int(v) for v in median), _rgb_lab(median)


def _face_measurements(landmarks):
    points = np.asarray([(p.x, p.y) for p in landmarks], dtype=np.float32)

    def distance(a, b):
        return float(np.linalg.norm(points[a] - points[b]))

    face_width = max(distance(234, 454), 1e-6)
    face_height = max(abs(float(points[10, 1] - points[152, 1])), 1e-6)
    eye_distance = max(distance(33, 263), 1e-6)
    return {
        "face_width_height": round(face_width / face_height, 3),
        "eye_distance_face_width": round(eye_distance / face_width, 3),
        "nose_width_eye_distance": round(distance(98, 327) / eye_distance, 3),
        "mouth_width_eye_distance": round(distance(61, 291) / eye_distance, 3),
        "nose_length_face_height": round(distance(168, 2) / face_height, 3),
        "face_box": [
            round(float(points[:, 0].min()), 3),
            round(float(points[:, 1].min()), 3),
            round(float(points[:, 0].max()), 3),
            round(float(points[:, 1].max()), 3),
        ],
        "face_outline": [
            (round(float(points[index, 0]), 5), round(float(points[index, 1]), 5))
            for index in (10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
                          397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
                          172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109)
        ],
    }


def _map_face_measurements_to_original(measurements, crop_box, original_size):
    """Convierte landmarks normalizados de un recorte a coordenadas de la BASE original."""
    left, top, right, bottom = crop_box
    original_width, original_height = original_size
    crop_width = max(1, right - left)
    crop_height = max(1, bottom - top)
    mapped = dict(measurements)

    def map_point(point):
        x, y = point
        return (
            round((left + float(x) * crop_width) / original_width, 5),
            round((top + float(y) * crop_height) / original_height, 5),
        )

    if mapped.get("face_box"):
        x1, y1, x2, y2 = mapped["face_box"]
        corners = (map_point((x1, y1)), map_point((x2, y2)))
        mapped["face_box"] = [
            corners[0][0], corners[0][1], corners[1][0], corners[1][1]
        ]
    if mapped.get("face_outline"):
        mapped["face_outline"] = [map_point(point) for point in mapped["face_outline"]]
    return mapped


def _head_crop_box_from_pose(pose_points, image_size):
    """Estima una ventana amplia alrededor de la cabeza usando solo landmarks de pose."""
    width, height = image_size
    if not pose_points or len(pose_points) < 9:
        return None

    def visible(index):
        x, y, confidence = pose_points[index]
        return (float(x), float(y)) if float(confidence) >= 0.20 else None

    nose = visible(0)
    eyes = [point for index in (2, 5) if (point := visible(index)) is not None]
    ears = [point for index in (7, 8) if (point := visible(index)) is not None]
    if len(eyes) < 2 and len(ears) < 2:
        return None

    anchors = eyes if len(eyes) >= 2 else ears
    center_x = sum(point[0] for point in anchors) / len(anchors)
    eye_span = abs(anchors[0][0] - anchors[1][0]) if len(anchors) >= 2 else 0.0
    ear_span = abs(ears[0][0] - ears[1][0]) if len(ears) >= 2 else 0.0
    head_span = max(eye_span * 5.2, ear_span * 2.7, (min(width, height) * 0.035) / max(width, 1))
    eye_y = sum(point[1] for point in anchors) / len(anchors)
    center_y = (eye_y + nose[1]) / 2 if nose else eye_y + (head_span * width / max(height, 1)) * 0.12

    side = int(round(head_span * width))
    side = max(48, min(side, width, height))
    center_x_px = int(round(center_x * width))
    center_y_px = int(round(center_y * height))
    left = max(0, min(width - side, center_x_px - side // 2))
    top = max(0, min(height - side, center_y_px - side // 2))
    return (left, top, left + side, top + side)


def _fallback_face_tiles(image: Image.Image):
    """Ventanas solapadas de la BASE original para una búsqueda final multizona."""
    width, height = image.size
    tile_width = max(1, int(round(width * 0.55)))
    tile_height = max(1, int(round(height * 0.55)))
    xs = sorted({0, max(0, (width - tile_width) // 2), max(0, width - tile_width)})
    ys = sorted({0, max(0, (height - tile_height) // 2), max(0, height - tile_height)})
    for top in ys:
        for left in xs:
            yield (left, top, min(width, left + tile_width), min(height, top + tile_height))


def _upscale_face_crop(image: Image.Image, target_long_side: int):
    width, height = image.size
    longest = max(width, height)
    if longest >= target_long_side:
        return image
    scale = target_long_side / float(max(1, longest))
    return image.resize(
        (max(1, int(round(width * scale))), max(1, int(round(height * scale)))),
        Image.Resampling.LANCZOS,
    )


def _detect_face(image: Image.Image, progress=None):
    """Busca el rostro con varios intentos; todos los recortes se proyectan sobre BASE original."""
    try:
        import mediapipe as mp
        detector = _face_landmarker()
        last_error = None
        attempt_number = 0

        def attempt(label, candidate, crop_box=None):
            nonlocal attempt_number, last_error
            attempt_number += 1
            if progress:
                progress(
                    f"Face Landmarker · intento {attempt_number}: {label}"
                )
            try:
                rgb = np.ascontiguousarray(
                    np.asarray(candidate.convert("RGB"), dtype=np.uint8)
                )
                result = detector.detect(
                    mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                )
                if not result.face_landmarks:
                    return None
                measurements = _face_measurements(result.face_landmarks[0])
                if crop_box is not None:
                    measurements = _map_face_measurements_to_original(
                        measurements, crop_box, image.size
                    )
                if progress:
                    progress(
                        f"Rostro detectado y verificado en BASE original (intento {attempt_number})."
                    )
                return measurements
            except Exception as exc:
                last_error = exc
                return None

        # Intento 1: la fotografía BASE original, completa y sin recortar.
        found = attempt(
            "analizando la fotografía BASE original completa…", image
        )
        if found is not None:
            return found

        # Intentos 2 y 3: localizar cabeza con Pose Landmarker y ampliar solo para analizar.
        head_box = None
        try:
            from cambiador.preparador_estructura import _detect as detect_pose
            if progress:
                progress(
                    "Face Landmarker · localizando la cabeza en BASE con ayuda de Pose Landmarker…"
                )
            pose_points = detect_pose(image)
            head_box = _head_crop_box_from_pose(pose_points, image.size)
        except Exception as exc:
            last_error = exc

        if head_box is not None:
            crop = image.crop(head_box)
            for target_size, label in (
                (768, "analizando un recorte auxiliar de la cabeza, ampliado…"),
                (1280, "repitiendo el análisis de la misma zona a mayor resolución…"),
            ):
                candidate = _upscale_face_crop(crop, target_size)
                found = attempt(label, candidate, head_box)
                if found is not None:
                    return found
        elif progress:
            progress(
                "No se ha podido fijar la cabeza todavía; se probará una búsqueda por zonas de BASE…"
            )

        # Intentos restantes: búsqueda multizona con solapamiento sobre la imagen ORIGINAL.
        for index, tile_box in enumerate(_fallback_face_tiles(image), start=1):
            tile = image.crop(tile_box)
            candidate = _upscale_face_crop(tile, 768)
            found = attempt(
                f"buscando el rostro en otra zona de la fotografía BASE original ({index}/9)…",
                candidate,
                tile_box,
            )
            if found is not None:
                return found

        cause = last_error or ValueError(
            "No se ha localizado un rostro fiable tras analizar BASE completa, "
            "ampliar la cabeza y recorrer zonas solapadas."
        )
        raise PreparationError(
            "ANÁLISIS DEL ROSTRO",
            "No se ha podido detectar un rostro fiable después de varios intentos y estrategias.",
            cause,
        )
    except PreparationError:
        raise
    except Exception as exc:
        raise PreparationError(
            "ANÁLISIS DEL ROSTRO",
            "No se ha podido cargar o ejecutar Face Landmarker sobre la fotografía BASE original.",
            exc,
        ) from exc


def _analyze_skin(image: Image.Image, multiclass_result):
    try:
        width, height = image.size
        face_skin = _resized_mask(_confidence(multiclass_result, 3), (width, height))
        body_skin = _resized_mask(_confidence(multiclass_result, 2), (width, height))
        combined = np.maximum(face_skin, body_skin)
        rgb, lab = _sample_color(image, combined, threshold=0.48)
        # Estimación orientativa, nunca una corrección automática del color.
        a_star, b_star = lab[1], lab[2]
        if b_star - a_star >= 5:
            undertone = "cálido (estimación orientativa)"
        elif a_star - b_star >= 5:
            undertone = "frío/rosado (estimación orientativa)"
        else:
            undertone = "neutro o mixto (estimación orientativa)"
        return {"rgb": rgb, "lab": lab, "undertone": undertone}
    except Exception as exc:
        raise PreparationError(
            "ANÁLISIS DEL TONO DE PIEL",
            "No se ha podido estimar el color y subtono de las zonas de piel visibles de BASE.",
            exc,
        ) from exc


def _analyze_hair(image: Image.Image, hair_result, multiclass_result):
    try:
        width, height = image.size
        specialized = _resized_mask(_confidence(hair_result, 1), (width, height))
        multi_hair = _resized_mask(_confidence(multiclass_result, 1), (width, height))
        face_skin = _resized_mask(_confidence(multiclass_result, 3), (width, height))
        score = np.maximum(specialized * 0.94, multi_hair)
        score[(face_skin > 0.52) & (specialized < 0.62)] *= 0.2
        selected = score >= 0.48
        ys, xs = np.where(selected)
        if len(xs) < 80:
            raise ValueError("La segmentación no ha encontrado suficiente cabello visible.")
        rgb, lab = _sample_color(image, score, threshold=0.48)
        bbox = (
            int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
        )
        return {
            "rgb": rgb,
            "lab": lab,
            "coverage": round(float(selected.mean()), 4),
            "bbox": bbox,
            "height_fraction": round((bbox[3] - bbox[1]) / float(height), 4),
        }
    except Exception as exc:
        raise PreparationError(
            "ANÁLISIS DEL CABELLO",
            "No se ha podido segmentar o caracterizar el cabello con fiabilidad.",
            exc,
        ) from exc


def _prepare_masked_base(image: Image.Image, multiclass_result, hair_result, include_hair: bool, face_measurements=None):
    from PIL import ImageFilter
    width, height = image.size
    face_skin = _resized_mask(_confidence(multiclass_result, 3), (width, height))
    body_skin = _resized_mask(_confidence(multiclass_result, 2), (width, height))
    score = np.maximum(face_skin, body_skin)
    if face_measurements and face_measurements.get('face_outline'):
        from PIL import ImageDraw
        face_mask_image = Image.new('L', (width, height), 0)
        polygon = [(int(x * width), int(y * height)) for x, y in face_measurements['face_outline']]
        ImageDraw.Draw(face_mask_image).polygon(polygon, fill=255)
        face_mask = np.asarray(face_mask_image, dtype=np.float32) / 255.0
        score = np.maximum(score, face_mask)
    hair = _resized_mask(_confidence(hair_result, 1), (width, height))
    multi_hair = _resized_mask(_confidence(multiclass_result, 1), (width, height))
    hair_score = np.maximum(hair * 0.94, multi_hair)
    if include_hair:
        score = np.maximum(score, hair_score)
    else:
        # Al cambiar PEINADO, el área conservada de piel excluye explícitamente el cabello de BASE.
        conflict = hair_score > 0.50
        score[conflict] *= np.clip(1.0 - hair_score[conflict], 0.0, 1.0)
    alpha = np.clip((score - 0.18) / 0.58, 0.0, 1.0)
    alpha = alpha * alpha * (3.0 - 2.0 * alpha)
    alpha_image = Image.fromarray(np.clip(alpha * 255.0, 0, 255).astype(np.uint8), mode='L')
    alpha_image = alpha_image.filter(ImageFilter.GaussianBlur(radius=max(0.7, min(width, height) / 1600.0)))
    coverage = float(np.asarray(alpha_image, dtype=np.uint8).mean()) / 255.0
    if coverage < 0.0001:
        raise ValueError('La segmentación no ha encontrado suficiente piel/cabello visible en BASE.')
    prepared = Image.new('RGB', (width, height), (128, 128, 128))
    prepared.paste(image.convert('RGB'), (0, 0), alpha_image)
    return prepared, alpha_image

def analyze_base_and_hair(
    base_image: Image.Image,
    hairstyle_reference: Image.Image | None = None,
    progress=None,
    pose_reference: Image.Image | None = None,
    background_reference: Image.Image | None = None,
    include_visual_maps: bool = True,
    exclude_base_hair: bool = False,
):
    """Analiza BASE y prepara máscara de piel/cabello; mapas opcionales para flujo normal."""
    if base_image is None:
        raise PreparationError("ANÁLISIS DE BASE", "No hay fotografía BASE.")

    if progress:
        progress("Analizando rostro, identidad y tono de piel de la persona BASE…")

    face = _detect_face(base_image, progress=progress)
    try:
        mp, hair_segmenter, multiclass_segmenter = _segmenters()
        rgb = np.ascontiguousarray(np.asarray(base_image.convert("RGB"), dtype=np.uint8))
        base_mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        base_multi = multiclass_segmenter.segment(base_mp_image)
        skin = _analyze_skin(base_image, base_multi)
        base_hair_result = None
        if include_visual_maps and (hairstyle_reference is not None or exclude_base_hair):
            if progress:
                progress('Segmentando el cabello original de BASE para excluirlo de la máscara facial y corporal…')
            base_hair_result = hair_segmenter.segment(base_mp_image)
    except PreparationError:
        raise
    except Exception as exc:
        raise PreparationError(
            "ANÁLISIS DEL TONO DE PIEL",
            "No se ha podido ejecutar la segmentación de piel de la persona BASE.",
            exc,
        ) from exc

    if hairstyle_reference is not None:
        if progress:
            progress("Observando longitud, color y caída del pelo de la referencia PEINADO…")
            progress("Segmentando el cabello de la referencia y calculando la máscara…")
        try:
            from cambiador.preparador_peinado import prepare_hairstyle_reference
            ref_rgb = np.ascontiguousarray(
                np.asarray(hairstyle_reference.convert("RGB"), dtype=np.uint8)
            )
            ref_mp = mp.Image(image_format=mp.ImageFormat.SRGB, data=ref_rgb)
            ref_hair = hair_segmenter.segment(ref_mp)
            ref_multi = multiclass_segmenter.segment(ref_mp)
            hair = _analyze_hair(hairstyle_reference, ref_hair, ref_multi)
            if progress:
                progress("Aplicando la máscara para aislar el cabello y excluir rostro y piel…")
            prepared_reference = prepare_hairstyle_reference(hairstyle_reference)
            if progress:
                progress("Máscara de cabello aplicada; referencia aislada y lista para el paquete…")
            hair_source = "referencia PEINADO"
        except PreparationError:
            raise
        except Exception as exc:
            raise PreparationError(
                "PREPARACIÓN DE LA REFERENCIA PEINADO",
                "No se ha podido observar o separar el cabello de la referencia PEINADO.",
                exc,
            ) from exc
    else:
        if progress:
            progress("Observando longitud, color y caída del pelo de la persona BASE…")
        try:
            if base_hair_result is None:
                base_hair_result = hair_segmenter.segment(base_mp_image)
            hair = _analyze_hair(base_image, base_hair_result, base_multi)
            prepared_reference = None
            hair_source = "persona BASE"
        except PreparationError:
            raise
        except Exception as exc:
            raise PreparationError(
                "ANÁLISIS DEL CABELLO DE BASE",
                "No se ha podido observar o segmentar el cabello original de BASE.",
                exc,
            ) from exc

    prepared_base_image = None
    base_mask = None
    if include_visual_maps:
        if progress:
            progress("Segmentando toda la piel visible de BASE: cara, cuello, brazos, manos y piernas…")
            progress("Creando la imagen técnica enmascarada; el cabello se conserva solo si no se ha seleccionado PEINADO…")
        try:
            prepared_base_image, base_mask = _prepare_masked_base(
                base_image, base_multi, base_hair_result,
                include_hair=(hairstyle_reference is None and not exclude_base_hair),
                face_measurements=face,
            )
        except Exception as exc:
            raise PreparationError(
                "MÁSCARA DE PIEL Y CABELLO DE BASE",
                "No se ha podido crear una máscara fiable de las zonas visibles de BASE.",
                exc,
            ) from exc

    if progress:
        progress("Preparando la información analizada y las referencias para la generación…")

    skin_rgb = "#{:02X}{:02X}{:02X}".format(*skin["rgb"])
    hair_rgb = "#{:02X}{:02X}{:02X}".format(*hair["rgb"])
    x1, y1, x2, y2 = hair["bbox"]
    hair_height = max(1, y2 - y1)
    face_height_px = max(1, int((face["face_box"][3] - face["face_box"][1]) * base_image.height))
    hair_face_ratio = (
        round(hair_height / face_height_px, 2)
        if hairstyle_reference is None
        else hair["height_fraction"]
    )

    hair_extent_label = (
        "extensión vertical de máscara/altura facial"
        if hairstyle_reference is None
        else "extensión vertical de máscara/altura de imagen"
    )
    instruction = (
        "ANÁLISIS LOCAL AUXILIAR DE LA PERSONA BASE (MediaPipe; no sustituye la fotografía):\n"
        f"- Geometría facial medida: anchura/altura facial {face['face_width_height']}; "
        f"distancia entre ojos/anchura facial {face['eye_distance_face_width']}; "
        f"anchura nasal/distancia entre ojos {face['nose_width_eye_distance']}; "
        f"anchura de boca/distancia entre ojos {face['mouth_width_eye_distance']}; "
        f"longitud nasal/altura facial {face['nose_length_face_height']}.\n"
        f"- Piel BASE: análisis orientativo de pigmentación; mediana visual aproximada {skin_rgb}; Lab L*a*b*={skin['lab']}; "
        f"subtono estimado {skin['undertone']}. Estas cifras NO son un color objetivo ni una instrucción para recolorear: están afectadas por luz, cámara, exposición y maquillaje, y nunca deben prevalecer sobre la observación directa de BASE. "
        "La fotografía BASE sigue siendo la autoridad absoluta del tono y subtono visibles en rostro, cuello, "
        "cuerpo, brazos, manos y piernas. Consérvalos exactamente salvo que el usuario haya seleccionado "
        "expresamente un cambio de tono/subtono; en ese caso aplica solo ese cambio y no copies el tono "
        "de ninguna otra persona o referencia. Al integrar FONDO, separa estrictamente pigmentación e iluminación: adapta sombras, reflejos y luz incidente, pero conserva el mismo tono medio y subtono reconocible de BASE en toda la piel; no oscurezcas ni calientes globalmente la piel para hacerla coincidir con la escena.\n"
        f"- Cabello analizado en {hair_source}: color mediano aproximado {hair_rgb}, "
        f"Lab L*a*b*={hair['lab']}, cobertura segmentada {hair['coverage']}, "
        f"{hair_extent_label} {hair_face_ratio}.\n"
        "Examina visualmente en la fotografía correspondiente la longitud real, raya, nacimiento, "
        "dirección, caída de los mechones, flequillo, volumen, textura y contorno. Las medidas de máscara "
        "no determinan por sí solas el peinado ni autorizan inventar detalles.\n"
        + (
            "La única fotografía capilar adjunta es PEINADO completa, que aporta contexto de caída, distribución, flequillo y superposición de mechones; no se envía una segunda variante visual de esa misma foto. peinado_rostro_rejilla.jpg, si está disponible, solo aporta geometría facial aproximada no identificativa. "
            "Adapta el diseño capilar a la cabeza, rostro, perspectiva y nacimiento capilar de BASE; no transfieras cara, "
            "piel, maquillaje, edad ni identidad de la persona de referencia.\n"
            if hairstyle_reference is not None else
            "No hay referencia PEINADO: conserva el cabello de BASE tal como aparece, incluida su caída "
            "natural, raya, dirección, longitud, volumen, mechones y contorno. No inventes ni rediseñes nada.\n"
        )
    )
    from cambiador.preparador_escenarios import build_scenario_plan
    scenario_plan = build_scenario_plan(
        has_pose=pose_reference is not None,
        has_background=background_reference is not None,
    )
    instruction += scenario_plan.generation_guidance

    structure_map = None
    structure_info = None
    if include_visual_maps:
        if progress:
            progress("Analizando postura y proporciones observables de BASE, POSE y FONDO…")
        try:
            from cambiador.preparador_estructura import prepare_structure_map
            structure_map, structure_info = prepare_structure_map(
                base_image, pose_image=pose_reference,
                background_image=background_reference, progress=progress,
            )
        except Exception as exc:
            raise PreparationError(
                "MAPA DE POSE Y ANATOMÍA",
                "No se ha podido generar el mapa estructural sin inventar zonas no visibles.",
                exc,
            ) from exc
    # Solo se difumina FONDO cuando existe POSE: así no se pierde la única
    # fuente de postura en el escenario FONDO sin POSE.
    prepared_background_reference = None
    if include_visual_maps and scenario_plan.kind.value == "pose_and_background":
        if background_reference is None:
            raise PreparationError(
                "PREPARACIÓN DE FONDO",
                "El escenario POSE + FONDO requiere la fotografía original de FONDO.",
            )
        if progress:
            progress("Localizando y difuminando la persona de FONDO con el segmentador local ya incluido…")
        try:
            from cambiador.preparador_escenarios import prepare_background_reference
            prepared_background_reference = prepare_background_reference(
                background_reference, action="blur_person"
            )
        except Exception as exc:
            if progress:
                progress("No se ha podido validar el difuminado; se solicitará autorización antes de adjuntar el original.")
            prepared_background_reference = None

    instruction += (
        "- Se adjunta piel_base.jpg como guía técnica auxiliar enmascarada de identidad facial y piel de BASE; cuando no se cambia el peinado también conserva el cabello visible. No sustituye a la fotografía BASE completa original, no es un lienzo y sus zonas grises no contienen información visual que pueda considerarse observada.\\n"
    ) if include_visual_maps else ""
    if include_visual_maps and pose_reference is not None:
        instruction += (
            "- Se adjunta pose.jpg como fotografía original de POSE y autoridad visual principal para reproducir exclusivamente la postura corporal completa. No copies de ella identidad, rostro, rasgos, tono/subtono de piel, cabello, ropa, accesorios ni fondo.\n"
            "- Se adjunta pose_esqueleto.jpg, extraído de la misma fotografía POSE. Consúltalo SIEMPRE junto con pose.jpg como guía anatómica complementaria para aclarar articulaciones, orientación y continuidad de hombros, codos, muñecas, caderas, rodillas, tobillos y extremidades.\\n"
            "- Jerarquía obligatoria: pose.jpg es la AUTORIDAD VISUAL PRINCIPAL y determina la postura real; pose_esqueleto.jpg es una ayuda para resolver dudas anatómicas, nunca sustituye la fotografía ni impone una postura distinta. Si parecen discrepar, vuelve a observar pose.jpg y usa el esquema solo para interpretar la anatomía sin cambiar lo que realmente muestra la foto.\\n"
            "Transfiere a BASE la postura exacta de POSE. En cuclillas, conserva profundidad de flexión de caderas y rodillas, inclinación del torso, separación y orientación de piernas, dirección de cada pie, apoyos y distribución del peso; no conviertas la postura en sentada, arrodillada ni de pie. POSE y su esquema aportan exclusivamente postura; identidad, rostro, piel, anatomía y proporciones proceden de BASE. Si también hay FONDO, ignora por completo la postura y los gestos de la persona emborronada en FONDO.\\n"
        )
    elif include_visual_maps:
        instruction += (
            "- Se adjunta mapa_estructura.jpg: usa su esqueleto solo para la postura y sus relaciones anatómicas solo como medidas visibles de BASE. Los valores no medibles se dejan sin inferir.\\n"
        )
    return {
        "instruction": instruction,
        "prepared_hairstyle_reference": prepared_reference,
        "prepared_base_image": prepared_base_image,
        "base_mask": base_mask,
        "prepared_structure_map": structure_map,
        "structure_info": structure_info,
        "scenario_plan": scenario_plan.as_dict(),
        "prepared_background_reference": prepared_background_reference,
        "face": face,
        "skin": skin,
        "hair": hair,
    }
