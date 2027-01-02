import numpy as np
from PIL import Image

from cambiador import preparador_identidad as identity
from cambiador import preparador_estructura as structure


class _Mask:
    def __init__(self, values):
        self.values = values
    def numpy_view(self):
        return self.values


class _Result:
    def __init__(self, masks):
        self.confidence_masks = [_Mask(mask) for mask in masks]


def test_base_mask_keeps_skin_and_only_keeps_hair_without_hairstyle():
    image = Image.new('RGB', (64, 64), (210, 80, 60))
    face = np.zeros((64, 64), dtype=np.float32)
    body = np.zeros((64, 64), dtype=np.float32)
    hair = np.zeros((64, 64), dtype=np.float32)
    face[20:40, 20:44] = 0.99
    body[42:60, 12:52] = 0.99
    hair[2:18, 18:46] = 0.99
    multi = _Result([np.zeros_like(face), hair, body, face, np.zeros_like(face), np.zeros_like(face)])
    hair_result = _Result([1.0 - hair, hair])
    skin_only, _ = identity._prepare_masked_base(image, multi, hair_result, include_hair=False)
    skin_and_hair, _ = identity._prepare_masked_base(image, multi, hair_result, include_hair=True)
    assert skin_only.getpixel((30, 30)) == (210, 80, 60)
    assert skin_only.getpixel((30, 8)) == (128, 128, 128)
    assert skin_and_hair.getpixel((30, 8)) == (210, 80, 60)


def test_anatomy_measurements_leave_hidden_landmarks_unmeasured():
    points = [(0.5, 0.5, 1.0) for _ in range(33)]
    values = {11:(0.35,0.25), 12:(0.65,0.25), 23:(0.42,0.55), 24:(0.58,0.55),
              13:(0.25,0.38), 15:(0.18,0.52), 14:(0.75,0.38), 16:(0.82,0.52),
              25:(0.42,0.78), 27:(0.42,0.96), 26:(0.58,0.78), 28:(0.58,0.96)}
    for index, (x, y) in values.items():
        points[index] = (x, y, 1.0)
    points[28] = (0.58, 0.96, 0.1)
    measurements = structure._measure_base(points)
    assert measurements['anchura de hombros / longitud de torso'] is not None
    assert measurements['pantorrilla der. / longitud de torso'] is None


def test_pose_priority_is_pose_then_background_then_base(monkeypatch):
    base = Image.new('RGB', (32, 32))
    pose = Image.new('RGB', (32, 32))
    background = Image.new('RGB', (32, 32))
    detected = [(0.5, 0.5, 1.0) for _ in range(33)]
    calls = []
    def fake_detect(image):
        calls.append(image)
        if image is background:
            return None
        return detected
    monkeypatch.setattr(structure, '_detect', fake_detect)
    _map, info = structure.prepare_structure_map(base, pose_image=None, background_image=background)
    assert info['pose_source'] == 'fotografía BASE'
    assert calls == [base, background]


def test_pose_reference_is_used_when_present(monkeypatch):
    base = Image.new('RGB', (32, 32))
    pose = Image.new('RGB', (32, 32))
    detected = [(0.5, 0.5, 1.0) for _ in range(33)]
    calls = []
    def fake_detect(image):
        calls.append(image)
        return detected
    monkeypatch.setattr(structure, '_detect', fake_detect)
    _map, info = structure.prepare_structure_map(base, pose_image=pose)
    assert info['pose_source'] == 'referencia POSE'
    assert calls == [base, pose]


def test_explicit_pose_without_detectable_skeleton_fails_closed(monkeypatch):
    image = Image.new('RGB', (32, 32))
    monkeypatch.setattr(structure, '_detect', lambda _image: None)
    import pytest
    with pytest.raises(RuntimeError, match='POSE está cargada'):
        structure.prepare_structure_map(image, pose_image=image)


def test_continuation_repeats_skin_pose_and_hairstyle_guides_without_replacing_intermediate():
    from pathlib import Path
    app = Path('app.py').read_text(encoding='utf-8')
    assert 'continuation=(phase_index > 1)' not in app
    assert 'CONTINUIDAD DE REALITY RULES' in app
    assert 'continuation=(index > 1)' in app
    assert '"filename": "piel_base.jpg"' in app
    assert '"filename": "mapa_estructura.jpg"' in app
    assert '"filename": "pose_esqueleto.jpg"' in app
    assert '"filename": "peinado_continuacion.jpg"' in app
    assert 'continuation_reserved_attachments=0' in app
    assert 'IMAGEN 1 ES EL RESULTADO INTERMEDIO' in app
    assert 'exclude_base_hair=continuation' in app


def test_face_oval_mask_preserves_face_pixels_even_if_skin_classes_miss_them():
    image = Image.new('RGB', (64, 64), (180, 110, 90))
    zero = np.zeros((64, 64), dtype=np.float32)
    multi = _Result([zero, zero, zero, zero, zero, zero])
    hair = _Result([zero, zero])
    face = {'face_outline': [(0.25, 0.25), (0.75, 0.25), (0.75, 0.75), (0.25, 0.75)]}
    prepared, _ = identity._prepare_masked_base(image, multi, hair, include_hair=False, face_measurements=face)
    assert prepared.getpixel((32, 32)) == (180, 110, 90)
    assert prepared.getpixel((4, 4)) == (128, 128, 128)



