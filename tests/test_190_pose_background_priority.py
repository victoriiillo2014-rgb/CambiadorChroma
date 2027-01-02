import pytest
from PIL import Image

from cambiador.preparador_escenarios import (
    ScenarioKind,
    build_scenario_plan,
    prepare_background_reference,
)


@pytest.mark.parametrize(
    ("has_pose", "has_background", "kind", "pose_source", "scene_source"),
    [
        (True, True, ScenarioKind.POSE_AND_BACKGROUND, "POSE", "FONDO"),
        (False, True, ScenarioKind.BACKGROUND_ONLY, "FONDO", "FONDO"),
        (False, False, ScenarioKind.BASE_ONLY, "BASE", "BASE"),
        (True, False, ScenarioKind.POSE_ONLY, "POSE", "BASE"),
    ],
)
def test_pose_source_priority_is_unambiguous(
    has_pose, has_background, kind, pose_source, scene_source
):
    plan = build_scenario_plan(
        has_pose=has_pose, has_background=has_background
    )
    assert plan.kind is kind
    assert plan.pose_source == pose_source
    assert plan.scene_source == scene_source


def test_pose_and_background_always_use_pose_for_body_position():
    plan = build_scenario_plan(has_pose=True, has_background=True)
    guidance = plan.generation_guidance
    assert "postura se toma EXCLUSIVAMENTE de POSE" in guidance
    assert "FONDO aporta solo el escenario" in guidance
    assert "no puede influir en la postura" in guidance
    assert "pose_esqueleto.jpg" in guidance
    assert "ignórala por completo como fuente humana" in guidance


def test_background_without_pose_uses_background_only_for_posture():
    plan = build_scenario_plan(has_pose=False, has_background=True)
    guidance = plan.generation_guidance
    assert "única fuente disponible para extraer la postura corporal" in guidance
    assert "No copies de ella cara, identidad, expresión ni tono/subtono de piel" in guidance


def test_base_is_posture_source_when_pose_and_background_are_absent():
    plan = build_scenario_plan(has_pose=False, has_background=False)
    assert plan.pose_source == "BASE"
    assert "postura real de BASE" in plan.generation_guidance


def test_retired_background_blur_never_claims_to_anonymize():
    original = Image.new("RGB", (256, 256), (120, 140, 160))
    with pytest.raises(RuntimeError, match="desenfoque automático de FONDO se ha retirado"):
        prepare_background_reference(
            original, action="blur_person_after_pose_extraction"
        )
    assert original.getpixel((128, 128)) == (120, 140, 160)


def test_background_blur_retirement_does_not_load_mediapipe():
    import inspect
    from cambiador import preparador_escenarios

    source = inspect.getsource(preparador_escenarios.prepare_background_reference)
    assert "_segmenters" not in source
    assert "mediapipe" not in source.lower()

def test_background_pose_failure_never_falls_back_to_base(monkeypatch):
    from cambiador import preparador_estructura

    calls = []

    def fake_detect(image):
        calls.append(image)
        return None

    monkeypatch.setattr(preparador_estructura, "_detect", fake_detect)
    base = Image.new("RGB", (200, 300), "white")
    background = Image.new("RGB", (200, 300), "black")
    with pytest.raises(RuntimeError, match="FONDO es la fuente obligatoria"):
        preparador_estructura.prepare_structure_map(
            base, pose_image=None, background_image=background
        )
    assert calls == [base, background]


def test_no_pose_and_no_background_keeps_base_as_pose_source(monkeypatch):
    from cambiador import preparador_estructura

    monkeypatch.setattr(
        preparador_estructura, "_detect",
        lambda image: [(40, 50, 0.9)] if image is not None else None,
    )
    monkeypatch.setattr(preparador_estructura, "_measure_base", lambda *_args: {})
    monkeypatch.setattr(preparador_estructura, "_draw_map", lambda *_args: Image.new("RGB", (10, 10)))
    base = Image.new("RGB", (200, 300), "white")
    _map, info = preparador_estructura.prepare_structure_map(base)
    assert info["pose_source"] == "fotografía BASE"
