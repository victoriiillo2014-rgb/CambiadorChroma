"""Enrutador de escenarios de Cambiador.

Decide qué referencia aporta postura y cuál aporta escena. No edita imágenes,
no reconstruye fondos y no genera contenido: prepara decisiones para las fases
de análisis y para la IA generativa externa.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum

from statemachine import State, StateMachine


class ScenarioKind(str, Enum):
    BASE_ONLY = "base_only"
    BACKGROUND_ONLY = "background_only"
    POSE_ONLY = "pose_only"
    POSE_AND_BACKGROUND = "pose_and_background"


@dataclass(frozen=True)
class ScenarioPlan:
    kind: ScenarioKind
    pose_source: str
    scene_source: str
    use_background_reference: bool
    anonymize_background_person: bool
    background_person_action: str
    extract_pose_before_anonymizing: bool
    keep_original_base: bool = True
    keep_base_identity_guide: bool = True
    background_reconstruction_owner: str = "IA generativa externa"

    @property
    def generation_guidance(self) -> str:
        common = (
            "\nJERARQUÍA OBLIGATORIA DE POSTURA Y ESCENARIO: "
            "1) Si existen POSE y FONDO, la postura se toma EXCLUSIVAMENTE de POSE; "
            "FONDO aporta solo el escenario y su persona no puede influir en la postura. "
            "2) Si existe FONDO y no existe POSE, la postura se toma de la persona visible "
            "en FONDO, pero nunca su identidad, rostro ni tono/subtono de piel. "
            "3) Si no existe ni POSE ni FONDO, se conserva la postura real de BASE. "
            "No intercambies estas prioridades ni combines fuentes de postura. "
            "BASE es siempre la única autoridad de identidad, rostro, piel, anatomía y proporciones. "
            "Cambiador solo analiza y prepara referencias; no regenera, rellena ni inventa "
            "píxeles de ningún fondo. La reconstrucción de zonas ocultas corresponde "
            "exclusivamente a la IA generativa externa.\n"
        )
        if self.kind is ScenarioKind.BASE_ONLY:
            detail = (
                "- ESCENARIO BASE: al no haber POSE ni FONDO, BASE aporta la escena "
                "y la postura observables. Usa la guía técnica de BASE solo para "
                "reforzar identidad y piel; conserva la fotografía BASE original "
                "como referencia visual completa.\n"
            )
        elif self.kind is ScenarioKind.BACKGROUND_ONLY:
            detail = (
                "- ESCENARIO FONDO SIN POSE: FONDO aporta el escenario y es la única "
                "fuente disponible para extraer la postura corporal de su persona. "
                "No copies de ella cara, identidad, expresión ni tono/subtono de piel; "
                "BASE aporta identidad, rostro, piel y anatomía. Si la persona de FONDO "
                "sigue nítida porque no pudo anonimizarse, utiliza solo su postura y "
                "descarta todos sus rasgos personales.\n"
            )
        elif self.kind is ScenarioKind.POSE_ONLY:
            detail = (
                "- ESCENARIO POSE: POSE aporta exclusivamente esqueleto y colocación "
                "corporal. BASE aporta escena, identidad, piel, anatomía y proporciones. "
                "Adapta la postura a BASE sin transferir rasgos de POSE.\n"
            )
        else:
            detail = (
                "- ESCENARIO POSE + FONDO: POSE original y pose_esqueleto.jpg son "
                "las dos referencias obligatorias de postura. Usa la fotografía POSE "
                "para la lectura visual y el esquema para fijar y comprobar explícitamente "
                "la posición y orientación de hombros, codos, muñecas, caderas, rodillas, "
                "tobillos y extremidades. La postura final debe coincidir con ambas; "
                "no aceptes una interpretación que contradiga el esquema. "
                "FONDO aporta exclusivamente el escenario. La persona de FONDO debe quedar extremadamente desenfocada mediante la máscara local. No deduzcas de su persona "
                "postura, gestos, orientación, posición de brazos o piernas ni ninguna "
                "colocación corporal. No la uses como segunda referencia humana. Si la "
                "persona permanece nítida porque el usuario autorizó continuar sin "
                "anonimización, ignórala por completo como fuente humana. Mantén intacto "
                "el resto del escenario. BASE aporta identidad, rostro, piel, anatomía "
                "y proporciones. No reconstruyas ni rellenes el fondo en Python.\n"
            )
        return common + detail

    def as_dict(self) -> dict:
        data = asdict(self)
        data["kind"] = self.kind.value
        return data


class _ScenarioStateMachine(StateMachine):
    """Máquina de estados que enruta las cuatro combinaciones de referencias."""

    waiting = State("Esperando referencias", initial=True)
    base_only = State("BASE sin POSE ni FONDO", final=True)
    background_only = State("FONDO sin POSE", final=True)
    pose_only = State("POSE sin FONDO", final=True)
    pose_and_background = State("POSE y FONDO", final=True)

    select_base_only = waiting.to(base_only, cond="has_no_pose_or_background")
    select_background_only = waiting.to(background_only, cond="has_background_only")
    select_pose_only = waiting.to(pose_only, cond="has_pose_only")
    select_pose_and_background = waiting.to(pose_and_background, cond="has_pose_and_background")

    def __init__(self, has_pose: bool, has_background: bool):
        self.has_pose_input = bool(has_pose)
        self.has_background_input = bool(has_background)
        super().__init__()

    def has_no_pose_or_background(self) -> bool:
        return not self.has_pose_input and not self.has_background_input

    def has_background_only(self) -> bool:
        return not self.has_pose_input and self.has_background_input

    def has_pose_only(self) -> bool:
        return self.has_pose_input and not self.has_background_input

    def has_pose_and_background(self) -> bool:
        return self.has_pose_input and self.has_background_input


def build_scenario_plan(*, has_pose: bool, has_background: bool) -> ScenarioPlan:
    """Clasifica las referencias y devuelve un plan inmutable para el pipeline."""
    machine = _ScenarioStateMachine(has_pose=has_pose, has_background=has_background)
    if has_pose and has_background:
        machine.select_pose_and_background()
    elif has_pose:
        machine.select_pose_only()
    elif has_background:
        machine.select_background_only()
    else:
        machine.select_base_only()

    kind = ScenarioKind(machine.current_state.id)
    mapping = {
        ScenarioKind.BASE_ONLY: (
            "BASE", "BASE", False, False, "none", False,
        ),
        ScenarioKind.BACKGROUND_ONLY: (
            "FONDO", "FONDO", True, True, "ask_user_before_sending_unblurred_background", True,
        ),
        ScenarioKind.POSE_ONLY: (
            "POSE", "BASE", False, False, "none", False,
        ),
        ScenarioKind.POSE_AND_BACKGROUND: (
            "POSE", "FONDO", True, True, "blur_person_after_pose_extraction", True,
        ),
    }
    (
        pose_source, scene_source, use_background, anonymize, action, extract_first,
    ) = mapping[kind]
    return ScenarioPlan(
        kind=kind,
        pose_source=pose_source,
        scene_source=scene_source,
        use_background_reference=use_background,
        anonymize_background_person=anonymize,
        background_person_action=action,
        extract_pose_before_anonymizing=extract_first,
    )


def prepare_background_reference(image, *, action: str):
    """Difumina la persona de FONDO con el segmentador MediaPipe ya incluido.

    Reutiliza el Selfie Multiclass que Cambiador ya necesita para piel/cabello:
    clases 1-4 (cabello, piel corporal, piel facial y ropa/otros elementos de
    persona). No añade motores, modelos ni dependencias nuevos. Solo se llama
    en POSE + FONDO; si la máscara no es fiable, falla cerrado.
    """
    if image is None:
        raise ValueError("No hay fotografía FONDO para preparar.")
    try:
        import mediapipe as mp
        import numpy as np
        from PIL import Image, ImageFilter
        from cambiador.preparador_peinado import _segmenters
    except Exception as exc:
        raise RuntimeError("No está disponible el segmentador local de Cambiador para anonimizar FONDO.") from exc

    original = image.convert("RGB")
    width, height = original.size
    if min(width, height) < 160:
        raise RuntimeError("La fotografía FONDO tiene poca resolución para segmentar a la persona.")

    # Trabajar a un máximo de 960 px: la segmentación MediaPipe es de baja
    # resolución y el desenfoque no necesita procesar millones de píxeles.
    scale = min(1.0, 960.0 / max(width, height))
    work_size = (max(1, round(width * scale)), max(1, round(height * scale)))
    work = original.resize(work_size, Image.Resampling.LANCZOS) if scale < 1.0 else original.copy()
    rgb = np.ascontiguousarray(np.asarray(work, dtype=np.uint8))

    try:
        mp_module, _hair_segmenter, multiclass_segmenter = _segmenters()
        result = multiclass_segmenter.segment(
            mp_module.Image(image_format=mp_module.ImageFormat.SRGB, data=rgb)
        )
        masks = result.confidence_masks or []
        if len(masks) < 5:
            raise RuntimeError("MediaPipe no ha devuelto las clases necesarias para segmentar a la persona.")
        # Selfie Multiclass: 0 fondo, 1 cabello, 2 piel corporal,
        # 3 piel facial, 4 ropa, 5 otros. La unión 1-4 cubre la silueta.
        confidence = np.maximum.reduce([
            np.asarray(masks[index].numpy_view(), dtype=np.float32)
            for index in (1, 2, 3, 4)
        ])
    except Exception as exc:
        raise RuntimeError("No se ha podido segmentar la persona de FONDO con MediaPipe.") from exc

    mask_image = Image.fromarray(
        np.clip(confidence * 255.0, 0, 255).astype(np.uint8), mode="L"
    ).resize(work_size, Image.Resampling.BILINEAR)

    # Umbral moderado + expansión pequeña para cubrir contornos, pelo y ropa.
    mask_image = mask_image.point(lambda value: 255 if value >= 46 else 0)
    expand = max(3, int(round(min(work_size) * 0.012)))
    expand = min(expand, 31)
    if expand % 2 == 0:
        expand += 1
    mask_image = mask_image.filter(ImageFilter.MaxFilter(expand))
    coverage = np.asarray(mask_image, dtype=np.uint8)
    ratio = float(np.count_nonzero(coverage)) / float(work_size[0] * work_size[1])
    if ratio < 0.008 or ratio > 0.78:
        raise RuntimeError("La máscara de persona no supera los controles de cobertura. No se enviará la fotografía original sin confirmación.")

    # Bordes suaves para evitar un halo duro. El desenfoque fuerte oculta
    # rostro, ropa y postura sin borrar el resto del escenario.
    feather = max(1.0, min(work_size) * 0.006)
    alpha = mask_image.filter(ImageFilter.GaussianBlur(radius=feather))
    blur_radius = max(12.0, min(work_size) * 0.16)
    blurred = work.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    output = Image.composite(blurred, work, alpha)

    if scale < 1.0:
        output = output.resize((width, height), Image.Resampling.LANCZOS)
    return output
