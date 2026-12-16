import unittest
import os
from pathlib import Path
from unittest.mock import patch

from cambiador.configuracion import default_directories
from cambiador.prompts import PromptMixin


class _Value:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


class _Prompt(PromptMixin):
    def __init__(self, style, edition="Normal", respect_pose=True):
        self.image_style_var = _Value(style)
        self.funko_name = "Vic"
        self.funko_type = "Coleccionista"
        self.funko_series = "Cambiador de Vic"
        self.funko_number = "17"
        self.funko_edition = edition
        self.funko_moments_respect_background_pose = respect_pose


class VisualStylePromptTests(unittest.TestCase):
    def test_photorealistic_is_default_and_has_one_english_style_block(self):
        prompt = _Prompt("Fotorealista")
        self.assertFalse(prompt.image_style_enabled())
        self.assertIn("PHOTOREALISTIC CAMERA-IMAGE STYLE ONLY", prompt.image_style_line_en())
        self.assertNotIn("ESTILO VISUAL", prompt.image_style_line_en())
        self.assertIn("natural camera-sensor grain", prompt.image_style_line_en())
        self.assertIn("Do not add decorative film grain", prompt.image_style_line_en())

    def test_anime_uses_english_visual_instructions(self):
        prompt = _Prompt("Anime")
        self.assertTrue(prompt.image_style_enabled())
        self.assertIn("ANIME ILLUSTRATION STYLE ONLY", prompt.image_style_line_en())
        self.assertNotIn("ESTILO VISUAL", prompt.image_style_line_en())

    def test_each_visual_style_has_one_english_instruction(self):
        expected_en = {
            "Funko": "FUNKO POP VINYL FIGURE STYLE ONLY",
            "Pixar": "STYLIZED HIGH-QUALITY 3D ANIMATION STYLE ONLY",
            "Pixel Art": "PIXEL ART STYLE ONLY",
            "LEGO": "LEGO MINIFIGURE STYLE ONLY",
            "GTA": "GTA-INSPIRED PROMOTIONAL ILLUSTRATION STYLE ONLY",
        }
        for style, phrase in expected_en.items():
            with self.subTest(style=style):
                prompt = _Prompt(style)
                self.assertTrue(prompt.image_style_enabled())
                text = prompt.image_style_line_en()
                self.assertIn(phrase, text)
                self.assertNotIn("ESTILO VISUAL", text)

    def test_gta_prompt_forbids_added_text_and_logos_in_english(self):
        prompt = _Prompt("GTA")
        text = prompt.image_style_line_en()
        for phrase in ("logos", "titles", "watermarks", "loading bars", "Grand Theft Auto"):
            self.assertIn(phrase, text)

    def test_funko_personalizes_box_labels_without_forcing_a_new_composition(self):
        prompt = _Prompt("Funko")
        text = prompt.image_style_line_en()
        for phrase in (
            "VIC", "COLECCIONISTA", "Cambiador de Vic", "FIGURE COLLECTION",
            "VINYL FIGURE / FIGURINE EN VINYLE / FIGURA DE VINILO", "AGE 14+", "17",
        ):
            self.assertIn(phrase, text)
        self.assertNotIn("vertical 3:4", text)
        self.assertNotIn("85–90%", text)
        self.assertNotIn("on a wooden table", text)

    def test_funko_moments_preserves_background_and_selected_pose_authority(self):
        text = _Prompt("Funko", edition="Funko Pop! Moments").image_style_line_en()
        self.assertIn("actual FONDO photograph", text)
        self.assertIn("exact scene location", text)
        self.assertIn("reproduce the complete body posture", text)
        self.assertNotIn("4:3", text)
        self.assertNotIn("on a wooden table", text)

    def test_lego_does_not_force_standing_pose_baseplate_or_brick_background(self):
        text = _Prompt("LEGO").image_style_line_en()
        self.assertIn("Preserve the actual pose", text)
        self.assertIn("Do not force the figure to stand", text)
        self.assertIn("do not add a baseplate", text)
        self.assertNotIn("vertical 3:4", text)
        self.assertNotIn("plastic-brick background", text)

    def test_style_prompt_source_has_no_parallel_spanish_style_builders_or_aspect_overrides(self):
        source = Path("cambiador/prompts.py").read_text(encoding="utf-8")
        self.assertNotIn("def image_style_line_es(", source)
        self.assertNotIn("def anime_style_line_es(", source)
        self.assertNotIn("3:4 específica", source)
        self.assertNotIn("4:3 específica", source)

    def test_independent_starts_in_standard_windows_pictures_folder(self):
        expected = Path.home() / "Pictures"
        with patch.dict(os.environ, {"CAMBIADOR_INDEPENDIENTE_LIMPIO": "1"}):
            with patch("cambiador.configuracion.windows_pictures_directory", return_value=expected):
                directories = default_directories()
        self.assertTrue(directories["modelos_prompts"].endswith("Modelos_Prompts"))
        self.assertEqual(Path(directories["imagenes"]), expected)

    def test_funko_series_question_is_prefilled_and_editable(self):
        source = open("app.py", encoding="utf-8").read()
        self.assertIn('initialvalue=self.funko_series or "Cambiador de Vic"', source)
        self.assertIn('self.funko_series = series.strip() or "Cambiador de Vic"', source)
        self.assertIn('self.cfg["funko_series"] = self.funko_series', source)

    def test_generation_notification_keeps_copied_message_without_auto_open(self):
        source = open("app.py", encoding="utf-8").read()
        self.assertIn("Se ha generado y copiado el paquete", source)
        self.assertNotIn("self.open_last_package()", source)


if __name__ == "__main__":
    unittest.main()