def test_pose_visual_reference_is_desaturated_blurred_and_keeps_full_frame(monkeypatch):
    from PIL import ImageDraw

    image = Image.new("RGB", (120, 90), (210, 80, 45))
    draw = ImageDraw.Draw(image)
    draw.rectangle((30, 12, 88, 82), fill=(20, 170, 230))
    monkeypatch.setattr(structure, "_detect", lambda _image: None)

    visual = structure.prepare_pose_visual_reference(image)

    assert visual.size == image.size
    assert visual.mode == "RGB"
    assert visual.getpixel((60, 45))[0] == visual.getpixel((60, 45))[1] == visual.getpixel((60, 45))[2]
    assert visual.tobytes() != image.tobytes()


def test_pose_package_keeps_original_photo_and_adds_skeleton_guide():
    from pathlib import Path

    app = Path("app.py").read_text(encoding="utf-8")
    identity = Path("cambiador/preparador_identidad.py").read_text(encoding="utf-8")
    assert '"filename": "pose_visual.jpg"' in app
    assert "prepare_pose_visual_reference(pose_image)" in app
    assert "pose_visual.jpg" in identity
    assert "pose.jpg como fotografía original de POSE" in identity
    assert '"filename": "pose_esqueleto.jpg"' in app
    assert "pose_visual.jpg como versión visual desaturada y anonimizada" in identity
    # Antes del preprocesamiento se reservan los archivos técnicos que aún no existen.
    assert "pose_visual_reserve = 1 if pose_expected else 0" in app
    assert "first_reserved_attachments=2 + pose_visual_reserve" in app
    assert "continuation_reserved_attachments=3 + pose_visual_reserve" not in split

    # Después del preprocesamiento ya están dentro de full_order: no se descuentan otra vez.
    split_start = app.index("    def _copy_instructions_split(")
    split_end = app.index("\n    def _copy_phase_to_clipboard(", split_start)
    split = app[split_start:split_end]
    assert "first_reserved_attachments=0" in split
    assert "continuation_reserved_attachments=0" in split
    assert "attached_files = len(order) + (3 if index == 0 else 2)" in split
    assert "if attached_files > 10" in split



def test_split_generation_keeps_original_pose_and_skeleton_together():
    from pathlib import Path

    app = Path("app.py").read_text(encoding="utf-8")
    prompts = Path("cambiador/prompts.py").read_text(encoding="utf-8")
    split_start = app.index("    def _copy_instructions_split(")
    split_end = app.index("\n    def _copy_phase_to_clipboard(", split_start)
    split = app[split_start:split_end]
    assert "_prepare_identity_for_generation(full_order, include_visual_maps=True)" in split
    assert 'priority_filenames.append("pose_visual.jpg")' not in prompts
    assert 'for technical_filename in ("piel_base.jpg", "mapa_estructura.jpg", "pose_esqueleto.jpg")' in prompts
    assert 'continuation_reserved_attachments=0' in split
    assert 'selected_pose = None if continuation else getattr(self, "_generation_pose_reference", None)' in app
    assert '"pose_esqueleto.jpg"' in split
    assert 'generated_reference_names = {"mapa_estructura.jpg", "pose_esqueleto.jpg", "piel_base.jpg", "peinado_continuacion.jpg", "peinado_cabello.jpg", "peinado_rostro_rejilla.jpg"}' in split
    assert "for item in chunk:" in prompts
    assert "if filename in generated_reference_names and filename not in order_by_name:" in prompts
    assert "order_by_name[filename] = item" in prompts
    assert "for filename in expected" in prompts



def test_pose_skeleton_is_detected_from_original_before_visual_anonymization(monkeypatch):
    """El mapa se calcula con la foto POSE intacta; el desenfoque es una copia posterior."""
    base = Image.new("RGB", (64, 64), (100, 120, 140))
    pose = Image.new("RGB", (64, 64), (210, 80, 45))
    detected = [(0.5, 0.5, 1.0) for _ in range(33)]
    calls = []

    def fake_detect(image):
        calls.append(image)
        return detected

    monkeypatch.setattr(structure, "_detect", fake_detect)

    structure.prepare_structure_map(base, pose_image=pose)
    visual = structure.prepare_pose_visual_reference(pose)

    # La segunda llamada es la detección del esqueleto: recibe el original.
    # La tercera solo localiza la cabeza para anonimizar otra copia del original.
    assert calls == [base, pose, pose]
    assert calls[1] is pose
    assert calls[2] is not pose  # convert('RGB') crea una copia intacta para anonimizar.
    assert calls[2].tobytes() == pose.tobytes()
    assert visual.size == pose.size
    assert visual.tobytes() != pose.tobytes()

    from pathlib import Path
    app = Path("app.py").read_text(encoding="utf-8")
    start = app.index("    def _prepare_identity_for_generation(")
    end = app.index("\n    def ", start + 10)
    preparation = app[start:end]
    assert preparation.index("analyze_base_and_hair(") < preparation.index(
        "prepare_pose_visual_reference(pose_image)"
    )
