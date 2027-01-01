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
            "\nGESTIÓN DE ESCENARIO (Cambiador): Cambiador solo analiza y prepara "
            "referencias; no regenera, rellena ni inventa píxeles de ningún fondo. "
            "La reconstrucción de zonas ocultas corresponde exclusivamente a la "
            "IA generativa externa. BASE es la única autoridad de identidad, rostro, "
            "piel, anatomía y proporciones.\n"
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
                "- ESCENARIO FONDO: FONDO aporta la escena y únicamente la postura "
                "extraída de su persona. Nunca copies su cara, identidad ni piel. "
                "Cambiador debe preparar una copia anonimizada de esa persona después "
                "de extraer el mapa; la IA externa completa cualquier zona que quede "
                "oculta. BASE aporta la identidad y anatomía.\n"
            )
        elif self.kind is ScenarioKind.POSE_ONLY:
            detail = (
                "- ESCENARIO POSE: POSE aporta exclusivamente esqueleto y colocación "
                "corporal. BASE aporta escena, identidad, piel, anatomía y proporciones. "
                "Adapta la postura a BASE sin transferir rasgos de POSE.\n"
            )
        else:
            detail = (
                "- ESCENARIO POSE + FONDO: POSE aporta exclusivamente esqueleto y "
                "colocación corporal. POSE es la única fuente de postura. FONDO aporta exclusivamente el escenario; su persona principal no aporta postura ni gestos. "
                "persona principal debe quedar intensamente desenfocada en la copia, conservando solo una presencia humana difusa sin postura reconocible. "
                "se prepare para el paquete. La IA generativa externa reconstruirá "
                "de forma coherente el área que esa persona ocultaba y colocará allí "
                "a la persona BASE siguiendo POSE. No reconstruyas el fondo en Python.\n"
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
            "FONDO", "FONDO", True, True, "blur_person_after_pose_extraction", True,
        ),
        ScenarioKind.POSE_ONLY: (
            "POSE", "BASE", False, False, "none", False,
        ),
        ScenarioKind.POSE_AND_BACKGROUND: (
            "POSE", "FONDO", True, True, "diffuse_person_for_pose_priority", True,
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
    """Anonimiza a la persona de FONDO sin reconstruir el escenario.

    action='blur_person_after_pose_extraction' aplica desenfoque localizado.
    action='diffuse_person_for_pose_priority' aplica desenfoque muy intenso y
    una máscara más amplia cuando POSE + FONDO están activos. La acción de
    desenfoque localizado conserva sus parámetros anteriores cuando solo hay FONDO.
    action='remove_person_for_external_inpainting' mantiene la opción de área neutra.
    La imagen de entrada nunca se modifica.
    """
    if image is None:
        raise ValueError("No hay fotografía FONDO para preparar.")
    if action not in {
        "blur_person_after_pose_extraction",
        "diffuse_person_for_pose_priority",
        "remove_person_for_external_inpainting",
    }:
        raise ValueError(f"Acción de anonimización de FONDO no reconocida: {action}")

    import numpy as np
    from PIL import Image, ImageFilter

    from cambiador.preparador_peinado import _segmenters

    original = image.convert("RGB")
    width, height = original.size
    if width < 64 or height < 64:
        raise RuntimeError("La fotografía FONDO es demasiado pequeña para segmentar a la persona con seguridad.")

    mp, _hair_segmenter, multiclass_segmenter = _segmenters()
    rgb = np.ascontiguousarray(np.asarray(original, dtype=np.uint8))
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    result = multiclass_segmenter.segment(mp_image)
    masks = result.confidence_masks or []
    # Selfie Multiclass: hair, body-skin, face-skin and clothes.
    # No se usa la clase background ni se aplica una máscara a toda la escena.
    person_classes = (1,  2, 3, 4)
    resized = []
    for index in person_classes:
        if index >= len(masks):
            raise RuntimeError(f"El segmentador de FONDO no devolvió la clase de persona {index}.")
        values = np.asarray(masks[index].numpy_view(), dtype=np.float32)
        mask_image = Image.fromarray(
            np.clip(values * 255.0, 0, 255).astype(np.uint8), mode="L"
        ).resize((width, height), Image.Resampling.BILINEAR)
        resized.append(np.asarray(mask_image, dtype=np.float32) / 255.0)

    person_score = np.maximum.reduce(resized)
    binary = person_score >= (0.22 if action == "diffuse_person_for_pose_priority" else 0.28)
    coverage = float(binary.mean())
    if coverage < 0.002:
        raise RuntimeError(
            "No se ha podido localizar con suficiente fiabilidad a la persona de FONDO. "
            "No se enviará la fotografía original para evitar transferir una segunda identidad."
        )
    if coverage > 0.88:
        raise RuntimeError(
            "La segmentación ha cubierto casi toda la fotografía FONDO; no es seguro separar persona y escenario."
        )

    # Ampliar ligeramente la silueta para cubrir bordes de pelo, ropa y extremidades.
    kernel = (
        max(7, min(61, int(min(width, height) / 48)))
        if action == "diffuse_person_for_pose_priority"
        else max(5, min(41, int(min(width, height) / 85)))
    )
    if kernel % 2 == 0:
        kernel += 1
    mask = Image.fromarray((binary.astype(np.uint8) * 255), mode="L")
    mask = mask.filter(ImageFilter.MaxFilter(kernel))
    feather = (
        max(2.0, min(width, height) / 42.0)
        if action == "diffuse_person_for_pose_priority"
        else max(1.0, min(width, height) / 220.0)
    )
    mask = mask.filter(ImageFilter.GaussianBlur(radius=feather))

    if action in {"blur_person_after_pose_extraction", "diffuse_person_for_pose_priority"}:
        blur_fraction = 0.11 if action == "diffuse_person_for_pose_priority" else 0.045
        radius = max(10.0, min(width, height) * blur_fraction)
        replacement = original.filter(ImageFilter.GaussianBlur(radius=radius))
    else:
        # Zona neutra deliberada: no es inpainting. La IA externa reconstruirá
        # el escenario detrás de la persona al generar la composición final.
        replacement = Image.new("RGB", (width, height), (128, 128, 128))

    prepared = original.copy()
    prepared.paste(replacement, (0, 0), mask)
    return prepared
