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


def test_background_preparation_blurs_person_without_modifying_original_when_pose_is_absent(monkeypatch):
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
    original = Image.new("RGB", (128, 128), (220, 30, 30))
    for y in range(32, 96):
        for x in range(40, 88):
            original.putpixel((x, y), (0, 0, 0))
    before = original.copy()
    prepared = preparador_escenarios.prepare_background_reference(
        original, action="blur_person_after_pose_extraction"
    )
    assert original.tobytes() == before.tobytes()
    assert prepared.getpixel((42, 64)) != original.getpixel((42, 64))
    assert prepared.getpixel((4, 4)) == original.getpixel((4, 4))


def test_legacy_background_action_now_blurs_instead_of_creating_a_neutral_hole(monkeypatch):
    import numpy as np
    from PIL import Image
    from cambiador import preparador_peinado, preparador_escenarios

    class FakeMPImage:
        def __init__(self, image_format, data):
            self.data = data

    class FakeMP:
        ImageFormat = type("ImageFormat", (), {"SRGB": 1})
        Image = FakeMPImage

    class FakeMask:
        def __init__(self, values):
            self.values = values

        def numpy_view(self):
            return self.values

    class FakeSegmenter:
        def segment(self, _image):
            masks = [np.zeros((16, 16), dtype=np.float32) for _ in range(6)]
            for index in (1, 2, 3, 4):
                masks[index][4:12, 5:11] = 0.95
            return _FakeSegmentResult([FakeMask(mask) for mask in masks])

    monkeypatch.setattr(
        preparador_peinado,
        "_segmenters",
        lambda: (FakeMP, object(), FakeSegmenter()),
    )
    rng = np.random.default_rng(42)
    pixels = rng.integers(0, 256, size=(128, 128, 3), dtype=np.uint8)
    original = Image.fromarray(pixels, mode="RGB")
    prepared = preparador_escenarios.prepare_background_reference(
        original, action="remove_person_for_external_inpainting"
    )
    assert prepared.getpixel((64, 64)) != original.getpixel((64, 64))
    assert prepared.getpixel((4, 4)) == original.getpixel((4, 4))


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


def test_background_pose_is_extracted_before_background_person_is_anonymized():
    from pathlib import Path

    identity = Path("cambiador/preparador_identidad.py").read_text(encoding="utf-8")
    assert identity.index("prepare_structure_map(") < identity.index("prepare_background_reference(")
    assert "No se enviará FONDO original" in identity
