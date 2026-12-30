import pytest

from cambiador.preparador_escenarios import ScenarioKind, build_scenario_plan


@pytest.mark.parametrize(
    ("has_pose", "has_background", "expected_kind", "pose_source", "scene_source"),
    [
        (False, False, ScenarioKind.BASE_ONLY, "BASE", "BASE"),
        (False, True, ScenarioKind.BACKGROUND_ONLY, "FONDO", "FONDO"),
        (True, False, ScenarioKind.POSE_ONLY, "POSE", "BASE"),
        (True, True, ScenarioKind.POSE_AND_BACKGROUND, "POSE", "FONDO"),
    ],
)
def test_routes_all_four_reference_combinations(
    has_pose, has_background, expected_kind, pose_source, scene_source
):
    plan = build_scenario_plan(
        has_pose=has_pose,
        has_background=has_background,
    )
    assert plan.kind is expected_kind
    assert plan.pose_source == pose_source
    assert plan.scene_source == scene_source
    assert plan.keep_original_base
    assert plan.keep_base_identity_guide


def test_background_scenarios_extract_pose_before_anonymizing():
    for pose, background in ((False, True), (True, True)):
        plan = build_scenario_plan(has_pose=pose, has_background=background)
        assert plan.anonymize_background_person
        assert plan.extract_pose_before_anonymizing


def test_pose_and_background_delegates_scene_completion_to_external_ai():
    plan = build_scenario_plan(has_pose=True, has_background=True)
    assert plan.background_person_action == "remove_person_for_external_inpainting"
    assert plan.background_reconstruction_owner == "IA generativa externa"
    assert "no regenera" in plan.generation_guidance.lower()
