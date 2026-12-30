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
                "colocación corporal. FONDO aporta exclusivamente el escenario; su "
                "persona principal debe quedar anonimizada/eliminada en la copia que "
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
    base_only = State("BASE sin POSE ni FONDO")
    background_only = State("FONDO sin POSE")
    pose_only = State("POSE sin FONDO")
    pose_and_background = State("POSE y FONDO")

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
    transitions = (
        "select_pose_and_background",
        "select_pose_only",
        "select_background_only",
        "select_base_only",
    )
    for transition in transitions:
        if machine.allowed_events and transition in machine.allowed_events:
            machine.run(transition)
            break
    else:
        raise RuntimeError(
            "El gestor de escenarios no ha podido clasificar la combinación de referencias."
        )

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
            "POSE", "FONDO", True, True, "remove_person_for_external_inpainting", True,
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
