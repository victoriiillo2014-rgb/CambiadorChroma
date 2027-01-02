from pathlib import Path

import numpy as np
from PIL import Image

from cambiador.prompts import PromptMixin

from cambiador import preparador_peinado as hair


class _Mask:
    def __init__(self, values):
        self._values = values

    def numpy_view(self):
        return self._values


class _Result:
    def __init__(self, masks):
        self.confidence_masks = [_Mask(mask) for mask in masks]


class _FakeImage:
    def __init__(self, image_format, data):
        self.image_format = image_format
        self.data = data


class _FakeMP:
    class ImageFormat:
        SRGB = "SRGB"

    Image = _FakeImage


class _FakeSegmenter:
    def __init__(self, result):
        self.result = result

    def segment(self, _image):
        return self.result


def test_preparador_conserva_pelo_frontal_y_elimina_rostro(monkeypatch):
    width = height = 256
    source = np.zeros((height, width, 3), dtype=np.uint8)
    source[:] = (30, 80, 140)

    # Máscara de cabello: flequillo superior y mechones laterales; el centro
    # de la cara queda fuera de la máscara.
    hair_512 = np.zeros((512, 512), dtype=np.float32)
    hair_512[25:155, 110:405] = 0.96
    hair_512[120:475, 35:145] = 0.94
    hair_512[120:475, 365:480] = 0.94

    multi_hair = np.zeros((256, 256), dtype=np.float32)
    multi_hair[12:78, 55:203] = 0.92
    multi_hair[60:238, 18:72] = 0.90
    multi_hair[60:238, 182:240] = 0.90
    face = np.zeros((256, 256), dtype=np.float32)
    face[75:175, 75:181] = 0.98
    zero = np.zeros((256, 256), dtype=np.float32)

    hair_result = _Result([1.0 - hair_512, hair_512])
    multi_result = _Result([zero, multi_hair, zero, face, zero, zero])
    monkeypatch.setattr(
        hair, "_segmenters",
        lambda: (_FakeMP, _FakeSegmenter(hair_result), _FakeSegmenter(multi_result)),
    )

    result = hair.prepare_hairstyle_reference(Image.fromarray(source))
    pixels = np.asarray(result)

    assert result.size == (width, height)
    # Pelo frontal conservado con su color original.
    assert tuple(pixels[35, 128]) == (30, 80, 140)
    # Zona facial eliminada y sustituida por el gris neutro.
    assert tuple(pixels[120, 128]) == (128, 128, 128)


def test_falla_cerrado_si_no_encuentra_modelos(monkeypatch):
    monkeypatch.setattr(hair, "_model_directory", lambda: (_ for _ in ()).throw(FileNotFoundError("missing")))
    with __import__("pytest").raises(FileNotFoundError):
        hair._segmenters.cache_clear()
        try:
            hair._segmenters()
        finally:
            hair._segmenters.cache_clear()


def test_vickia_incorpora_base_en_escenarios_limpios():
    source = Path("app.py").read_text(encoding="utf-8")
    # Las fotos maestras limpias sustituyen a las originales bajo sus nombres estables.
    assert '"Vestidor_VickIA.jpg"' in source
    assert '"Peluqueria_VickIA.jpg"' in source
    assert '"Unas_VickIA.jpg"' in source
    assets = Path("assets")
    assert (assets / "Vestidor_VickIA.jpg").is_file()
    assert (assets / "Peluqueria_VickIA.jpg").is_file()
    assert (assets / "Unas_VickIA.jpg").is_file()
    start = source.index("def _copy_clothed_base_two_step")
    end = source.index("    def _copy_instructions_single", start)
    method = source[start:end]
    assert "INCORPORAR A LA PERSONA BASE EN EL PUESTO VACÍO" in method
    assert "IMAGEN 2 = FOTOGRAFÍA MAESTRA LIMPIA" in method
    assert "sienta a BASE en el puf vacío" in method
    assert "sienta a BASE en el sillón rosa vacío" in method
    assert "sienta a BASE en la silla rosa vacía" in method
    assert "VICKIA ES UNA FIGURA FIJA" in method
    assert "OPERACIÓN AUTOMÁTICA DE SUSTITUCIÓN" not in method
    assert "ÚNICO OBJETIVO DE SUSTITUCIÓN" not in method


