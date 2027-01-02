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
    """Compatibilidad explícita: el desenfoque automático anterior queda retirado.

    No se ejecutan modelos de IA ni se aplica una máscara incompleta que pueda
    aparentar que la persona de FONDO está anonimizada cuando sigue reconocible.
    La interfaz debe pedir autorización para continuar con el FONDO original.
    """
    if image is None:
        raise ValueError("No hay fotografía FONDO para preparar.")
    raise RuntimeError(
        "El antiguo desenfoque automático de FONDO se ha retirado porque no "
        "anonimizaba de forma fiable a la persona. Es necesaria una decisión "
        "explícita del usuario antes de adjuntar la fotografía original."
    )
