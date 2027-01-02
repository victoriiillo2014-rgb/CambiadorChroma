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


def test_only_pose_and_background_anonymizes_background_after_pose_extraction():
    background_only = build_scenario_plan(has_pose=False, has_background=True)
    assert not background_only.anonymize_background_person
    assert not background_only.extract_pose_before_anonymizing
    assert background_only.background_person_action == "preserve_background_as_pose_source"

    pose_and_background = build_scenario_plan(has_pose=True, has_background=True)
    assert pose_and_background.anonymize_background_person
    assert pose_and_background.extract_pose_before_anonymizing


def test_pose_and_background_delegates_scene_completion_to_external_ai():
    plan = build_scenario_plan(has_pose=True, has_background=True)
    assert plan.background_person_action == "blur_person_after_pose_extraction"
    assert plan.background_reconstruction_owner == "IA generativa externa"
    assert "no regenera" in plan.generation_guidance.lower()


class _FakeMask:
    def __init__(self, values):
        self.values = values

    def numpy_view(self):
        return self.values


class _FakeSegmentResult:
    def __init__(self, masks):
        self.confidence_masks = [_FakeMask(mask) for mask in masks]


def test_background_preparation_blurs_person_only_when_pose_is_present(monkeypatch):
    import numpy as np
    from PIL import Image
    from cambiador import preparador_peinado, preparador_escenarios

    class FakeMPImage:
        def __init__(self, image_format, data):
            self.data = data

    class FakeMP:
        ImageFormat = type("ImageFormat", (), {"SRGB": 1})
        Image = FakeMPImage

    class FakeSegmenter:
        def segment(self, _image):
            masks = [np.zeros((16, 16), dtype=np.float32) for _ in range(6)]
            for index in (1, 2, 3, 4):
                masks[index][4:12, 5:11] = 0.95
            return _FakeSegmentResult(masks)

    monkeypatch.setattr(
        preparador_peinado,
        "_segmenters",
        lambda: (FakeMP, object(), FakeSegmenter()),
    )
    original = Image.new("RGB", (256, 256), (220, 30, 30))
    for y in range(64, 192):
        for x in range(80, 176):
            original.putpixel((x, y), (0, 0, 0))
    before = original.copy()
    prepared = preparador_escenarios.prepare_background_reference(
        original, action="blur_person"
    )
    assert original.tobytes() == before.tobytes()
    assert prepared.getpixel((84, 128)) != original.getpixel((84, 128))
    assert prepared.getpixel((8, 8)) == original.getpixel((8, 8))


def test_background_only_keeps_person_sharp_as_pose_source():
    plan = build_scenario_plan(has_pose=False, has_background=True)
    assert plan.pose_source == "FONDO"
    assert plan.use_background_reference
    assert not plan.anonymize_background_person
    assert plan.background_person_action == "preserve_background_as_pose_source"


def test_base_original_is_kept_and_identity_mask_is_a_separate_guide():
    from pathlib import Path

    app = Path("app.py").read_text(encoding="utf-8")
    identity = Path("cambiador/preparador_identidad.py").read_text(encoding="utf-8")
    assert 'self.slots["base"].image.convert("RGB").save(' in app
    assert '"filename": "piel_base.jpg"' in app
    assert "original.jpg / mono.jpg es la fotografía BASE completa y original" in app
    assert "first_reserved_attachments=2" in app
    assert "BASE enmascarada" not in app
    assert "Se adjunta piel_base.jpg como guía técnica auxiliar" in identity


def test_background_pose_is_extracted_before_blur_and_failure_requires_user_consent():
    from pathlib import Path

    identity = Path("cambiador/preparador_identidad.py").read_text(encoding="utf-8")
    app = Path("app.py").read_text(encoding="utf-8")
    assert identity.index("prepare_structure_map(") < identity.index("prepare_background_reference(")
    assert "prepared_background_reference" in identity
    assert "No se enviará el paquete para evitar una preparación incompleta." in app
    assert "Si continúas, se adjuntará la fotografía original nítida." in app
    assert "CONTINUAR con el paquete completo" in app