def test_manual_normal_no_contiene_reglas_ni_menciones_vickia():
    class _RulesOnly(PromptMixin):
        def _integrity_rules_directory(self):
            return Path("cambiador")

    rules = _RulesOnly()
    normal_manual = rules.general_visual_rules_text()
    vickia_manual = rules.general_visual_rules_text(include_vickia=True)

    assert "VickIA" not in normal_manual
    assert "REFUERZO ESPECÍFICO PARA VICKIA" not in normal_manual
    assert "REFUERZO ESPECÍFICO PARA VICKIA" in vickia_manual
    # La regla capilar pertenece al prompt de generación, no al manual visual adjunto.
    prompt_source = Path("cambiador/prompts.py").read_text(encoding="utf-8")
    assert "CABELLO BASE — FIDELIDAD FOTOGRÁFICA TOTAL" in prompt_source
    assert "PROHIBIDO INVENTAR" in prompt_source
    assert "caída natural de cada mechón" in prompt_source
    assert "no lo inventes" in prompt_source
    app = Path("app.py").read_text(encoding="utf-8")
    assert "write_general_visual_rules_files(preparation_dir, include_vickia=is_vestido)" in app


def test_build_windows_incluye_imports_dinamicos_de_mediapipe():
    workflow = Path(".github/workflows/build-1-85-precision.yml").read_text(encoding="utf-8")
    assert "--collect-all mediapipe" in workflow
    assert "--collect-submodules mediapipe.tasks" in workflow
    assert "--hidden-import mediapipe.python._framework_bindings" in workflow
    assert "--hidden-import mediapipe.tasks.python.vision.image_segmenter" in workflow
    assert "--hidden-import mediapipe.tasks.python.vision.core.vision_task_running_mode" in workflow
    assert "Probar motor MediaPipe y cargar los dos modelos" in workflow
    assert "_segmenters()" in workflow


def test_error_de_mediapipe_muestra_causa_real():
    source = Path("cambiador/preparador_peinado.py").read_text(encoding="utf-8")
    assert "({type(exc).__name__}: {exc})" in source
    assert "No se enviará PEINADO sin preparar." in source


def test_build_windows_no_excluye_matplotlib_requerido_por_mediapipe():
    workflow = Path(".github/workflows/build-1-85-precision.yml").read_text(encoding="utf-8")
    assert "--collect-all matplotlib" in workflow
    assert "--exclude-module matplotlib" not in workflow
    assert "'matplotlib' =" in workflow



def test_rejilla_facial_pixeliza_rostro_y_conserva_el_cabello(monkeypatch):
    width = height = 256
    zero = np.zeros((256, 256), dtype=np.float32)
    face = np.zeros((256, 256), dtype=np.float32)
    face[72:190, 78:180] = 0.98
    hair_mask = np.zeros((256, 256), dtype=np.float32)
    hair_mask[12:80, 55:205] = 0.96
    hair_result = _Result([1.0 - hair_mask, hair_mask])
    multi_result = _Result([zero, hair_mask, zero, face, zero, zero])
    monkeypatch.setattr(
        hair, "_segmenters",
        lambda: (_FakeMP, _FakeSegmenter(hair_result), _FakeSegmenter(multi_result)),
    )
    source = Image.new("RGB", (width, height), (40, 100, 160))
    # Patrón fino en la zona facial para comprobar que se anonimiza.
    from PIL import ImageDraw
    draw = ImageDraw.Draw(source)
    draw.ellipse((100, 110, 150, 165), fill=(220, 80, 70))
    result = hair.prepare_hairstyle_face_grid_reference(source)
    assert result.size == source.size
    assert result.getpixel((128, 40)) == source.getpixel((128, 40))
    assert result.getpixel((101, 130)) != source.getpixel((101, 130))
