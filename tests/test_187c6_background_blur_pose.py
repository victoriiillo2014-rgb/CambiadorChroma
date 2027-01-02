import numpy as np
import pytest
from PIL import Image

from cambiador.preparador_escenarios import (
    ScenarioKind,
    build_scenario_plan,
    prepare_background_reference,
)


class _Mask:
    def __init__(self, values):
        self.values = values

    def numpy_view(self):
        return self.values


class _Result:
    def __init__(self, masks):
        self.confidence_masks = [_Mask(mask) for mask in masks]


class _FakeMPImage:
    def __init__(self, image_format, data):
        self.data = data


class _FakeMP:
    ImageFormat = type("ImageFormat", (), {"SRGB": 1})
    Image = _FakeMPImage


class _Segmenter:
    def __init__(self, empty=False):
        self.empty = empty

    def segment(self, _image):
        masks = [np.zeros((32, 32), dtype=np.float32) for _ in range(6)]
        if not self.empty:
            for index in (1, 2, 3, 4):
                masks[index][5:27, 8:24] = 0.99
        return _Result(masks)


def _install_segmenter(monkeypatch, empty=False):
    from cambiador import preparador_peinado
    monkeypatch.setattr(
        preparador_peinado,
        "_segmenters",
        lambda: (_FakeMP, object(), _Segmenter(empty=empty)),
    )


def test_pose_and_background_plan_selects_blur_action_and_pose_only_authority():
    plan = build_scenario_plan(has_pose=True, has_background=True)
    assert plan.kind is ScenarioKind.POSE_AND_BACKGROUND
    assert plan.background_person_action == "blur_person_after_pose_extraction"
    guidance = plan.generation_guidance.lower()
    assert "pose_esqueleto.jpg" in guidance
    assert "obligatorias" in guidance
    assert "exclusivamente el escenario" in guidance
    assert "extremadamente desenfocada" in guidance
    assert "no deduzcas" in guidance
    assert "inpainting" not in guidance
    assert "área neutra" not in guidance


def test_background_person_is_strongly_blurred_and_other_pixels_are_unchanged(monkeypatch):
    _install_segmenter(monkeypatch)
    # Fondo con textura fina y una figura central con patrón reconocible.
    yy, xx = np.mgrid[0:256, 0:256]
    values = ((xx * 17 + yy * 29) % 256).astype(np.uint8)
    rgb = np.stack((values, np.roll(values, 7, axis=0), np.roll(values, 13, axis=1)), axis=2)
    original = Image.fromarray(rgb, mode="RGB")
    before = original.copy()

    prepared = prepare_background_reference(
        original, action="blur_person_after_pose_extraction"
    )

    assert original.tobytes() == before.tobytes()
    # Interior de la silueta queda modificado de forma intensa.
    assert prepared.crop((80, 48, 176, 208)).tobytes() != original.crop((80, 48, 176, 208)).tobytes()
    # Fuera de la máscara, el escenario permanece idéntico.
    assert prepared.getpixel((8, 8)) == original.getpixel((8, 8))
    assert prepared.getpixel((240, 240)) == original.getpixel((240, 240))


def test_background_blur_fails_closed_when_person_mask_is_empty(monkeypatch):
    _install_segmenter(monkeypatch, empty=True)
    original = Image.new("RGB", (256, 256), (120, 140, 160))
    with pytest.raises(RuntimeError, match="No se enviará la fotografía original"):
        prepare_background_reference(
            original, action="blur_person_after_pose_extraction"
        )


def test_identity_prompt_requires_pose_skeleton_and_background_is_not_pose():
    from pathlib import Path

    identity = Path("cambiador/preparador_identidad.py").read_text(encoding="utf-8")
    assert "Su uso es OBLIGATORIO junto con pose.jpg" in identity
    assert "guía estructural obligatoria" in identity
    assert "contradecir el esquema" in identity
    assert "ignora por completo la postura y los gestos" in identity
