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
                "FONDO aporta exclusivamente el escenario. No deduzcas de su persona "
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
            "POSE", "FONDO", True, True, "ask_user_before_sending_unblurred_background", True,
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
    """Anonimiza la persona de FONDO con visión clásica; falla de forma segura.

    HOG localiza una persona completa y GrabCut refina su silueta. No usa
    redes neuronales, servicios externos ni reconstrucción generativa.
    """
    if image is None:
        raise ValueError("No hay fotografía FONDO para preparar.")
    try:
        import cv2
        import numpy as np
        from PIL import Image, ImageFilter
    except Exception as exc:
        raise RuntimeError("No está disponible OpenCV para anonimizar FONDO.") from exc

    rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    height, width = rgb.shape[:2]
    if min(width, height) < 160:
        raise RuntimeError("La fotografía FONDO tiene poca resolución para detectar la silueta.")

    # Reducir tamaño de trabajo para limitar memoria y tiempo en equipos modestos.
    scale = min(1.0, 960.0 / max(width, height))
    work = cv2.resize(rgb, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if scale < 1 else rgb.copy()
    h, w = work.shape[:2]
    bgr = cv2.cvtColor(work, cv2.COLOR_RGB2BGR)

    hog = cv2.HOGDescriptor()
    hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
    boxes, weights = hog.detectMultiScale(
        bgr, hitThreshold=0.15, winStride=(8, 8), padding=(8, 8), scale=1.04
    )
    candidates = []
    for (x, y, bw, bh), score in zip(boxes, weights):
        confidence = float(np.asarray(score).reshape(-1)[0])
        if bh < h * 0.24 or bw < w * 0.055:
            continue
        if bw > w * 0.92 or bh > h * 0.98:
            continue
        candidates.append((confidence, int(x), int(y), int(bw), int(bh)))
    if not candidates:
        raise RuntimeError("HOG no ha localizado una persona completa con confianza suficiente.")

    # Escoger detección más sólida; si hay varias casi igual de probables,
    # no adivinar cuál es la persona que debe ocultarse.
    candidates.sort(reverse=True)
    if len(candidates) > 1 and candidates[0][0] - candidates[1][0] < 0.08:
        raise RuntimeError("Se han detectado varias personas posibles; no se puede elegir una silueta con seguridad.")
    _, x, y, bw, bh = candidates[0]

    # Margen pequeño para incluir pelo, manos y calzado, sin engullir todo el fondo.
    pad_x = max(6, int(bw * 0.10))
    pad_y = max(6, int(bh * 0.06))
    left, top = max(0, x - pad_x), max(0, y - pad_y)
    right, bottom = min(w, x + bw + pad_x), min(h, y + bh + pad_y)
    if (right-left) * (bottom-top) > w*h*0.78:
        raise RuntimeError("La detección ocupa demasiado escenario; se rechaza para evitar difuminar media fotografía.")

    mask = np.zeros((h, w), np.uint8)
    bg_model = np.zeros((1, 65), np.float64)
    fg_model = np.zeros((1, 65), np.float64)
    try:
        cv2.grabCut(bgr, mask, (left, top, right-left, bottom-top),
                    bg_model, fg_model, 3, cv2.GC_INIT_WITH_RECT)
    except Exception as exc:
        raise RuntimeError("GrabCut no ha podido refinar la silueta de la persona.") from exc

    person = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    person[:top, :] = 0
    person[bottom:, :] = 0
    person[:, :left] = 0
    person[:, right:] = 0
    coverage = float(np.count_nonzero(person)) / float(w*h)
    rect_coverage = float(np.count_nonzero(person[top:bottom, left:right])) / max(1, (bottom-top)*(right-left))
    if coverage < 0.012 or coverage > 0.62 or rect_coverage < 0.08:
        raise RuntimeError("La máscara de persona no supera los controles de cobertura; se conserva el FONDO original bajo confirmación.")

    # Dilatar ligeramente para cubrir bordes y aplicar transición suave.
    dilate = max(3, int(round(min(w, h) * 0.012)))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (dilate*2+1, dilate*2+1))
    person = cv2.dilate(person, kernel, iterations=1)
    sigma = max(2.0, min(w, h) * 0.006)
    alpha = cv2.GaussianBlur(person, (0, 0), sigmaX=sigma, sigmaY=sigma).astype(np.float32) / 255.0
    blur_sigma = max(16.0, min(w, h) * 0.045)
    blurred = cv2.GaussianBlur(work, (0, 0), sigmaX=blur_sigma, sigmaY=blur_sigma)
    output = (work.astype(np.float32) * (1.0-alpha[..., None]) + blurred.astype(np.float32) * alpha[..., None]).clip(0,255).astype(np.uint8)
    if scale < 1.0:
        output = cv2.resize(output, (width, height), interpolation=cv2.INTER_CUBIC)
    return Image.fromarray(output, mode="RGB")
